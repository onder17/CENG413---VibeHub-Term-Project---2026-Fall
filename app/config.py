"""Environment-based runtime configuration helpers."""

import os


def get_port() -> int:
    """Return the HTTP listen port from PORT env var, defaulting to 8080."""
    raw = (os.getenv("PORT") or "").strip()
    if not raw:
        return 8080
    try:
        port = int(raw)
        return port if 1 <= port <= 65535 else 8080
    except ValueError:
        return 8080


def get_database_url() -> str | None:
    """Return DATABASE_URL if configured and non-empty."""
    val = (os.getenv("DATABASE_URL") or "").strip()
    return val or None


def get_redis_url() -> str | None:
    """Return REDIS_URL if configured and non-empty."""
    val = (os.getenv("REDIS_URL") or "").strip()
    return val or None
