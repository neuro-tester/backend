import json
import logging
from collections.abc import Callable
from typing import Any

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from src.config import config
from src.domain.services.openapi_index import OpenApiIndex, build_index
from src.infrastructure.neuro_clients.timeweb_factory import create_timeweb_embeddings

logger = logging.getLogger(__name__)


class RetrievalModelClient:
    """Векторный индекс по операциям OpenAPI для поиска релевантных эндпоинтов.

    Фабрика эмбеддингов инжектится, чтобы индекс можно было собрать в тестах
    без обращения к сети.
    """

    def __init__(self, embeddings_factory: Callable[[], Embeddings] | None = None):
        self.vectorstore: Chroma | None = None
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
            self.vectorstore = None
            return

        self.vectorstore = Chroma.from_documents(documents, embedding=self._embeddings_factory())
        logger.debug(
            "retrieval_build_completed documents=%s model=%s",
            len(documents),
            config.TIMEWEB_EMBEDDINGS_MODEL,
        )

    async def get_model(self) -> Any:
        """Возвращает инициализированную retrieval-модель."""
        if not self.vectorstore:
            logger.debug("retrieval_get_model_failed reason=not_built")
            raise NotImplementedError("Не вызван build_model()")
        logger.debug("retrieval_get_model_completed k=%s", config.RETRIEVER_K)
        return self.vectorstore.as_retriever(search_kwargs={"k": config.RETRIEVER_K})
