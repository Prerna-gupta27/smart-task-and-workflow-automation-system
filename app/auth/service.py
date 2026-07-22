"""
Auth Service — JWT creation/validation and password hashing.
"""
import uuid
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.common.data_structures.hashmap import is_token_blacklisted
from app.common.exceptions import InvalidTokenException
from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """Handles all authentication-related business logic."""

    # ─── Password Utilities ────────────────────────────────────────────────────
    def hash_password(self, plain_password: str) -> str:
        return pwd_context.hash(plain_password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)

    # ─── Token Creation ────────────────────────────────────────────────────────
    def create_access_token(self, user_id: str, email: str, role: str) -> str:
        """Create a short-lived JWT access token."""
        now = datetime.now(timezone.utc)
        expire = now + timedelta(minutes=settings.access_token_expire_minutes)
        payload = {
            "sub": str(user_id),
            "email": email,
            "role": role,
            "jti": str(uuid.uuid4()),
            "iat": now,
            "exp": expire,
            "type": "access",
        }
        return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

    def create_refresh_token(self, user_id: str) -> str:
        """Create a long-lived JWT refresh token."""
        now = datetime.now(timezone.utc)
        expire = now + timedelta(days=settings.refresh_token_expire_days)
        payload = {
            "sub": str(user_id),
            "jti": str(uuid.uuid4()),
            "iat": now,
            "exp": expire,
            "type": "refresh",
        }
        return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

    # ─── Token Validation ──────────────────────────────────────────────────────
    def decode_access_token(self, token: str) -> dict:
        """Decode and validate an access token. Raises InvalidTokenException."""
        try:
            payload = jwt.decode(
                token,
                settings.jwt_secret_key,
                algorithms=[settings.jwt_algorithm],
            )
        except JWTError as exc:
            raise InvalidTokenException(str(exc)) from exc

        if payload.get("type") != "access":
            raise InvalidTokenException("Token is not an access token")

        jti = payload.get("jti", "")
        if is_token_blacklisted(jti):
            raise InvalidTokenException("Token has been revoked")

        return payload

    def decode_refresh_token(self, token: str) -> dict:
        """Decode and validate a refresh token."""
        try:
            payload = jwt.decode(
                token,
                settings.jwt_secret_key,
                algorithms=[settings.jwt_algorithm],
            )
        except JWTError as exc:
            raise InvalidTokenException(str(exc)) from exc

        if payload.get("type") != "refresh":
            raise InvalidTokenException("Token is not a refresh token")

        return payload

    def get_token_expiry_seconds(self) -> int:
        return settings.access_token_expire_minutes * 60
