import httpx
import pytest
from fastapi import FastAPI
from starlette.middleware.base import BaseHTTPMiddleware

from src.application.common.exceptions import PermissionDeniedError
from src.presentation.lifespan.app_exceptions import register_app_exception_handlers


@pytest.mark.asyncio
async def test_application_error_is_handled_without_becoming_server_error() -> None:
    app = FastAPI()

    async def pass_through(request, call_next):
        return await call_next(request)

    app.add_middleware(BaseHTTPMiddleware, dispatch=pass_through)
    register_app_exception_handlers(app)

    @app.get("/denied")
    async def denied():
        raise PermissionDeniedError("Не найден access-токен")

    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/denied")

    assert response.status_code == 401
    assert response.json()["details"] == "Не найден access-токен"
