"""
Data Structure: HashMap (Session Store)

Used for fast O(1) session management and user lookups.

Use cases:
  - session_id → user_information
  - token blacklist (invalidated JWTs)
  - rate-limiting counters per user
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any


@dataclass
class SessionData:
    """Information stored per session in the HashMap."""
    user_id: str
    email: str
    role: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: datetime = field(default_factory=lambda: datetime.utcnow() + timedelta(hours=24))
    metadata: dict[str, Any] = field(default_factory=dict)

    def is_expired(self) -> bool:
        return datetime.utcnow() > self.expires_at


class SessionHashMap:
    """
    In-memory key-value store for session management.

    Time Complexity:
      set:    O(1)
      get:    O(1)
      delete: O(1)
      exists: O(1)

    Note: For production multi-worker deployments, this is backed by Redis.
    This class serves as the interface; swap _store for a Redis client.
    """

    def __init__(self) -> None:
        self._store: dict[str, SessionData] = {}

    def set(self, session_id: str, data: SessionData) -> None:
        """Store session data for a given session_id."""
        self._store[session_id] = data

    def get(self, session_id: str) -> SessionData | None:
        """Retrieve session data. Returns None if not found or expired."""
        data = self._store.get(session_id)
        if data is None:
            return None
        if data.is_expired():
            self.delete(session_id)
            return None
        return data

    def delete(self, session_id: str) -> bool:
        """Remove a session. Returns True if it existed."""
        return self._store.pop(session_id, None) is not None

    def exists(self, session_id: str) -> bool:
        """Return True if the session exists and is not expired."""
        return self.get(session_id) is not None

    def purge_expired(self) -> int:
        """Remove all expired sessions. Returns count of purged sessions."""
        expired = [sid for sid, data in self._store.items() if data.is_expired()]
        for sid in expired:
            del self._store[sid]
        return len(expired)

    def count(self) -> int:
        """Return the number of active sessions."""
        return len(self._store)

    def all_sessions(self) -> dict[str, SessionData]:
        """Return a shallow copy of the session store."""
        return dict(self._store)

    def __repr__(self) -> str:
        return f"SessionHashMap(active_sessions={self.count()})"


# ─── Module-level singleton ────────────────────────────────────────────────────
session_store = SessionHashMap()

# ─── Token Blacklist HashMap ───────────────────────────────────────────────────
# Maps invalidated JWT jti → expiry timestamp (for logout)
token_blacklist: dict[str, datetime] = {}


def blacklist_token(jti: str, expires_at: datetime) -> None:
    """Add a JWT ID to the blacklist (used on logout)."""
    token_blacklist[jti] = expires_at


def is_token_blacklisted(jti: str) -> bool:
    """Check if a token has been invalidated."""
    expiry = token_blacklist.get(jti)
    if expiry is None:
        return False
    if datetime.utcnow() > expiry:
        del token_blacklist[jti]  # clean up expired entry
        return False
    return True
