import os
from celery import Celery
from celery.schedules import crontab

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "smartexpense_worker",
    broker="redis://redis:6379/0",
    backend="redis://redis:6379/0",
    include=["CeleryLayer.tasks"] 
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "send-daily-pending-digest-every-morning": {
            "task": "CeleryLayer.tasks.send_daily_pending_digest",
            "schedule": crontab(hour=9, minute=0),
        },
    },
)