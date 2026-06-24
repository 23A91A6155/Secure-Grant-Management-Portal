"""
Async database session and Redis connection factories.

Provides:
* ``async_engine``  – the shared SQLAlchemy async engine
* ``AsyncSessionLocal`` – a session factory bound to that engine
* ``get_db()``      – FastAPI-compatible async generator yielding sessions
* ``get_redis()``   – returns an ``redis.asyncio`` connection
"""

from collections.abc import AsyncGenerator

import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings

settings = get_settings()

# ── SQLAlchemy async engine ───────────────────────────────────────────────
async_engine = create_async_engine(
    settings.DATABASE_URL,
    echo=(settings.ENVIRONMENT == "development"),
    future=True,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
)

# ── Session factory ──────────────────────────────────────────────────────
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields an async database session.

    The session is automatically closed when the request finishes,
    regardless of whether an exception occurred.

    Usage
    -----
    .. code-block:: python

        @router.get("/items")
        async def list_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


def get_redis() -> aioredis.Redis:
    """Return an async Redis client connected to the configured URL.

    The caller is responsible for closing the connection when done
    (or using it as a context manager).

    Returns
    -------
    redis.asyncio.Redis
        An async Redis connection instance.
    """
    return aioredis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
    )


# Aliases used by other modules (main.py, seed.py)
engine = async_engine
async_session_factory = AsyncSessionLocal
