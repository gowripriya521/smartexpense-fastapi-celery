from datetime import datetime
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Auth Schemas ---
class UserRegisterRequest(BaseModel):
    email: EmailStr
    full_name: str
    role: str = "EMPLOYEE"


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str
    role: str
    is_verified: bool


class OTPRequest(BaseModel):
    email: EmailStr


class OTPVerifyRequest(BaseModel):
    email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- Expense Schemas ---
class ExpenseCreateRequest(BaseModel):
    amount: float = Field(..., gt=0)
    category: str
    description: str
    receipt_url: Optional[str] = None


class ExpenseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    amount: float
    category: str
    status: str
    created_at: datetime
    receipt_url: Optional[str] = None
    manager_note: Optional[str] = None


class ExpenseListResponse(BaseModel):
    total: int
    items: List[ExpenseResponse]


class DecisionRequest(BaseModel):
    status: str  # APPROVED or REJECTED
    manager_note: Optional[str] = None