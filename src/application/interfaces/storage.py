from abc import ABC, abstractmethod
from typing import BinaryIO


class IS3Repository(ABC):
    @abstractmethod
    async def upload(
            self,
            filename: str,
            content: BinaryIO,
            content_type: str | None = None,
            size: int | None = None,
    ) -> str:
        """Сохраняет файл и возвращает внутренний URI объекта."""

    @abstractmethod
    async def download(self, file_key: str) -> bytes:
        """Возвращает содержимое файла по ключу."""

    @abstractmethod
    async def delete(self, file_key: str) -> None:
        """Удаляет файл из хранилища."""
