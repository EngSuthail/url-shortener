"""Redis cache-aside for redirects.

The cache is an optimisation, NOT the source of truth (Postgres is):
- Every Redis error or timeout is logged and treated as a miss -> FAIL OPEN.
- Redis is not synced with Postgres; entries simply expire (TTL) or get
  evicted (allkeys-lru). A future delete feature must also DEL the key.
"""
import logging

import redis.asyncio as redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from redis.exceptions import RedisError

from app.config import (
    CACHE_TTL_SECONDS,
    NEGATIVE_CACHE_TTL_SECONDS,
    REDIS_TIMEOUT_SECONDS,
    REDIS_URL,
)

# Uvicorn already prints this logger, so our warnings show up in `docker compose logs`.
log = logging.getLogger("uvicorn.error")

NOT_FOUND = "__none__"  # negative-cache marker: "we checked Postgres, this code doesn't exist"
UNAVAILABLE = object()  # returned when Redis errored/timed out -> caller should skip the SET too

client = redis.Redis.from_url(
    REDIS_URL,
    decode_responses=True,                     # return str, not bytes
    socket_connect_timeout=REDIS_TIMEOUT_SECONDS,
    socket_timeout=REDIS_TIMEOUT_SECONDS,      # a hung Redis costs at most ~50 ms per request
    retry=Retry(NoBackoff(), 0),               # redis-py retries 10x by default -> would break fail open
)


def _key(code: str) -> str:
    return f"url:{code}"


async def get_url(code: str) -> str | None | object:
    """Returns the long URL (hit), NOT_FOUND (negative hit), None (miss) or UNAVAILABLE (Redis down)."""
    try:
        return await client.get(_key(code))
    except (RedisError, OSError) as exc:
        log.warning("cache GET failed, falling back to Postgres: %r", exc)
        return UNAVAILABLE


async def set_url(code: str, long_url: str) -> None:
    await _set(code, long_url, CACHE_TTL_SECONDS)


async def set_not_found(code: str) -> None:
    await _set(code, NOT_FOUND, NEGATIVE_CACHE_TTL_SECONDS)


async def _set(code: str, value: str, ttl: int) -> None:
    try:
        await client.set(_key(code), value, ex=ttl)  # SET key value EX ttl
    except (RedisError, OSError) as exc:
        log.warning("cache SET failed (ignored): %r", exc)  # the user still gets their answer


async def ping() -> bool:
    try:
        return await client.ping()
    except (RedisError, OSError):
        return False


async def close() -> None:
    await client.aclose()