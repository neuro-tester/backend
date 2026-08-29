import logging
from typing import TYPE_CHECKING, Any

from src.config import config

if TYPE_CHECKING:
    from langchain_openai import ChatOpenAI

logger = logging.getLogger(__name__)


def create_deepseek(**kwargs: Any) -> "ChatOpenAI":
    """Создает клиент DeepSeek через OpenAI-совместимый интерфейс.

    Намеренно используется ChatOpenAI, а не langchain-deepseek: тот же
    протокол поддерживают российские агрегаторы (BotHub, provod.ai,
    RouterAI), поэтому переезд с прямого DeepSeek на агрегатор — это
    смена DEEPSEEK_BASE_URL, без правки кода.

    Импорт ленивый: langchain-openai нужен только тем, кто реально
    выбрал провайдера deepseek. Остальные провайдеры работают без него.
    """
    try:
        from langchain_openai import ChatOpenAI
    except ImportError as exc:
        raise ImportError(
            "Для AGENT_LLM_PROVIDER=deepseek нужен пакет langchain-openai. "
            "Установите его: pip install langchain-openai"
        ) from exc

    kwargs.setdefault("api_key", config.DEEPSEEK_API_KEY)
    kwargs.setdefault("base_url", config.DEEPSEEK_BASE_URL)
    logger.debug(
        "deepseek_client_create model=%s base_url=%s timeout=%s max_tokens=%s",
        kwargs.get("model"),
        kwargs.get("base_url"),
        kwargs.get("timeout"),
        kwargs.get("max_tokens"),
    )
    return ChatOpenAI(**kwargs)


__all__ = ["create_deepseek"]
