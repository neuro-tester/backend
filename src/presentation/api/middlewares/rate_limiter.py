import time

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from src.config import config


class RedisRateLimitMiddleware(BaseHTTPMiddleware):
    """Ограничивает частоту запросов по IP-адресу через Redis."""

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.method == "OPTIONS" or request.url.path in {"/docs", "/redoc", "/openapi.json", "/metrics"}:
            return await call_next(request)

        redis = getattr(request.app.state, "redis", None)
        if redis is None:
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        window = config.RATE_LIMIT_WINDOW_SECONDS
        bucket = int(time.time() // window)
        key = f"rate-limit:{client_ip}:{bucket}"

        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, window)

        if count > config.RATE_LIMIT_REQUESTS:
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
