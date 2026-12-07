# import os
# from sqlalchemy import create_engine
# from sqlalchemy.orm import sessionmaker, declarative_base

# # Use environment variable with a robust fallback for Docker networking
# DATABASE_URL = os.getenv(
#     "DATABASE_URL",
#     "postgresql+psycopg://smartuser:smartpassword@db:5432/smartexpense"
# )

# engine = create_engine(DATABASE_URL, echo=True)

# SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base = declarative_base()

# def get_session():
#     db = SessionLocal()
#     try:
#         yield db
#     finally:
#         db.close()

# import os
# from sqlmodel import create_engine,Session
# from sqlalchemy.orm import sessionmaker, declarative_base

# # PostgreSQL database URL with fallback for Docker networking
# DATABASE_URL = os.getenv(
#     "DATABASE_URL",
#     "postgresql+psycopg://smartuser:smartpassword@db:5432/smartexpense"
# )

# engine = create_engine(DATABASE_URL, echo=True)

# SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base = declarative_base()

# def init_db():
#     """Create database tables."""
#     from DatabaseLayer import models
#     Base.metadata.create_all(bind=engine)

# def get_session():
#     with Session(engine) as session:
#         yield session

import os
from sqlmodel import create_engine, Session, SQLModel

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://smartuser:smartpassword@db:5432/smartexpense"
)

engine = create_engine(DATABASE_URL, echo=True)

def init_db():
    """Create all SQLModel tables automatically on startup."""
    from DatabaseLayer import models  # noqa
    SQLModel.metadata.create_all(engine)

def get_session():
    """Dependency for FastAPI to yield a SQLModel session."""
    with Session(engine) as session:
        yield session