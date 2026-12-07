from sqlmodel import SQLModel
from DatabaseLayer.db import engine
from DatabaseLayer.models import User, OTPCode, Expense

def init_db():
    SQLModel.metadata.create_all(engine)

if __name__=="__main__":
    print("Initializing database tables...")
    init_db()
    print("Database tables created successfully!")