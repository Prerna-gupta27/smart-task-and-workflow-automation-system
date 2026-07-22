"""
User Service — business logic for user management.
"""
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.service import AuthService
from app.common.exceptions import AlreadyExistsException, ForbiddenException, NotFoundException
from app.user_management.models import User
from app.user_management.repository import UserRepository
from app.user_management.schemas import ChangePasswordRequest, UpdateUserRequest, UserResponse

auth_service = AuthService()
user_repo = UserRepository()


class UserService:
    """Business logic layer for user management."""

    async def get_user(self, db: AsyncSession, user_id: uuid.UUID) -> UserResponse:
        user = await user_repo.get_by_id(db, user_id)
        if not user:
            raise NotFoundException("User", str(user_id))
        return UserResponse.model_validate(user)

    async def list_users(
        self,
        db: AsyncSession,
        page: int,
        page_size: int,
        role: str | None = None,
        is_active: bool | None = None,
    ) -> dict:
        offset = (page - 1) * page_size
        users, total = await user_repo.list_users(db, offset, page_size, role, is_active)
        total_pages = max(1, (total + page_size - 1) // page_size)
        return {
            "items": [UserResponse.model_validate(u) for u in users],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1,
        }

    async def update_user(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        payload: UpdateUserRequest,
        current_user: User,
    ) -> UserResponse:
        target = await user_repo.get_by_id(db, user_id)
        if not target:
            raise NotFoundException("User", str(user_id))

        # Only admins can change roles; users can only update themselves
        if payload.role and current_user.role != "admin":
            raise ForbiddenException("Only admins can change user roles")

        if payload.email and payload.email != target.email:
            existing = await user_repo.get_by_email(db, payload.email)
            if existing:
                raise AlreadyExistsException(f"Email '{payload.email}' is already in use")

        updated = await user_repo.update(
            db,
            target,
            name=payload.name,
            email=payload.email,
            role=payload.role,
            is_active=payload.is_active,
        )
        return UserResponse.model_validate(updated)

    async def change_password(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        payload: ChangePasswordRequest,
    ) -> dict:
        user = await user_repo.get_by_id(db, user_id)
        if not user:
            raise NotFoundException("User", str(user_id))

        if not auth_service.verify_password(payload.current_password, user.password_hash):
            raise ForbiddenException("Current password is incorrect")

        new_hash = auth_service.hash_password(payload.new_password)
        await user_repo.update(db, user, password_hash=new_hash)
        return {"success": True, "message": "Password updated successfully"}
