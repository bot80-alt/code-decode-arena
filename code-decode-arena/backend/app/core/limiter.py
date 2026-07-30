from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings

limiter = Limiter(key_func=get_remote_address, default_limits=[], enabled=settings.rate_limit_enabled)


def limit(rule: str):
    """Apply slowapi limit when enabled; no-op decorator otherwise."""
    if not settings.rate_limit_enabled:

        def decorator(func):
            return func

        return decorator
    return limiter.limit(rule)
