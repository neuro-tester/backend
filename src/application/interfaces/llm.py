from abc import ABC, abstractmethod

from langchain_core.language_models.chat_models import BaseChatModel


class IAgentChatModelFactory(ABC):
    @abstractmethod
    def create(self) -> BaseChatModel:
        """Создает чат-модель для LLM-агентов."""
