"""Redis client lifecycle helper (reconnect-safe via URL)."""

import logging
import redis

from app.config import get_redis_url

log = logging.getLogger("app.redis")

_redis_client: redis.Redis | None = None


def get_redis_client() -> redis.Redis | None:
    """Return a lazy Redis client configured from REDIS_URL, or None if unset."""
    global _redis_client
    url = get_redis_url()
    if not url:
        return None
    if _redis_client is None:
        _redis_client = redis.from_url(url, socket_connect_timeout=3)
    return _redis_client


def close_redis_client() -> None:
    """Close the shared Redis client on application shutdown."""
    global _redis_client
    if _redis_client is not None:
        try:
            _redis_client.close()
        except Exception as exc:
            log.warning("redis: close failed (%s)", type(exc).__name__)
        finally:
            _redis_client = None
