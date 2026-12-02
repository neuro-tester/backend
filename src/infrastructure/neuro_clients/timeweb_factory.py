import logging
from typing import Any

from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from src.application.common.exceptions import ModelProviderUnavailable
from src.config import config

logger = logging.getLogger(__name__)


def _timeweb_api_key(kwargs: dict[str, Any]) -> None:
    kwargs.setdefault("api_key", config.TIMEWEB_API_KEY)
    api_key = kwargs["api_key"]
    if api_key is None or (isinstance(api_key, str) and api_key.strip().lower() in {"", "unset"}):
        raise ModelProviderUnavailable("Для генерации через Timeweb AI Gateway требуется ключ API")


def create_timeweb_chat(**kwargs: Any) -> ChatOpenAI:
    """Создает чат-клиент Timeweb AI Gateway через OpenAI-совместимый интерфейс.

    Намеренно используется ChatOpenAI, а не клиент конкретного вендора: шлюз
    отдает все модели по одному протоколу, поэтому смена модели - это правка
    TIMEWEB_AGENT_MODEL, а переезд на другой OpenAI-совместимый шлюз -
    правка TIMEWEB_BASE_URL.
    """
    _timeweb_api_key(kwargs)
    kwargs.setdefault("base_url", config.TIMEWEB_BASE_URL)
    kwargs.setdefault("model", config.TIMEWEB_AGENT_MODEL)

    # Reasoning-модели (в том числе deepseek-v4-flash) отвечают 400 на temperature.
    # Флаг позволяет отключить параметр, не выкатывая код.
    if not config.TIMEWEB_SEND_TEMPERATURE:
        kwargs.pop("temperature", None)

    logger.debug(
        "timeweb_chat_create model=%s base_url=%s temperature=%s timeout=%s max_tokens=%s",
        kwargs.get("model"),
        kwargs.get("base_url"),
        kwargs.get("temperature"),
        kwargs.get("timeout"),
        kwargs.get("max_tokens"),
    )
    return ChatOpenAI(**kwargs)


def create_timeweb_embeddings(**kwargs: Any) -> OpenAIEmbeddings:
    """Создает клиент эмбеддингов Timeweb AI Gateway.

    check_embedding_ctx_length=False обязателен: по умолчанию OpenAIEmbeddings
    сам токенизирует вход и отправляет массивы токенов вместо строк, а шлюз
    принимает только строки.
    """
    _timeweb_api_key(kwargs)
    kwargs.setdefault("base_url", config.TIMEWEB_BASE_URL)
    kwargs.setdefault("model", config.TIMEWEB_EMBEDDINGS_MODEL)
    kwargs.setdefault("check_embedding_ctx_length", False)
    kwargs.setdefault("chunk_size", config.TIMEWEB_EMBEDDINGS_CHUNK_SIZE)
    logger.debug(
        "timeweb_embeddings_create model=%s base_url=%s chunk_size=%s",
        kwargs.get("model"),
        kwargs.get("base_url"),
        kwargs.get("chunk_size"),
    )
    return OpenAIEmbeddings(**kwargs)


__all__ = ["create_timeweb_chat", "create_timeweb_embeddings"]
