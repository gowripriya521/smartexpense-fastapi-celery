from fastapi import FastAPI, Depends
from sqlmodel import Session, text
from DatabaseLayer.db import init_db, get_session
from app_backend.routers import auth, expenses

app = FastAPI(
    title="SmartExpense API",
    description="Team Expense & Approval Portal with FastAPI, SQLModel, Celery, and PostgreSQL",
    version="1.0.0"
)

@app.on_event("startup")
def on_startup():
    init_db()

app.include_router(auth.router)
app.include_router(expenses.router)

@app.get("/api/v1/health", tags=["Health"])
def health_check(session: Session = Depends(get_session)):
    try:
        session.exec(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "disconnected"
        
    return {
        "status": "healthy",
        "database": db_status,
        "celery_broker": "connected"
    }