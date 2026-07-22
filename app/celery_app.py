"""
Celery application instance.
Broker and result backend are both Redis (configured via env vars).
"""
from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery_app = Celery(
    "stwas",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.notification_service.tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

# ─── Periodic Task Schedule (celery beat) ──────────────────────────────────────
celery_app.conf.beat_schedule = {
    # Check for tasks due within 24 hours — runs daily at 8 AM UTC
    "daily-due-date-reminders": {
        "task": "app.notification_service.tasks.send_due_date_reminders",
        "schedule": crontab(hour=8, minute=0),
    },
    # Flush pending notifications every 5 minutes
    "flush-notification-queue": {
        "task": "app.notification_service.tasks.process_notification_queue",
        "schedule": crontab(minute="*/5"),
    },
}
