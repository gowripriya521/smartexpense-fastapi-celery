from fastapi import Depends, HTTPException, status, Header
from sqlmodel import Session, select
from DatabaseLayer.db import get_session
from DatabaseLayer.models import User
from ServiceLayer.auth_service import decode_access_token

def get_current_user(authorization = Header(...), session: Session = Depends(get_session)):
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError()
        payload = decode_access_token(token)
        email = payload.get("sub")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )
    
    user = session.exec(select(User).where(User.email == email)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user

def require_manager(current_user = Depends(get_current_user)):
    if current_user.role != "MANAGER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operation permitted for managers only"
        )
    return current_user


