"""
Pydantic schemas for Notification Service.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel

from app.common.constants import NotificationStatus, NotificationType


class NotificationResponse(BaseModel):
    model_config = {"from_attributes": True}

    notification_id: uuid.UUID
    user_id: uuid.UUID
    message: str
    notification_type: NotificationType
    status: NotificationStatus
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: list[NotificationResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool
