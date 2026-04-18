from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

from src.schemas.api_schemas.response_schemas import ErrorResponse


async def app_exception_handler(_: Request, exc: Exception):
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                error_code=exc.status_code,
                details=exc.detail,
            ).model_dump()
        )
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            details="Server error",
            error_code=500,
        ).model_dump()
    )