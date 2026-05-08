from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

from src.application.common.exceptions import (
    ApplicationError,
    EmptyGenerationError,
    GenerationError,
    NotFoundError,
    PermissionDeniedError,
)
from src.presentation.schemas.api_schemas.response_schemas import ErrorResponse


async def app_exception_handler(_: Request, exc: Exception):
    """Преобразует исключения приложения в HTTP-ответы единого формата."""
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                error_code=exc.status_code,
                details=exc.detail,
            ).model_dump()
        )
    if isinstance(exc, EmptyGenerationError):
        return JSONResponse(
            status_code=404,
            content=ErrorResponse(error_code=404, details=str(exc)).model_dump(),
        )
    if isinstance(exc, NotFoundError):
        return JSONResponse(
            status_code=404,
            content=ErrorResponse(error_code=404, details=str(exc)).model_dump(),
        )
    if isinstance(exc, PermissionDeniedError):
        return JSONResponse(
            status_code=401,
            content=ErrorResponse(error_code=401, details=str(exc)).model_dump(),
        )
    if isinstance(exc, GenerationError):
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(error_code=500, details=str(exc)).model_dump(),
        )
    if isinstance(exc, ApplicationError):
        return JSONResponse(
            status_code=400,
            content=ErrorResponse(error_code=400, details=str(exc)).model_dump(),
        )
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            details="Server error",
            error_code=500,
        ).model_dump()
    )
