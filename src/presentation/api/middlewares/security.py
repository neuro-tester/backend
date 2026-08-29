import asyncio
import logging
import time
import uuid

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from src.config import config
from src.presentation.api.middlewares.cors_policy import is_allowed_cors_origin
from src.presentation.api.middlewares.rate_limiter import get_client_ip, normalized_path

logger = logging.getLogger(__name__)


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Отклоняет слишком большие HTTP bodies до обработки маршрута."""

    async def dispatch(self, request: Request, call_next) -> Response:
        content_length = request.headers.get("content-length")
        if content_length and content_length.isdigit():
            size = int(content_length)
            if size > config.REQUEST_MAX_BODY_SIZE_BYTES:
                logger.warning(
                    "request_body_too_large ip=%s method=%s path=%s size=%s limit=%s",
                    get_client_ip(request),
                    request.method,
                    request.url.path,
                    size,
                    config.REQUEST_MAX_BODY_SIZE_BYTES,
                )
                return JSONResponse(
                    status_code=413,
                    content={
                        "success": False,
                        "error_code": 413,
                        "data": {"max_body_size_bytes": config.REQUEST_MAX_BODY_SIZE_BYTES},
                        "details": "Request body is too large",
                    },
                )
        return await call_next(request)


class RequestTimeoutMiddleware(BaseHTTPMiddleware):
    """Ограничивает максимальное время обработки одного HTTP-запроса."""

    async def dispatch(self, request: Request, call_next) -> Response:
        path = normalized_path(request)
        if path == "/metrics":
            return await call_next(request)

        timeout = config.REQUEST_TIMEOUT_SECONDS
        if path.startswith("/generation-sequences"):
            timeout = config.GENERATION_REQUEST_TIMEOUT_SECONDS
        elif path.startswith("/executor"):
            timeout = max(timeout, 300.0)

        try:
            return await asyncio.wait_for(call_next(request), timeout=timeout)
        except asyncio.TimeoutError:
            logger.warning(
                "request_timeout ip=%s method=%s path=%s timeout=%s",
                get_client_ip(request),
                request.method,
                path,
                timeout,
            )
            return JSONResponse(
                status_code=504,
                content={
                    "success": False,
                    "error_code": 504,
                    "data": {"timeout_seconds": timeout},
                    "details": "Request processing timeout",
                },
            )


class OriginCheckMiddleware(BaseHTTPMiddleware):
    """Отклоняет состояние-меняющие запросы с чужого origin.

    Аутентификация построена на cookie и CSRF-токена нет, поэтому единственной
    защитой остается SameSite=lax. Проверка Origin закрывает оставшиеся сценарии
    (например, кросс-сайтовый fetch с credentials).

    Запросы без Origin пропускаются: их шлют не браузеры - curl, серверные
    интеграции, а также сам браузер для части навигаций.
    """

    SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})

    async def dispatch(self, request: Request, call_next) -> Response:
        if not config.CSRF_ENFORCE_ORIGIN or request.method in self.SAFE_METHODS:
            return await call_next(request)

        origin = request.headers.get("origin")
        if origin and not is_allowed_cors_origin(origin):
            logger.warning(
                "request_origin_rejected ip=%s method=%s path=%s",
                get_client_ip(request),
                request.method,
                normalized_path(request),
            )
            return JSONResponse(
                status_code=403,
                content={
                    "success": False,
                    "error_code": 403,
                    "data": {},
                    "details": "Request origin is not allowed",
                },
            )

        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Добавляет базовые защитные HTTP headers."""

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        if request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https":
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Единый безопасный request log без body, cookies и токенов."""

    async def dispatch(self, request: Request, call_next) -> Response:
        path = normalized_path(request)
        if path == "/metrics":
            return await call_next(request)

        request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        request.state.request_id = request_id
        start_time = time.perf_counter()
        response = None

        try:
            response = await call_next(request)
            return response
        finally:
            duration_ms = (time.perf_counter() - start_time) * 1000
            status_code = getattr(response, "status_code", 500)
            log_level = logging.WARNING if status_code >= 400 else logging.INFO
            logger.log(
                log_level,
                "http_request request_id=%s ip=%s method=%s path=%s status=%s duration_ms=%.2f",
                request_id,
                get_client_ip(request),
                request.method,
                path,
                status_code,
                duration_ms,
            )
            if response is not None:
                response.headers.setdefault("X-Request-ID", request_id)
