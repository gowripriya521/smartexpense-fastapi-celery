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
