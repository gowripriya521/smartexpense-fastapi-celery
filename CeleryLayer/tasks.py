from datetime import datetime, timedelta
import uuid
from sqlmodel import Session
from CeleryLayer.config import celery_app
from CeleryLayer.mailer import send_email
from DatabaseLayer.db import engine
from DatabaseLayer.repo import ExpenseRepository, UserRepository

@celery_app.task(bind=True, max_retries=3, default_retry_delay=10)
def send_otp_email(self, email, code):
    subject = "Your SmartExpense Login OTP"
    body = f"Hello,\n\nYour 6-digit login verification code is: {code}\nIt expires in 5 minutes."
    send_email(email, subject, body)

@celery_app.task
def notify_manager_new_claim(expense_id):
    with Session(engine) as session:
        expense_repo = ExpenseRepository(session)
        user_repo = UserRepository(session)
        
        expense = expense_repo.get_by_id(uuid.UUID(expense_id))
        if not expense:
            return
        employee = user_repo.get_by_id(expense.user_id)
        employee_email = employee.email if employee else "employee@company.com"
        
        subject = "New Expense Claim Pending Review"
        body = f"Employee {employee_email} has submitted a new claim of ${expense.amount} for {expense.category}.\nPlease log in to review."
        send_email("manager@company.com", subject, body)

@celery_app.task
def notify_employee_decision(expense_id):
    with Session(engine) as session:
        expense_repo = ExpenseRepository(session)
        user_repo = UserRepository(session)
        
        expense = expense_repo.get_by_id(uuid.UUID(expense_id))
        if not expense:
            return
        employee = user_repo.get_by_id(expense.user_id)
        if not employee:
            return
            
        subject = f"Your Expense Claim was {expense.status}"
        body = f"Your claim for ${expense.amount} has been {expense.status}.\nManager Note: {expense.manager_note or 'None'}"
        send_email(employee.email, subject, body)

@celery_app.task
def send_daily_pending_digest():
    with Session(engine) as session:
        cutoff_time = datetime.utcnow() - timedelta(hours=48)
        expense_repo = ExpenseRepository(session)
        all_expenses = expense_repo.get_all()
        
        stale_expenses = [e for e in all_expenses if e.status == "PENDING" and e.created_at < cutoff_time]
        
        if stale_expenses:
            subject = f"Daily Digest: {len(stale_expenses)} pending expense claims need review"
            body = f"There are {len(stale_expenses)} claims waiting for approval that are older than 48 hours."
            send_email("manager@company.com", subject, body)