from datetime import datetime, timezone
from typing import Optional
import uuid
from sqlmodel import SQLModel, Field

class User(SQLModel, table=True):
    __tablename__ = "users"
    
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    email: str = Field(unique=True, index=True, nullable=False)
    full_name: str = Field(nullable=False)
    role: str = Field(default="EMPLOYEE", nullable=False)  # 'EMPLOYEE' or 'MANAGER'
    is_verified: bool = Field(default=False, nullable=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), nullable=False)

class OTPCode(SQLModel, table=True):
    __tablename__ = "otp_codes"
    
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    email: str = Field(index=True, nullable=False)
    code_hash: str = Field(nullable=False)
    expires_at: datetime = Field(nullable=False)
    is_used: bool = Field(default=False, nullable=False)

class Expense(SQLModel, table=True):
    __tablename__ = "expenses"
    
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="users.id", nullable=False)
    amount: float = Field(nullable=False)
    category: str = Field(nullable=False)  # e.g., TRAVEL, MEALS, SUPPLIES
    description: str = Field(nullable=False)
    receipt_url: Optional[str] = Field(default=None)
    status: str = Field(default="PENDING", nullable=False)  # PENDING, APPROVED, REJECTED
    reviewed_by: Optional[uuid.UUID] = Field(default=None, foreign_key="users.id")
    manager_note: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), nullable=False)