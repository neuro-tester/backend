import logging
from typing import BinaryIO

from src.application.interfaces.storage import IGigaChatFileStorage
from src.infrastructure.neuro_clients.gigachat_factory import create_gigachat

logger = logging.getLogger(__name__)


class GigaChatFileStorage(IGigaChatFileStorage):
    """Адаптер загрузки файлов в GigaChat для использования как контекста."""

    def __init__(self):
        self.model = create_gigachat(
            model="GigaChat-2-MAX",
            allow_any_tool_choice_fallback=True,
        )

    async def upload_for_context(self, filename: str, content: BinaryIO) -> str:
        """Загружает файл в LLM-хранилище и возвращает его идентификатор."""
        content.seek(0)
        logger.debug("llm_file_upload_started filename=%s", filename)
        uploaded_file = self.model.upload_file((filename, content))
        logger.debug("llm_file_upload_completed filename=%s file_id=%s", filename, uploaded_file.id_)
        return uploaded_file.id_
