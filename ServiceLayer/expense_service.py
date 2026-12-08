from datetime import datetime, timezone
from fastapi import HTTPException, status
from DatabaseLayer.repo import ExpenseRepository


def apply_expense_business_rules(session, user, expense_data):
    # Rule 1: Auto-Approval Threshold (< $50 in MEALS or SUPPLIES)
    initial_status = "PENDING"
    if expense_data.amount < 50.0 and expense_data.category.upper() in ["MEALS", "SUPPLIES"]:
        initial_status = "APPROVED"

    # Rule 2: Mandatory Receipt Policy (> $100 requires receipt_url)
    if expense_data.amount > 100.0 and not expense_data.receipt_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mandatory receipt policy: Claims greater than $100.00 must include a valid receipt_url.",
        )

    # Rule 3: Monthly Spending Cap (Sum of non-rejected expenses for current month <= $2000)
    now = datetime.now(timezone.utc)
    start_of_month = datetime(now.year, now.month, 1, tzinfo=timezone.utc)

    expense_repo = ExpenseRepository(session)
    current_monthly_total = expense_repo.get_monthly_expense_sum(user.id, start_of_month)

    if current_monthly_total + float(expense_data.amount) > 2000.0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Monthly spending cap exceeded. Current total: ${current_monthly_total}, "
                f"New claim would exceed $2,000 limit."
            ),
        )

    return initial_status