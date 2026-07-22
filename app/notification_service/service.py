"""
Notification Service — business logic for creating and queuing notifications.
Uses the in-memory Queue data structure to buffer notifications before Celery processes them.
"""
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.data_structures.queue import notification_queue
from app.common.exceptions import NotFoundException
from app.notification_service.repository import NotificationRepository
from app.notification_service.schemas import NotificationListResponse, NotificationResponse

notif_repo = NotificationRepository()


class NotificationService:
    """Manages notification creation, queueing, and retrieval."""

    async def create_notification(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        message: str,
        notification_type: str,
    ) -> NotificationResponse:
        """Persist a notification to DB and enqueue it for delivery."""
        notif = await notif_repo.create(db, user_id, message, notification_type)

        # Enqueue to the in-memory FIFO Queue for processing
        notification_queue.enqueue({
            "notification_id": str(notif.notification_id),
            "user_id": str(user_id),
            "message": message,
            "type": notification_type,
        })

        return NotificationResponse.model_validate(notif)

    async def get_my_notifications(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        page: int,
        page_size: int,
        status: str | None,
    ) -> NotificationListResponse:
        offset = (page - 1) * page_size
        items, total = await notif_repo.list_for_user(db, user_id, offset, page_size, status)
        total_pages = max(1, (total + page_size - 1) // page_size)
        return NotificationListResponse(
            items=[NotificationResponse.model_validate(n) for n in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        )

    def get_queue_status(self) -> dict:
        """Return the current in-memory queue depth (admin diagnostic)."""
        return {
            "queue_depth": notification_queue.size(),
            "is_empty": notification_queue.is_empty(),
        }
