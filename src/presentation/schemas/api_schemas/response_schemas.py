from typing import Generic, Optional, Type, TypeVar, Union

from pydantic import BaseModel, Field

T = TypeVar("T")


class SuccessResponse(BaseModel, Generic[T]):
    success: bool = Field(default=True, description="Always true")
    data: Optional[T] = Field(default=None, description="Returned data")


class ErrorResponse(BaseModel):
    success: bool = Field(default=False, description="Always false")
    error_code: int = Field(..., description="Machine-readable error code")
    data: Optional[dict] = Field(default=None, description="Optional error payload")
    details: str = Field(..., description="Human-readable description")


def BaseResponse(of_type: Type) -> Type[Union[SuccessResponse, ErrorResponse]]:
    """Создает стандартную успешную оболочку ответа API."""
    return Union[SuccessResponse[of_type], ErrorResponse]
