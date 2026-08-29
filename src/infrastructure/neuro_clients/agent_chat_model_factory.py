import logging

from langchain_core.language_models.chat_models import BaseChatModel

from src.application.interfaces.llm import IAgentChatModelFactory
from src.config import config
from src.infrastructure.neuro_clients.deepseek_factory import create_deepseek
from src.infrastructure.neuro_clients.gigachat_factory import create_gigachat
from src.infrastructure.neuro_clients.ollama_generate_chat_model import OllamaGenerateChatModel

logger = logging.getLogger(__name__)


class GigaChatAgentModelFactory(IAgentChatModelFactory):
    def create(self) -> BaseChatModel:
        logger.debug(
            "llm_model_create provider=gigachat model=%s temperature=%s timeout=%s max_tokens=%s",
            "GigaChat-2-MAX",
            config.AGENT_LLM_TEMPERATURE,
            config.AGENT_LLM_TIMEOUT_SECONDS,
            config.AGENT_LLM_MAX_TOKENS,
        )
        return create_gigachat(
            model="GigaChat-2-MAX",
            temperature=config.AGENT_LLM_TEMPERATURE,
            timeout=config.AGENT_LLM_TIMEOUT_SECONDS,
            max_tokens=config.AGENT_LLM_MAX_TOKENS,
            max_retries=2,
        )


class DeepSeekAgentModelFactory(IAgentChatModelFactory):
    def create(self) -> BaseChatModel:
        logger.debug(
            "llm_model_create provider=deepseek model=%s base_url=%s temperature=%s timeout=%s max_tokens=%s",
            config.DEEPSEEK_MODEL,
            config.DEEPSEEK_BASE_URL,
            config.AGENT_LLM_TEMPERATURE,
            config.AGENT_LLM_TIMEOUT_SECONDS,
            config.AGENT_LLM_MAX_TOKENS,
        )
        return create_deepseek(
            model=config.DEEPSEEK_MODEL,
            temperature=config.AGENT_LLM_TEMPERATURE,
            timeout=config.AGENT_LLM_TIMEOUT_SECONDS,
            max_tokens=config.AGENT_LLM_MAX_TOKENS,
            max_retries=2,
        )


class OllamaAgentModelFactory(IAgentChatModelFactory):
    def create(self) -> BaseChatModel:
        logger.debug(
            "llm_model_create provider=ollama model=%s base_url=%s temperature=%s timeout=%s max_tokens=%s",
            config.OLLAMA_AGENT_MODEL,
            config.OLLAMA_BASE_URL,
            config.AGENT_LLM_TEMPERATURE,
            config.AGENT_LLM_TIMEOUT_SECONDS,
            config.AGENT_LLM_MAX_TOKENS,
        )
        return OllamaGenerateChatModel(
            model=config.OLLAMA_AGENT_MODEL,
            base_url=config.OLLAMA_BASE_URL,
            temperature=config.AGENT_LLM_TEMPERATURE,
            timeout=config.AGENT_LLM_TIMEOUT_SECONDS,
            max_tokens=config.AGENT_LLM_MAX_TOKENS,
        )


def create_agent_chat_model_factory() -> IAgentChatModelFactory:
    provider = config.AGENT_LLM_PROVIDER.strip().lower()
    logger.debug("llm_model_factory_select provider=%s", provider)
    if provider == "ollama":
        return OllamaAgentModelFactory()
    if provider == "gigachat":
        return GigaChatAgentModelFactory()
    if provider == "deepseek":
        return DeepSeekAgentModelFactory()
    raise ValueError(f"Unsupported agent LLM provider: {config.AGENT_LLM_PROVIDER}")


def create_agent_chat_model() -> BaseChatModel:
    return create_agent_chat_model_factory().create()


__all__ = [
    "DeepSeekAgentModelFactory",
    "GigaChatAgentModelFactory",
    "OllamaAgentModelFactory",
    "create_agent_chat_model",
    "create_agent_chat_model_factory",
]
