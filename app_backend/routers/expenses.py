from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
import uuid
from typing import Optional
from DatabaseLayer.db import get_session
from DatabaseLayer.models import Expense, User
from DatabaseLayer.repo import ExpenseRepository
from app_backend.schemas import ExpenseCreateRequest, ExpenseResponse, ExpenseListResponse, DecisionRequest
from app_backend.dependencies import get_current_user, require_manager
from ServiceLayer.expense_service import apply_expense_business_rules
from CeleryLayer.tasks import notify_manager_new_claim, notify_employee_decision

router = APIRouter(prefix="/api/v1/expenses", tags=["Expenses"])

@router.post("", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED)
def submit_expense(expense_data: ExpenseCreateRequest, session: Session = Depends(get_session), current_user: User = Depends(get_current_user)):
    initial_status = apply_expense_business_rules(session, current_user, expense_data)
    
    expense = Expense(
        user_id=current_user.id,
        amount=expense_data.amount,
        category=expense_data.category.upper(),
        description=expense_data.description,
        receipt_url=expense_data.receipt_url,
        status=initial_status
    )
    
    expense_repo = ExpenseRepository(session)
    expense_repo.create(expense)
    
    if initial_status == "PENDING":
        notify_manager_new_claim.delay(str(expense.id))
        
    return expense

@router.get("", response_model=ExpenseListResponse)
def list_expenses(
    status_filter: Optional[str] = None, 
    limit: int = 10, 
    offset: int = 0, 
    session: Session = Depends(get_session), 
    current_user = Depends(get_current_user)
):
    statement = select(Expense)
    if current_user.role != "MANAGER":
        statement = statement.where(Expense.user_id == current_user.id)
    if status_filter:
        statement = statement.where(Expense.status == status_filter.upper())
        
    statement = statement.offset(offset).limit(limit)
    expenses = session.exec(statement).all()
    
    return ExpenseListResponse(total=len(expenses), items=expenses)

@router.patch("/{expense_id}/decision", response_model=ExpenseResponse)
def decide_expense(
    expense_id: uuid.UUID, 
    decision: DecisionRequest, 
    session: Session = Depends(get_session), 
    current_user = Depends(require_manager)
):
    expense_repo = ExpenseRepository(session)
    expense = expense_repo.get_by_id(expense_id)
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
        
    # Rule 4: Self-Approval Prevention
    if expense.user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Self-approval prevention: Managers cannot approve or reject their own expense claims."
        )
        
    expense.status = decision.status.upper()
    expense.manager_note = decision.manager_note
    expense.reviewed_by = current_user.id
    
    session.add(expense)
    session.commit()
    session.refresh(expense)
    
    notify_employee_decision.delay(str(expense.id))
    
    return expense