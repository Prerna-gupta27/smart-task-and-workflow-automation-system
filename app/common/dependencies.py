"""
FastAPI shared dependencies: DB session, current user, role guards.
"""
import uuid
from typing import Annotated

import redis.asyncio as aioredis
from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.constants import UserRole
from app.common.exceptions import ForbiddenException, UnauthorizedException
from app.config import settings
from app.database import get_db

security = HTTPBearer()


# ─── Lazy imports to avoid circular deps ──────────────────────────────────────
def _get_auth_service():
    from app.auth.service import AuthService
    return AuthService()


def _get_user_repository():
    from app.user_management.repository import UserRepository
    return UserRepository()


# ─── Redis Dependency ──────────────────────────────────────────────────────────
_redis_pool: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_pool


# ─── Database Session ──────────────────────────────────────────────────────────
DBSession = Annotated[AsyncSession, Depends(get_db)]
RedisClient = Annotated[aioredis.Redis, Depends(get_redis)]


# ─── Current User Dependency ───────────────────────────────────────────────────
async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    db: DBSession,
) -> dict:
    """
    Validates the Bearer JWT and returns the authenticated user dict.
    Raises UnauthorizedException on invalid / expired token.
    """
    from app.auth.service import AuthService
    from app.user_management.repository import UserRepository

    auth_service = AuthService()
    user_repo = UserRepository()

    token = credentials.credentials
    payload = auth_service.decode_access_token(token)

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException("Token payload missing subject")

    user = await user_repo.get_by_id(db, uuid.UUID(user_id))
    if user is None or not user.is_active:
        raise UnauthorizedException("User not found or inactive")

    return user


CurrentUser = Annotated[dict, Depends(get_current_user)]


# ─── Role-Based Access Control Guards ─────────────────────────────────────────
def require_roles(*roles: UserRole):
    """Factory that returns a dependency enforcing one of the given roles."""

    async def role_checker(current_user: CurrentUser) -> dict:
        if current_user.role not in roles:
            raise ForbiddenException(
                f"This action requires one of the roles: {[r.value for r in roles]}"
            )
        return current_user

    return role_checker


def require_admin():
    return require_roles(UserRole.ADMIN)


def require_manager_or_admin():
    return require_roles(UserRole.ADMIN, UserRole.MANAGER)
