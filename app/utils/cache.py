"""
Redis cache utility module.

Provides async Redis client operations for caching with JSON serialization.
"""

import json
import logging
from typing import Any

import redis.asyncio as aioredis

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_redis_client: aioredis.Redis | None = None


async def get_redis_client() -> aioredis.Redis:
    """Get or create the Redis client instance."""
    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        _redis_client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_client


async def close_redis_client() -> None:
    """Close the Redis connection."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.close()
        _redis_client = None


async def cache_get(key: str) -> Any | None:
    """
    Get a value from Redis cache.

    Args:
        key: The cache key to look up.

    Returns:
        The cached value deserialized from JSON, or None if not found.
    """
    try:
        client = await get_redis_client()
        value = await client.get(key)
        if value is not None:
            return json.loads(value)
        return None
    except Exception as e:
        logger.warning("Redis cache get failed for key '%s': %s", key, str(e))
        return None


async def cache_set(key: str, value: Any, expire_seconds: int = 300) -> bool:
    """
    Set a value in Redis cache with expiration.

    Args:
        key: The cache key.
        value: The value to cache (will be JSON serialized).
        expire_seconds: TTL in seconds (default: 5 minutes).

    Returns:
        True if successful, False otherwise.
    """
    try:
        client = await get_redis_client()
        serialized = json.dumps(value, default=str)
        await client.set(key, serialized, ex=expire_seconds)
        return True
    except Exception as e:
        logger.warning("Redis cache set failed for key '%s': %s", key, str(e))
        return False


async def cache_delete(key: str) -> bool:
    """
    Delete a value from Redis cache.

    Args:
        key: The cache key to delete.

    Returns:
        True if successful, False otherwise.
    """
    try:
        client = await get_redis_client()
        await client.delete(key)
        return True
    except Exception as e:
        logger.warning("Redis cache delete failed for key '%s': %s", key, str(e))
        return False


async def cache_flush_pattern(pattern: str) -> bool:
    """
    Delete all keys matching a pattern from Redis cache.

    Args:
        pattern: The glob pattern to match keys (e.g., 'grants:*').

    Returns:
        True if successful, False otherwise.
    """
    try:
        client = await get_redis_client()
        keys = []
        async for key in client.scan_iter(match=pattern):
            keys.append(key)
        if keys:
            await client.delete(*keys)
        return True
    except Exception as e:
        logger.warning("Redis cache flush failed for pattern '%s': %s", pattern, str(e))
        return False
