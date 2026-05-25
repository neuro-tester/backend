from fastapi import FastAPI, HTTPException
from starlette.middleware.cors import CORSMiddleware

from src.presentation.api import base_router
from src.presentation.api.middlewares.rate_limiter import RedisRateLimitMiddleware
from src.presentation.lifespan.app_exceptions import app_exception_handler
from src.presentation.lifespan.lifespan import lifespan


class AppCreator:
    def __init__(self):
        self.app = FastAPI(lifespan=lifespan)

    def register_cors_middleware(self):
        """Регистрирует CORS middleware в приложении FastAPI."""
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        return self

    def register_rate_limit_middleware(self):
        """Регистрирует ограничение частоты запросов."""
        self.app.add_middleware(RedisRateLimitMiddleware)
        return self

    def register_error_handlers(self):
        """Регистрирует обработчики исключений приложения."""
        self.app.add_exception_handler(HTTPException, app_exception_handler)
        self.app.add_exception_handler(Exception, app_exception_handler)
        return self

    def register_routers(self):
        """Регистрирует маршрутизаторы приложения."""
        self.app.include_router(base_router)
        return self

    def get_app(self):
        """Возвращает сконфигурированное приложение FastAPI."""
        return self.app
