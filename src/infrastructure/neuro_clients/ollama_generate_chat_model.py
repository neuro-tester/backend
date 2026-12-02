import asyncio
import logging
import time
from typing import Any

from langchain_core.callbacks.manager import AsyncCallbackManagerForLLMRun, CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from ollama import AsyncClient, Client

logger = logging.getLogger(__name__)


class OllamaGenerateChatModel(BaseChatModel):
    """ChatModel adapter over Ollama /api/generate.

    Some Ollama models have broken or missing chat templates and fail on
    /api/chat before producing a response. This adapter keeps LangChain chat
    semantics for the app while sending a plain prompt to /api/generate.
    """

    model: str
    base_url: str
    temperature: float = 0.7
    timeout: float = 300.0
    max_tokens: int | None = None
    context_window: int = 16384
    # Транспортные повторы. У Timeweb их делает клиент OpenAI, здесь их не было
    # вовсе - один сетевой сбой ронял всю генерацию.
    max_retries: int = 0
    retry_backoff_seconds: float = 1.0

    @property
    def _llm_type(self) -> str:
        return "ollama-generate-chat"

    @property
    def _identifying_params(self) -> dict[str, Any]:
        return {
            "model": self.model,
            "base_url": self.base_url,
            "temperature": self.temperature,
            "timeout": self.timeout,
            "max_tokens": self.max_tokens,
            "context_window": self.context_window,
            "max_retries": self.max_retries,
        }

    @staticmethod
    def _message_role(message: BaseMessage) -> str:
        role = getattr(message, "type", "message")
        if role == "human":
            return "user"
        if role == "ai":
            return "assistant"
        return role

    @classmethod
    def _build_prompt(cls, messages: list[BaseMessage]) -> str:
        parts = []
        for message in messages:
            content = message.content
            if isinstance(content, list):
                content = "\n".join(str(item) for item in content)
            parts.append(f"{cls._message_role(message).upper()}:\n{content}")
        parts.append("ASSISTANT:")
        return "\n\n".join(parts)

    def _build_options(self, stop: list[str] | None) -> dict[str, Any]:
        options: dict[str, Any] = {"temperature": self.temperature, "num_ctx": self.context_window}
        if self.max_tokens:
            options["num_predict"] = self.max_tokens
        if stop:
            options["stop"] = stop
        return options

    @staticmethod
    def _response_text(response: Any) -> str:
        if hasattr(response, "response"):
            return response.response or ""
        if isinstance(response, dict):
            return response.get("response") or ""
        return str(response)

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = Client(host=self.base_url, timeout=self.timeout).generate(
                    model=self.model,
                    prompt=self._build_prompt(messages),
                    stream=False,
                    options=self._build_options(stop),
                    format=kwargs.get("format"),
                )
                return ChatResult(
                    generations=[ChatGeneration(message=AIMessage(content=self._response_text(response)))]
                )
            except Exception as error:
                last_error = error
                if attempt >= self.max_retries:
                    break
                logger.warning(
                    "ollama_generate_retry attempt=%s of=%s error=%s",
                    attempt + 1,
                    self.max_retries,
                    error.__class__.__name__,
                )
                time.sleep(self.retry_backoff_seconds * (attempt + 1))

        raise last_error

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: AsyncCallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = await AsyncClient(host=self.base_url, timeout=self.timeout).generate(
                    model=self.model,
                    prompt=self._build_prompt(messages),
                    stream=False,
                    options=self._build_options(stop),
                    format=kwargs.get("format"),
                )
                return ChatResult(
                    generations=[ChatGeneration(message=AIMessage(content=self._response_text(response)))]
                )
            except Exception as error:
                last_error = error
                if attempt >= self.max_retries:
                    break
                logger.warning(
                    "ollama_agenerate_retry attempt=%s of=%s error=%s",
                    attempt + 1,
                    self.max_retries,
                    error.__class__.__name__,
                )
                await asyncio.sleep(self.retry_backoff_seconds * (attempt + 1))

        raise last_error
