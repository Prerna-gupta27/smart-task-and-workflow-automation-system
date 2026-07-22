"""
User Router — /api/users endpoints.
"""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.common.constants import UserRole
from app.common.dependencies import CurrentUser, DBSession, require_manager_or_admin
from app.common.exceptions import ForbiddenException
from app.user_management.schemas import (
    ChangePasswordRequest,
    UpdateUserRequest,
    UserListResponse,
    UserResponse,
)
from app.user_management.service import UserService

router = APIRouter(prefix="/api/users", tags=["Users"])
user_service = UserService()


@router.get(
    "",
    response_model=UserListResponse,
    summary="List all users (Admin/Manager only)",
    dependencies=[Depends(require_manager_or_admin())],
)
async def list_users(
    db: DBSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    role: str | None = Query(default=None, description="Filter by role"),
    is_active: bool | None = Query(default=None, description="Filter by active status"),
) -> UserListResponse:
    result = await user_service.list_users(db, page, page_size, role, is_active)
    return UserListResponse(**result)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the currently authenticated user's profile",
)
async def get_me(current_user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get a user by ID",
)
async def get_user(
    user_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
) -> UserResponse:
    # Users can only view their own profile unless admin/manager
    if str(current_user.user_id) != str(user_id) and current_user.role not in (
        UserRole.ADMIN, UserRole.MANAGER
    ):
        raise ForbiddenException("You can only view your own profile")
    return await user_service.get_user(db, user_id)


@router.put(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update a user profile",
)
async def update_user(
    user_id: uuid.UUID,
    payload: UpdateUserRequest,
    db: DBSession,
    current_user: CurrentUser,
) -> UserResponse:
    # Users can only edit their own profile unless admin
    if str(current_user.user_id) != str(user_id) and current_user.role != UserRole.ADMIN:
        raise ForbiddenException("You can only edit your own profile")
    return await user_service.update_user(db, user_id, payload, current_user)


@router.put(
    "/{user_id}/password",
    status_code=status.HTTP_200_OK,
    summary="Change a user's password",
)
async def change_password(
    user_id: uuid.UUID,
    payload: ChangePasswordRequest,
    db: DBSession,
    current_user: CurrentUser,
) -> dict:
    if str(current_user.user_id) != str(user_id):
        raise ForbiddenException("You can only change your own password")
    return await user_service.change_password(db, user_id, payload)
