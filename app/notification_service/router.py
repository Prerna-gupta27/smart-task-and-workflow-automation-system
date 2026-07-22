"""
Notification Router — /api/notifications endpoints.
"""
from fastapi import APIRouter, Depends, Query, status

from app.common.dependencies import CurrentUser, DBSession, require_manager_or_admin
from app.notification_service.schemas import NotificationListResponse
from app.notification_service.service import NotificationService

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])
notif_service = NotificationService()


@router.get(
    "",
    response_model=NotificationListResponse,
    summary="Get notifications for the current user",
)
async def get_my_notifications(
    db: DBSession,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
) -> NotificationListResponse:
    return await notif_service.get_my_notifications(
        db, current_user.user_id, page, page_size, status_filter
    )


@router.get(
    "/queue/status",
    summary="Check in-memory notification queue depth (Admin only)",
    dependencies=[Depends(require_manager_or_admin())],
)
async def get_queue_status(current_user: CurrentUser) -> dict:
    """Returns the current depth of the in-memory FIFO notification queue."""
    return notif_service.get_queue_status()
