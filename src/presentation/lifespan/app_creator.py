import time
from hmac import compare_digest

from fastapi import FastAPI
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.requests import Request
from starlette.responses import Response
from starlette.middleware.cors import CORSMiddleware

from src.config import config
from src.presentation.api import base_router
from src.presentation.api.middlewares.rate_limiter import RedisRateLimitMiddleware, normalized_path
from src.presentation.api.middlewares.security import (
    OriginCheckMiddleware,
    RequestLoggingMiddleware,
    RequestSizeLimitMiddleware,
    RequestTimeoutMiddleware,
    SecurityHeadersMiddleware,
)
from src.presentation.cors_policy import allowed_origins, is_allowed_cors_origin
from src.presentation.lifespan.app_exceptions import register_app_exception_handlers
from src.presentation.lifespan.lifespan import lifespan

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "handler", "status"],
)
HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "handler"],
)


class AppCreator:
    def __init__(self):
        self.app = FastAPI(
            lifespan=lifespan,
            root_path="/api",
        )

    def register_cors_middleware(self):
        """Регистрирует CORS middleware в приложении FastAPI."""
        self.app.add_middleware(
            CORSMiddleware,
            # allow_origins=sorted(allowed_origins()),
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        @self.app.middleware("http")
        async def cors_headers_middleware(request: Request, call_next):
            response = await call_next(request)
            origin = request.headers.get("origin")
            if origin and is_allowed_cors_origin(origin):
                response.headers.setdefault("Access-Control-Allow-Origin", origin)
                response.headers.setdefault("Access-Control-Allow-Credentials", "true")
                response.headers.setdefault("Vary", "Origin")
            return response

        return self

    def register_rate_limit_middleware(self):
        """Регистрирует ограничение частоты запросов."""
        self.app.add_middleware(RedisRateLimitMiddleware)
        return self

    def register_security_middleware(self):
        """Регистрирует базовые защитные middleware."""
        self.app.add_middleware(OriginCheckMiddleware)
        self.app.add_middleware(RequestTimeoutMiddleware)
        self.app.add_middleware(RequestSizeLimitMiddleware)
        self.app.add_middleware(SecurityHeadersMiddleware)
        self.app.add_middleware(RequestLoggingMiddleware)
        return self

    def register_metrics(self):
        """Регистрирует endpoint Prometheus metrics."""
        @self.app.get("/metrics", include_in_schema=False)
        async def metrics(request: Request):
            # Метрики раскрывают список хендлеров и профиль трафика. Если задан
            # METRICS_TOKEN, отдаем их только предъявителю; пустой токен
            # сохраняет прежнее поведение для развертываний, где /metrics уже
            # закрыт на уровне reverse proxy.
            expected_token = config.METRICS_TOKEN.strip()
            if expected_token:
                provided = request.headers.get("x-metrics-token", "")
                if not compare_digest(provided, expected_token):
                    return Response(status_code=404)
            return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

        @self.app.middleware("http")
        async def metrics_middleware(request: Request, call_next):
            path = normalized_path(request)
            if path == "/metrics":
                return await call_next(request)

            start_time = time.perf_counter()
            response = await call_next(request)
            duration = time.perf_counter() - start_time
            route = request.scope.get("route")
            handler = getattr(route, "path", path)
            status = f"{response.status_code // 100}xx"

            HTTP_REQUESTS_TOTAL.labels(
                method=request.method,
                handler=handler,
                status=status,
            ).inc()
            HTTP_REQUEST_DURATION_SECONDS.labels(
                method=request.method,
                handler=handler,
            ).observe(duration)
            return response

        return self

    def register_error_handlers(self):
        """Регистрирует обработчики исключений приложения."""
        # Ожидаемые ошибки приложения должны проходить через ExceptionMiddleware.
        # Регистрация только catch-all Exception превращает их в ошибки сервера:
        # ServerErrorMiddleware отправляет ответ, а затем повторно выбрасывает
        # исключение, из-за чего 401 логировался как 500 и рвал авторизацию клиента.
        register_app_exception_handlers(self.app)
        return self

    def register_routers(self):
        """Регистрирует маршрутизаторы приложения."""
        self.app.include_router(base_router)
        return self

    def get_app(self):
        """Возвращает сконфигурированное приложение FastAPI."""
        return self.app
