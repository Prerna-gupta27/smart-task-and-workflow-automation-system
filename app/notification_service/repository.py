"""
Notification Repository — DB operations for notifications table.
"""
import uuid

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.constants import NotificationStatus
from app.notification_service.models import Notification


class NotificationRepository:
    """Data access layer for the notifications table."""

    async def create(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        message: str,
        notification_type: str,
    ) -> Notification:
        notif = Notification(
            user_id=user_id,
            message=message,
            notification_type=notification_type,
        )
        db.add(notif)
        await db.flush()
        await db.refresh(notif)
        return notif

    async def mark_sent(self, db: AsyncSession, notification_id: uuid.UUID) -> None:
        notif = await db.get(Notification, notification_id)
        if notif:
            notif.status = NotificationStatus.SENT
            await db.flush()

    async def mark_failed(self, db: AsyncSession, notification_id: uuid.UUID) -> None:
        notif = await db.get(Notification, notification_id)
        if notif:
            notif.status = NotificationStatus.FAILED
            await db.flush()

    async def list_for_user(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        offset: int = 0,
        limit: int = 20,
        status: str | None = None,
    ) -> tuple[list[Notification], int]:
        query = select(Notification).where(Notification.user_id == user_id)
        count_query = select(func.count()).select_from(Notification).where(
            Notification.user_id == user_id
        )

        if status:
            query = query.where(Notification.status == status)
            count_query = count_query.where(Notification.status == status)

        total = (await db.execute(count_query)).scalar_one()
        query = query.offset(offset).limit(limit).order_by(Notification.created_at.desc())
        items = list((await db.execute(query)).scalars().all())
        return items, total

    async def get_pending(self, db: AsyncSession, limit: int = 100) -> list[Notification]:
        result = await db.execute(
            select(Notification)
            .where(Notification.status == NotificationStatus.PENDING)
            .limit(limit)
            .order_by(Notification.created_at.asc())
        )
        return list(result.scalars().all())
