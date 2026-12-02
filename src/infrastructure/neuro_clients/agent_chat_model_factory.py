import logging

from langchain_core.language_models.chat_models import BaseChatModel

from src.application.interfaces.llm import IAgentChatModelFactory
from src.config import config
from src.infrastructure.neuro_clients.ollama_generate_chat_model import OllamaGenerateChatModel
from src.infrastructure.neuro_clients.timeweb_factory import create_timeweb_chat

logger = logging.getLogger(__name__)


def llm_max_retries() -> int:
    """Число транспортных повторов вызова модели.

    Отдельная функция, а не константа: флаг и счетчик читаются на каждом
    создании клиента, поэтому меняются переменной окружения без выката.
    """
    return config.LLM_MAX_RETRIES if config.LLM_RETRY_ENABLED else 0


class TimewebAgentModelFactory(IAgentChatModelFactory):
    def create(self) -> BaseChatModel:
        max_retries = llm_max_retries()
        logger.debug(
            "llm_model_create provider=timeweb model=%s base_url=%s temperature=%s timeout=%s max_tokens=%s max_retries=%s",
            config.TIMEWEB_AGENT_MODEL,
            config.TIMEWEB_BASE_URL,
            config.AGENT_LLM_TEMPERATURE,
            config.AGENT_LLM_TIMEOUT_SECONDS,
            config.AGENT_LLM_MAX_TOKENS,
            max_retries,
        )
        return create_timeweb_chat(
            model=config.TIMEWEB_AGENT_MODEL,
            temperature=config.AGENT_LLM_TEMPERATURE,
            timeout=config.AGENT_LLM_TIMEOUT_SECONDS,
            max_tokens=config.AGENT_LLM_MAX_TOKENS,
            max_retries=max_retries,
        )


class OllamaAgentModelFactory(IAgentChatModelFactory):
    def create(self) -> BaseChatModel:
        max_retries = llm_max_retries()
        logger.debug(
            "llm_model_create provider=ollama model=%s base_url=%s temperature=%s timeout=%s max_tokens=%s max_retries=%s",
            config.OLLAMA_AGENT_MODEL,
            config.OLLAMA_BASE_URL,
            config.AGENT_LLM_TEMPERATURE,
            config.AGENT_LLM_TIMEOUT_SECONDS,
            config.AGENT_LLM_MAX_TOKENS,
            max_retries,
        )
        return OllamaGenerateChatModel(
            model=config.OLLAMA_AGENT_MODEL,
            base_url=config.OLLAMA_BASE_URL,
            temperature=config.AGENT_LLM_TEMPERATURE,
            timeout=config.AGENT_LLM_TIMEOUT_SECONDS,
            max_tokens=config.AGENT_LLM_MAX_TOKENS,
            context_window=config.OLLAMA_NUM_CTX,
            max_retries=max_retries,
        )


def create_agent_chat_model_factory() -> IAgentChatModelFactory:
    provider = config.agent_llm_provider
    logger.debug("llm_model_factory_select provider=%s", provider)
    if provider == "timeweb":
        return TimewebAgentModelFactory()
    if provider == "ollama":
        return OllamaAgentModelFactory()
    raise ValueError(f"Unsupported agent LLM provider: {config.AGENT_LLM_PROVIDER}")


def create_agent_chat_model() -> BaseChatModel:
    return create_agent_chat_model_factory().create()


__all__ = [
    "OllamaAgentModelFactory",
    "TimewebAgentModelFactory",
    "create_agent_chat_model",
    "create_agent_chat_model_factory",
    "llm_max_retries",
]
