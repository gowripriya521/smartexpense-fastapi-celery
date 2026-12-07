from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from datetime import datetime, timedelta,timezone
from DatabaseLayer.db import get_session
from DatabaseLayer.models import User, OTPCode
from DatabaseLayer.repo import UserRepository, OTPRepository
from app_backend.schemas import UserRegisterRequest, UserResponse, OTPRequest, OTPVerifyRequest, TokenResponse
from ServiceLayer.auth_service import generate_otp_code, hash_otp, create_access_token
from CeleryLayer.tasks import send_otp_email

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user_data: UserRegisterRequest, session: Session = Depends(get_session)):
    user_repo = UserRepository(session)
    if user_repo.get_by_email(user_data.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user = User(email=user_data.email, full_name=user_data.full_name, role=user_data.role)
    return user_repo.create(user)

@router.post("/request-otp", status_code=status.HTTP_202_ACCEPTED)
def request_otp(payload: OTPRequest, session: Session = Depends(get_session)):
    user_repo = UserRepository(session)
    otp_repo = OTPRepository(session)
    
    user = user_repo.get_by_email(payload.email)
    if not user:
        return {"message": "If the account exists, a 6-digit OTP has been sent to your email.", "expires_in_seconds": 300}
    
    code = generate_otp_code()
    code_hash = hash_otp(code)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
    
    otp_entry = OTPCode(email=payload.email, code_hash=code_hash, expires_at=expires_at)
    otp_repo.create(otp_entry)
    
    # Trigger Async Celery Task
    send_otp_email.delay(payload.email, code)
    
    return {"message": "If the account exists, a 6-digit OTP has been sent to your email.", "expires_in_seconds": 300}

@router.post("/verify-otp", response_model=TokenResponse)
def verify_otp(payload: OTPVerifyRequest, session: Session = Depends(get_session)):
    otp_repo = OTPRepository(session)
    user_repo = UserRepository(session)
    
    hashed_input = hash_otp(payload.otp)
    otp_record = otp_repo.get_valid_otp(payload.email, hashed_input)
    
    if not otp_record:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
    
    otp_record.is_used = True
    session.add(otp_record)
    
    user = user_repo.get_by_email(payload.email)
    if user and not user.is_verified:
        user.is_verified = True
        session.add(user)
        
    session.commit()
    
    token = create_access_token({"sub": user.email, "role": user.role})
    return TokenResponse(access_token=token)