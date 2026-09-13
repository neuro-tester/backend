import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from src.application.common.exceptions import (
    ApplicationError,
    EmptyGenerationError,
    GenerationError,
    NotFoundError,
    PermissionDeniedError,
)
from src.presentation.cors_policy import is_allowed_cors_origin
from src.presentation.schemas.api_schemas.response_schemas import ErrorResponse

logger = logging.getLogger(__name__)


def with_cors_headers(request: Request, response: JSONResponse) -> JSONResponse:
    """Добавляет CORS headers к error response, если запрос пришел с разрешенного origin."""
    origin = request.headers.get("origin")
    if origin and is_allowed_cors_origin(origin):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Vary"] = "Origin"
    request_id = getattr(request.state, "request_id", None)
    if request_id:
        response.headers["X-Request-ID"] = request_id
    return response


async def app_exception_handler(request: Request, exc: Exception):
    """Преобразует исключения приложения в HTTP-ответы единого формата."""
    request_id = getattr(request.state, "request_id", "-")
    if isinstance(exc, HTTPException):
        logger.warning(
            "http_exception request_id=%s method=%s path=%s status=%s detail=%s",
            request_id,
            request.method,
            request.url.path,
            exc.status_code,
            exc.detail,
        )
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
        logger.info("app_exception request_id=%s type=EmptyGenerationError path=%s", request_id, request.url.path)
        return with_cors_headers(
            request,
            JSONResponse(
                status_code=404,
                content=ErrorResponse(error_code=404, details=str(exc)).model_dump(),
            ),
        )
    if isinstance(exc, NotFoundError):
        logger.info("app_exception request_id=%s type=NotFoundError path=%s", request_id, request.url.path)
        return with_cors_headers(
            request,
            JSONResponse(
                status_code=404,
                content=ErrorResponse(error_code=404, details=str(exc)).model_dump(),
            ),
        )
    if isinstance(exc, PermissionDeniedError):
        logger.warning("app_exception request_id=%s type=PermissionDeniedError path=%s", request_id, request.url.path)
        return with_cors_headers(
            request,
            JSONResponse(
                status_code=401,
                content=ErrorResponse(error_code=401, details=str(exc)).model_dump(),
            ),
        )
    if isinstance(exc, GenerationError):
        logger.error("app_exception request_id=%s type=GenerationError path=%s details=%s", request_id, request.url.path, str(exc)[:500])
        return with_cors_headers(
            request,
            JSONResponse(
                status_code=500,
                content=ErrorResponse(error_code=500, details=str(exc)).model_dump(),
            ),
        )
    if isinstance(exc, ApplicationError):
        logger.warning("app_exception request_id=%s type=ApplicationError path=%s details=%s", request_id, request.url.path, str(exc)[:500])
        return with_cors_headers(
            request,
            JSONResponse(
                status_code=400,
                content=ErrorResponse(error_code=400, details=str(exc)).model_dump(),
            ),
        )
    logger.exception("unhandled_exception request_id=%s method=%s path=%s", request_id, request.method, request.url.path)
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


def register_app_exception_handlers(app: FastAPI) -> None:
    """Регистрирует ожидаемые ошибки отдельно от серверного catch-all."""
    app.add_exception_handler(HTTPException, app_exception_handler)
    app.add_exception_handler(ApplicationError, app_exception_handler)
    app.add_exception_handler(Exception, app_exception_handler)
