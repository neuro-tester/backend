import re

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

from src.application.common.exceptions import (
    ApplicationError,
    EmptyGenerationError,
    GenerationError,
    NotFoundError,
    PermissionDeniedError,
)
from src.config import config
from src.presentation.schemas.api_schemas.response_schemas import ErrorResponse


def is_allowed_cors_origin(origin: str) -> bool:
    """Проверяет, можно ли вернуть CORS headers для origin."""
    allow_origins = {
        item.strip()
        for item in config.CORS_ALLOW_ORIGINS.split(",")
        if item.strip()
    }
    if origin in allow_origins:
        return True
    return bool(config.CORS_ALLOW_ORIGIN_REGEX and re.fullmatch(config.CORS_ALLOW_ORIGIN_REGEX, origin))


def with_cors_headers(request: Request, response: JSONResponse) -> JSONResponse:
    """Добавляет CORS headers к error response, если запрос пришел с разрешенного origin."""
    origin = request.headers.get("origin")
    if origin and is_allowed_cors_origin(origin):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Vary"] = "Origin"
    return response


async def app_exception_handler(request: Request, exc: Exception):
    """Преобразует исключения приложения в HTTP-ответы единого формата."""
    if isinstance(exc, HTTPException):
        return with_cors_headers(
            request,
            JSONResponse(
                status_code=exc.status_code,
                content=ErrorResponse(
                    error_code=exc.status_code,
                    details=exc.detail,
                ).model_dump()
            ),
        )
    if isinstance(exc, EmptyGenerationError):
        return with_cors_headers(
            request,
            JSONResponse(
                status_code=404,
                content=ErrorResponse(error_code=404, details=str(exc)).model_dump(),
            ),
        )
    if isinstance(exc, NotFoundError):
        return with_cors_headers(
            request,
            JSONResponse(
                status_code=404,
                content=ErrorResponse(error_code=404, details=str(exc)).model_dump(),
            ),
        )
    if isinstance(exc, PermissionDeniedError):
        return with_cors_headers(
            request,
            JSONResponse(
                status_code=401,
                content=ErrorResponse(error_code=401, details=str(exc)).model_dump(),
            ),
        )
    if isinstance(exc, GenerationError):
        return with_cors_headers(
            request,
            JSONResponse(
                status_code=500,
                content=ErrorResponse(error_code=500, details=str(exc)).model_dump(),
            ),
        )
    if isinstance(exc, ApplicationError):
        return with_cors_headers(
            request,
            JSONResponse(
                status_code=400,
                content=ErrorResponse(error_code=400, details=str(exc)).model_dump(),
            ),
        )
    return with_cors_headers(
        request,
        JSONResponse(
            status_code=500,
            content=ErrorResponse(
                details="Server error",
                error_code=500,
            ).model_dump()
        ),
    )
