from abc import ABC, abstractmethod
from typing import Any


class IAuthRepository(ABC):
    @abstractmethod
    async def hash(self, password: str) -> str:
        """Хеширует пароль."""

    @abstractmethod
    async def verify(self, password: str, hashed_password: str) -> bool:
        """Проверяет пароль по его хешу."""

    @abstractmethod
    async def create_access_token(self, data: dict, *args, **kwargs) -> str:
        """Создает access-токен."""

    @abstractmethod
    async def create_refresh_token(self, data: dict, *args, **kwargs) -> str:
        """Создает refresh-токен."""

    @abstractmethod
    async def decode_token(self, token: str) -> dict[str, Any]:
        """Декодирует токен."""
