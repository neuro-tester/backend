import json
import logging
import re
from collections.abc import Callable
from typing import Any

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from src.config import config
from src.domain.services.openapi_index import OpenApiIndex, build_index
from src.infrastructure.neuro_clients.timeweb_factory import create_timeweb_embeddings

logger = logging.getLogger(__name__)

HTTP_OPERATION = re.compile(
    r"\b(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS|TRACE)\s+(/[^\s,;`\"'<>\)\]]*)",
    re.IGNORECASE,
)


class LocalOperationRetriever:
    """Rank OpenAPI operations in memory without calling an embedding provider."""

    def __init__(self, documents: list[Document], limit: int):
        self.limit = limit
        self.entries = []
        for document in documents:
            operation = json.loads(document.page_content)
            identity = f"{document.metadata['method']} {document.metadata['path']} {operation.get('operation_id', '')}"
            self.entries.append((document, self._words(identity), self._words(document.page_content)))

    @staticmethod
    def _words(text: str) -> set[str]:
        words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text)
        return set(re.findall(r"[^\W_]+", words.casefold()))

    def invoke(self, query: str) -> list[Document]:
        requested_operations = {
            (method.upper(), path)
            for method, path in HTTP_OPERATION.findall(query)
        }
        words = self._words(query)
        ranked = sorted(
            self.entries,
            key=lambda entry: (
                (entry[0].metadata["method"].upper(), entry[0].metadata["path"]) in requested_operations,
                len(words & entry[1]),
                len(words & entry[2]),
            ),
            reverse=True,
        )
        return [document for document, _, _ in ranked[:self.limit]]


class RetrievalModelClient:
    """Поиск релевантных операций OpenAPI.

    Фабрика эмбеддингов инжектится, чтобы индекс можно было собрать в тестах
    без обращения к сети.
    """

    def __init__(self, embeddings_factory: Callable[[], Embeddings] | None = None):
        self._retriever: Any = None
        self.index: OpenApiIndex | None = None
        self._embeddings_factory = embeddings_factory or create_timeweb_embeddings

    async def build_model(self, files: list[bytes | str]) -> None:
        """Создает retrieval-модель для поиска по документам."""
        logger.debug("retrieval_build_started files=%s", len(files))

        self.index = build_index(files)
        documents = [
            Document(
                page_content=json.dumps(operation.as_document(), ensure_ascii=False),
                metadata={"path": operation.path, "method": operation.method},
            )
            for operation in self.index.operations
        ]

        logger.debug("retrieval_documents_prepared documents=%s", len(documents))
        if not documents:
            logger.warning("retrieval_build_empty files=%s", len(files))
            self._retriever = None
            return

        if config.agent_llm_provider == "ollama":
            self._retriever = LocalOperationRetriever(documents, config.RETRIEVER_K)
            logger.debug("retrieval_build_completed documents=%s mode=local", len(documents))
            return

        vectorstore = Chroma.from_documents(documents, embedding=self._embeddings_factory())
        self._retriever = vectorstore.as_retriever(search_kwargs={"k": config.RETRIEVER_K})
        logger.debug(
            "retrieval_build_completed documents=%s model=%s",
            len(documents),
            config.TIMEWEB_EMBEDDINGS_MODEL,
        )

    async def get_model(self) -> Any:
        """Возвращает ретривер, если в спецификации найдены операции."""
        return self._retriever
