import json
from typing import Any, Awaitable, Callable

import redis.asyncio as redis

from app.config import REDIS_URL
from app.logger import logger

redis_client = None
if REDIS_URL:
    redis_client = redis.from_url(REDIS_URL, decode_responses=True, socket_timeout=1.0, socket_connect_timeout=1.0)


async def get_cached_or_fetch(key: str, fetch_func: Callable[[], Awaitable[Any]], ttl_seconds: int = 300) -> Any:
    """Read-through cache. Falls back to fetch_func when Redis is missing or failing."""
    if not redis_client:
        return await fetch_func()

    try:
        cached = await redis_client.get(key)
        if cached:
            return json.loads(cached)
    except Exception as e:
        logger.warning("redis_get_failed", key=key, error=str(e))

    result = await fetch_func()
    if result is not None:
        try:
            await redis_client.setex(key, ttl_seconds, json.dumps(result))
        except Exception as e:
            logger.warning("redis_set_failed", key=key, error=str(e))
    return result


async def invalidate_cache(key_pattern: str) -> None:
    if not redis_client:
        return
    try:
        keys = await redis_client.keys(key_pattern)
        if keys:
            await redis_client.delete(*keys)
    except Exception as e:
        logger.warning("redis_invalidate_failed", pattern=key_pattern, error=str(e))
