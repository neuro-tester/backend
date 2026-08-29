import logging
from typing import Any

from src.application.interfaces.spec_context import ISpecContext
from src.domain.services.openapi_index import OpenApiIndex
from src.infrastructure.neuro_clients.retrieval_model import RetrievalModelClient

logger = logging.getLogger(__name__)

# Дополнительные запросы к ретриверу поверх основного: снижают частоту типовых
# ошибок агента - выдуманные endpoint, пропущенная регистрация перед login,
# пустой body у POST с обязательными полями.
SUPPLEMENTAL_QUERY_TEMPLATES = (
    "registration register signup create user account login auth token authorization",
    "{query} negative invalid unauthorized not found required fields",
    "{query} requestBody schema required properties body payload example",
)


class SpecContextProvider(ISpecContext):
    """Единая точка доступа к спецификации на время одного запроса генерации.

    Раньше `RetrievalModelClient` создавался внутри scenario-агента, поэтому
    Chroma-индекс пересобирался на каждом вызове - трижды за генерацию с двумя
    перегенерациями. Теперь индекс строится один раз и переиспользуется всеми
    агентами и всеми попытками.
    """

    def __init__(self, retriever_client: RetrievalModelClient | None = None):
        self._client = retriever_client or RetrievalModelClient()
        self._retriever: Any = None
        self._built = False

    async def build(self, files_raw: list[bytes | str]) -> None:
        """Строит индекс спецификации. Повторные вызовы игнорируются."""
        if self._built:
            logger.debug("spec_context_build_skipped reason=already_built")
            return

        await self._client.build_model(files_raw)
        self._built = True
        if self._client.vectorstore is None:
            logger.warning("spec_context_build_empty files=%s", len(files_raw))
            return

        self._retriever = await self._client.get_model()
        logger.info("spec_context_built operations=%s", len(self.index or []))

    @property
    def index(self) -> OpenApiIndex | None:
        """Плоский индекс операций для детерминированной валидации."""
        return self._client.index

    @property
    def is_empty(self) -> bool:
        return self._retriever is None

    def search(self, query: str) -> list[Any]:
        """Ищет релевантные операции, расширяя запрос вспомогательными темами."""
        if self._retriever is None:
            return []

        documents = list(self._retriever.invoke(query))
        for template in SUPPLEMENTAL_QUERY_TEMPLATES:
            documents.extend(self._retriever.invoke(template.format(query=query)))

        unique_documents = []
        seen: set[tuple[Any, Any, str]] = set()
        for document in documents:
            key = (document.metadata.get("method"), document.metadata.get("path"), document.page_content)
            if key in seen:
                continue
            seen.add(key)
            unique_documents.append(document)

        logger.debug("spec_context_search query_length=%s documents=%s", len(query), len(unique_documents))
        return unique_documents

    def context_text(self, query: str, limit: int | None = None) -> str:
        """Текстовый контекст спецификации для агентов, которые не ходят в ретривер сами."""
        documents = self.search(query)
        if limit is not None:
            documents = documents[:limit]
        return "\n\n".join(document.page_content for document in documents)


__all__ = ["SUPPLEMENTAL_QUERY_TEMPLATES", "SpecContextProvider"]
