from datetime import datetime, timezone
from typing import List, Optional
import uuid
from sqlmodel import Session, select
from DatabaseLayer.models import User, OTPCode, Expense

class UserRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_email(self, email: str) -> Optional[User]:
        statement = select(User).where(User.email == email)
        return self.session.exec(statement).first()

    def get_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        return self.session.get(User, user_id)

    def create(self, user: User) -> User:
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user


class OTPRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, otp: OTPCode) -> OTPCode:
        self.session.add(otp)
        self.session.commit()
        self.session.refresh(otp)
        return otp

    def get_latest_valid(self, email: str) -> Optional[OTPCode]:
        statement = select(OTPCode).where(OTPCode.email == email, OTPCode.is_used == False).order_by(OTPCode.expires_at.desc())
        return self.session.exec(statement).first()

    def get_valid_otp(self, email: str, code_hash: str) -> Optional[OTPCode]:
        statement = select(OTPCode).where(
            OTPCode.email == email,
            OTPCode.code_hash == code_hash,
            OTPCode.is_used == False,
            OTPCode.expires_at > datetime.now(timezone.utc)
        ).order_by(OTPCode.expires_at.desc())
        return self.session.exec(statement).first()

    def update(self, otp: OTPCode) -> OTPCode:
        self.session.add(otp)
        self.session.commit()
        self.session.refresh(otp)
        return otp


class ExpenseRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, expense: Expense) -> Expense:
        self.session.add(expense)
        self.session.commit()
        self.session.refresh(expense)
        return expense

    def get_by_id(self, expense_id: uuid.UUID) -> Optional[Expense]:
        return self.session.get(Expense, expense_id)

    def list_by_user(self, user_id: uuid.UUID) -> List[Expense]:
        statement = select(Expense).where(Expense.user_id == user_id)
        return list(self.session.exec(statement).all())

    def list_all(self) -> List[Expense]:
        statement = select(Expense)
        return list(self.session.exec(statement).all())

    def update(self, expense: Expense) -> Expense:
        self.session.add(expense)
        self.session.commit()
        self.session.refresh(expense)
        return expense

    def get_monthly_expense_sum(
        self,
        user_id: uuid.UUID,
        start_of_month: datetime,
    ) -> float:
        statement = select(Expense).where(
            Expense.user_id == user_id,
            Expense.created_at >= start_of_month,
            Expense.status != "REJECTED",
        )
        expenses = self.session.exec(statement).all()
        return sum(float(exp.amount) for exp in expenses)