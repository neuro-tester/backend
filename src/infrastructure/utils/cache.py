import hashlib
from collections.abc import Callable
from typing import Any

from fastapi import Request, Response

from src.config import config


def authenticated_request_key_builder(
        func: Callable[..., Any],
        namespace: str = "",
        *,
        request: Request | None = None,
        response: Response | None = None,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
) -> str:
    """Строит cache key по запросу и токену, игнорируя per-request зависимости."""
    if request is None:
        raw_key = f"{func.__module__}:{func.__name__}:{args}:{kwargs}"
    else:
        access_token = request.cookies.get(config.AUTH_ACCESS_COOKIE_NAME, "")
        raw_key = f"{request.method}:{request.url.path}:{request.url.query}:{access_token}"
    digest = hashlib.md5(raw_key.encode()).hexdigest()
    return f"{namespace}:{digest}"
