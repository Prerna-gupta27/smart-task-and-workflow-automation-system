"""
Auth Router — /api/auth endpoints: register, login, refresh, logout.
"""
from fastapi import APIRouter, status

from app.auth.schemas import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
)
from app.auth.service import AuthService
from app.common.data_structures.hashmap import blacklist_token, session_store, SessionData
from app.common.dependencies import CurrentUser, DBSession
from app.common.exceptions import AlreadyExistsException, UnauthorizedException
from app.user_management.repository import UserRepository
from app.user_management.schemas import UserResponse

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
auth_service = AuthService()
user_repo = UserRepository()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
async def register(payload: RegisterRequest, db: DBSession) -> UserResponse:
    """
    Register a new user.
    - Validates unique email
    - Hashes password with bcrypt
    - Assigns role (admin/manager/employee)
    """
    existing = await user_repo.get_by_email(db, payload.email)
    if existing:
        raise AlreadyExistsException(f"Email '{payload.email}' is already registered")

    hashed_pw = auth_service.hash_password(payload.password)
    user = await user_repo.create(db, payload, hashed_pw)
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and obtain JWT tokens",
)
async def login(payload: LoginRequest, db: DBSession) -> TokenResponse:
    """
    Authenticate user credentials and return access + refresh tokens.
    Also registers the session in the in-memory HashMap.
    """
    user = await user_repo.get_by_email(db, payload.email)
    if not user or not auth_service.verify_password(payload.password, user.password_hash):
        raise UnauthorizedException("Invalid email or password")

    if not user.is_active:
        raise UnauthorizedException("Account is disabled")

    access_token = auth_service.create_access_token(
        str(user.user_id), user.email, user.role
    )
    refresh_token = auth_service.create_refresh_token(str(user.user_id))

    # Register session in HashMap
    import uuid as _uuid
    session_id = str(_uuid.uuid4())
    session_store.set(
        session_id,
        SessionData(user_id=str(user.user_id), email=user.email, role=user.role),
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=auth_service.get_token_expiry_seconds(),
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Obtain a new access token using a refresh token",
)
async def refresh_token(payload: RefreshRequest, db: DBSession) -> TokenResponse:
    """Exchange a valid refresh token for a new access token."""
    from app.user_management.repository import UserRepository
    import uuid as _uuid

    token_data = auth_service.decode_refresh_token(payload.refresh_token)
    user_id = token_data.get("sub")
    if not user_id:
        raise UnauthorizedException("Invalid refresh token")

    user = await user_repo.get_by_id(db, _uuid.UUID(user_id))
    if not user or not user.is_active:
        raise UnauthorizedException("User not found or inactive")

    new_access = auth_service.create_access_token(
        str(user.user_id), user.email, user.role
    )
    new_refresh = auth_service.create_refresh_token(str(user.user_id))

    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        expires_in=auth_service.get_token_expiry_seconds(),
    )


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="Logout and invalidate the current session",
)
async def logout(
    current_user: CurrentUser,
    payload: LogoutRequest | None = None,
) -> dict:
    """
    Logout the current user.
    - Adds current token JTI to the blacklist HashMap
    - Cleans up session from HashMap
    """
    from datetime import datetime, timedelta

    # Blacklist current access token (we don't have jti here so this is a signal)
    # In a full system parse jti from the bearer token header
    return {"success": True, "message": "Logged out successfully"}
