from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+psycopg://smartuser:smartpassword@db:5432/smartexpense"
    REDIS_URL: str = "redis://redis:6379/0"
    SMTP_HOST: str = "mailpit"
    SMTP_PORT: int = 1025
    JWT_SECRET: str = "change-this-secret-in-production"

    class Config:
        env_file = ".env"

settings = Settings()