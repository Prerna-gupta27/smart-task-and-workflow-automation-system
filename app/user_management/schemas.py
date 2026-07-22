"""
Pydantic schemas for User Management.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, field_validator

from app.common.constants import UserRole


# ─── Request Schemas ───────────────────────────────────────────────────────────
class UpdateUserRequest(BaseModel):
    name: str | None = None
    email: EmailStr | None = None
    role: UserRole | None = None
    is_active: bool | None = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("New password must be at least 8 characters")
        return v


# ─── Response Schemas ──────────────────────────────────────────────────────────
class UserResponse(BaseModel):
    model_config = {"from_attributes": True}

    user_id: uuid.UUID
    name: str
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime


class UserListResponse(BaseModel):
    items: list[UserResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool
