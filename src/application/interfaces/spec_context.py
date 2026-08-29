from abc import ABC, abstractmethod
from typing import Any

from src.domain.services.openapi_index import OpenApiIndex


class ISpecContext(ABC):
    """Доступ к спецификации API на время одного запроса генерации.

    Индекс строится один раз и переиспользуется всеми агентами и всеми
    попытками перегенерации.
    """

    @abstractmethod
    async def build(self, files_raw: list[bytes | str]) -> None:
        """Строит индекс спецификации. Повторные вызовы игнорируются."""

    @property
    @abstractmethod
    def index(self) -> OpenApiIndex | None:
        """Плоский индекс операций для детерминированной валидации."""

    @property
    @abstractmethod
    def is_empty(self) -> bool:
        """Признак того, что релевантный контекст спецификации отсутствует."""

    @abstractmethod
    def search(self, query: str) -> list[Any]:
        """Возвращает релевантные операции спецификации."""

    @abstractmethod
    def context_text(self, query: str, limit: int | None = None) -> str:
        """Текстовый контекст спецификации для агентов, не обращающихся к ретриверу."""
