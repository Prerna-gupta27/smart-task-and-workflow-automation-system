"""
SQLAlchemy async engine + session factory wired to Supabase PostgreSQL.
Also exposes a supabase-py client for realtime / storage features.
"""
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# ─── SQLAlchemy Async Engine ───────────────────────────────────────────────────
# SQLite (used in tests) does not support pool_size / max_overflow args.
_is_sqlite = settings.database_url.startswith("sqlite")

_engine_kwargs = {"echo": settings.debug}
if not _is_sqlite:
    _engine_kwargs.update({"pool_size": 10, "max_overflow": 20, "pool_pre_ping": True})

engine = create_async_engine(settings.database_url, **_engine_kwargs)


AsyncSessionFactory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Shared declarative base for all SQLAlchemy models."""
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency — yields an async DB session per request."""
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
