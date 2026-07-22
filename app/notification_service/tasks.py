"""
Celery tasks for notification delivery and scheduled reminders.
"""
from datetime import date, timedelta

from app.celery_app import celery_app
from app.common.data_structures.queue import notification_queue
from app.common.logging_config import get_logger

logger = get_logger(__name__)


@celery_app.task(name="app.notification_service.tasks.process_notification_queue", bind=True, max_retries=3)
def process_notification_queue(self):
    """
    Drains the in-memory notification Queue and sends emails.
    Scheduled every 5 minutes via celery beat.
    
    In a production multi-worker system, this reads from a Redis-backed queue
    instead of the in-memory deque.
    """
    import asyncio

    processed = 0
    failed = 0

    items = notification_queue.drain()
    logger.info("Processing notification queue", items_count=len(items))

    for item in items:
        try:
            # Send email notification
            asyncio.run(_send_notification_email(item))
            processed += 1
        except Exception as exc:
            logger.error("Failed to process notification", item=item, error=str(exc))
            failed += 1

    return {"processed": processed, "failed": failed}


async def _send_notification_email(item: dict) -> None:
    """Helper to dispatch a single notification email."""
    from app.notification_service.email import send_email

    user_id = item.get("user_id", "")
    message = item.get("message", "")
    notif_type = item.get("type", "general")

    # In a real system: look up user email from DB or cache
    # For now, log the notification
    logger.info("Dispatching notification", user_id=user_id, type=notif_type, message=message)

    # Placeholder: build email and send
    # email = await user_repo.get_email_by_id(user_id)
    # if email:
    #     await send_email(email, f"STWAS Notification", f"<p>{message}</p>")


@celery_app.task(name="app.notification_service.tasks.send_due_date_reminders", bind=True)
def send_due_date_reminders(self):
    """
    Daily task (8 AM UTC) — finds tasks due within 24 hours and enqueues reminders.
    Uses the Priority Queue to surface most critical overdue tasks first.
    """
    import asyncio

    asyncio.run(_check_due_tasks())
    logger.info("Due date reminder scan completed")


async def _check_due_tasks() -> None:
    """Query DB for tasks due within 24 hours and enqueue reminder notifications."""
    from app.database import AsyncSessionFactory
    from app.task_management.repository import TaskRepository
    from app.common.data_structures.queue import notification_queue
    from app.common.constants import NotificationType

    due_cutoff = date.today() + timedelta(days=1)

    async with AsyncSessionFactory() as db:
        task_repo = TaskRepository()
        tasks = await task_repo.get_tasks_due_soon(db, due_cutoff)

        for task in tasks:
            notification_queue.enqueue({
                "type": NotificationType.REMINDER,
                "user_id": str(task.assigned_to),
                "message": f"Reminder: Task '{task.title}' is due on {task.due_date}",
                "task_id": str(task.task_id),
            })

        logger.info("Due date reminders queued", count=len(tasks))
