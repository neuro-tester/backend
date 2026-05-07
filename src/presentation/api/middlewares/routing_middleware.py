from collections.abc import Awaitable
from typing import Any, Callable, Type, TypeVar, Sequence
from functools import wraps

from fastapi import APIRouter, params

from src.presentation.schemas.api_schemas.response_schemas import ErrorResponse, SuccessResponse, BaseResponse


def make_error_response(
        code: int,
        description: str,
        details: str,
        data: dict | None = None,
) -> dict:
    return {
        "model": ErrorResponse,
        "description": description,
        "content": {
            "application/json": {
                "example": {
                    "success": False,
                    "error_code": code,
                    "data": data,
                    "details": details,
                }
            }
        }
    }


DEFAULT_ERROR_RESPONSES = {
    400: make_error_response(
        code=400,
        description="Bad Request",
        details="Некорректный запрос",
        data={"errors": {}}
    ),
    401: make_error_response(
        code=401,
        description="Unauthorized",
        details="Неавторизованный доступ",
        data={"errors": {}}
    ),
    403: make_error_response(
        code=403,
        description="Forbidden",
        details="Доступ запрещён",
        data={"errors": {}}
    ),
    404: make_error_response(
        code=404,
        description="Not Found",
        details="Ресурс не найден",
        data={"errors": {}}
    ),
}

T = TypeVar("T")


def wrap_success_response() -> Callable[[Callable[..., Awaitable[T]]], Callable[..., Awaitable[SuccessResponse[T]]]]:
    def decorator(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[SuccessResponse[T]]]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> SuccessResponse[T]:
            result = await func(*args, **kwargs)
            return SuccessResponse(success=True, data=result)

        return wrapper

    return decorator


class Router:
    def __init__(
            self,
            prefix: str = "",
            tags: list[str] = None,
            dependencies: Sequence[params.Depends] | None = None,
    ):
        self.router = APIRouter(
            prefix=prefix,
            tags=tags,
            dependencies=dependencies
        )

    def get_router(self) -> APIRouter:
        return self.router

    @staticmethod
    def __api_method(
            router_method: Callable,
            path: str,
            response_model: Type[Any],
            dependencies: Sequence[params.Depends] | None = None,
            summary: str | None = None,
            **kwargs
    ):
        def decorator(func: Callable):
            route_decorator = router_method(
                path,
                response_model=BaseResponse(response_model),
                responses=DEFAULT_ERROR_RESPONSES,
                dependencies=dependencies,
                summary=summary,
                **kwargs
            )
            wrapped = wrap_success_response()(func)
            return route_decorator(wrapped)

        return decorator

    def get(self, path: str, response_model: Type[Any] = None, *, summary: str | None = None,
            dependencies: Sequence[params.Depends] | None = None, **kwargs):
        return self.__api_method(self.router.get, path, response_model, summary, dependencies, **kwargs)

    def post(self, path: str, response_model: Type[Any] = None, *, summary: str | None = None,
             dependencies: Sequence[params.Depends] | None = None, **kwargs):
        return self.__api_method(self.router.post, path, response_model, summary, dependencies, **kwargs)

    def put(self, path: str, response_model: Type[Any] = None, *, summary: str | None = None,
            dependencies: Sequence[params.Depends] | None = None, **kwargs):
        return self.__api_method(self.router.put, path, response_model, summary, dependencies, **kwargs)

    def patch(self, path: str, response_model: Type[Any] = None, *, summary: str | None = None,
              dependencies: Sequence[params.Depends] | None = None, **kwargs):
        return self.__api_method(self.router.patch, path, response_model, summary, dependencies, **kwargs)

    def delete(self, path: str, response_model: Type[Any] = None, *, summary: str | None = None,
               dependencies: Sequence[params.Depends] | None = None, **kwargs):
        return self.__api_method(self.router.delete, path, response_model, summary, dependencies, **kwargs)
