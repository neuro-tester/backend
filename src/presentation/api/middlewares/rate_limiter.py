import time
import logging

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from src.config import config

logger = logging.getLogger(__name__)


def normalized_path(request: Request) -> str:
    """Возвращает path без root_path, если reverse proxy передал префикс /api."""
    path = request.url.path
    root_path = request.scope.get("root_path") or ""
    if root_path and path.startswith(root_path):
        stripped = path[len(root_path):]
        return stripped or "/"
    return path


def get_client_ip(request: Request) -> str:
    """Возвращает IP клиента с учетом доверенного reverse proxy."""
    if config.TRUST_PROXY_HEADERS:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",", 1)[0].strip() or "unknown"
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
    return request.client.host if request.client else "unknown"


def rate_limit_policy(path: str) -> tuple[int, int, str]:
    """Возвращает лимит, окно и имя политики для маршрута."""
    if path.startswith("/auth"):
        return config.RATE_LIMIT_AUTH_REQUESTS, config.RATE_LIMIT_AUTH_WINDOW_SECONDS, "auth"
    if path.startswith("/generation-sequences"):
        return config.RATE_LIMIT_GENERATION_REQUESTS, config.RATE_LIMIT_GENERATION_WINDOW_SECONDS, "generation"
    if path.startswith("/executor"):
        return config.RATE_LIMIT_EXECUTOR_REQUESTS, config.RATE_LIMIT_EXECUTOR_WINDOW_SECONDS, "executor"
    return config.RATE_LIMIT_REQUESTS, config.RATE_LIMIT_WINDOW_SECONDS, "default"


class RedisRateLimitMiddleware(BaseHTTPMiddleware):
    """Ограничивает частоту запросов по IP-адресу через Redis."""

    async def dispatch(self, request: Request, call_next) -> Response:
        path = normalized_path(request)
        if request.method == "OPTIONS" or path == "/metrics":
            return await call_next(request)

        redis = getattr(request.app.state, "redis", None)
        if redis is None:
            logger.warning("rate_limit_unavailable path=%s", path)
            return await call_next(request)

        client_ip = get_client_ip(request)
        limit, window, policy = rate_limit_policy(path)
        bucket = int(time.time() // window)
        key = f"rate-limit:{policy}:{client_ip}:{bucket}"

        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, window)

        if count > limit:
            logger.warning(
                "rate_limit_exceeded policy=%s ip=%s path=%s count=%s limit=%s window=%s",
                policy,
                client_ip,
                path,
                count,
                limit,
                window,
            )
            return JSONResponse(
                status_code=429,
                content={
                    "success": False,
                    "error_code": 429,
                    "data": {"retry_after_seconds": window},
                    "details": "Слишком много запросов",
                },
                headers={"Retry-After": str(window)},
            )

        return await call_next(request)
