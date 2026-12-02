import logging
import re

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from src.infrastructure.neuro_clients.system_messages import load_system_message
from src.application.interfaces.llm import IAgentChatModelFactory
from src.application.interfaces.spec_context import ISpecContext
from src.infrastructure.neuro_clients.agent_chat_model_factory import create_agent_chat_model_factory
from src.infrastructure.neuro_clients.ollama_generate_chat_model import OllamaGenerateChatModel

logger = logging.getLogger(__name__)

GOAL_PATTERN = re.compile(r'(?:###?\s*Цель|Цель:)\s*(.+?)(?:\n|$)', re.DOTALL)
NO_ENDPOINTS_MESSAGE = "Нет релевантных эндпоинтов в контексте. Пожалуйста, уточните запрос."


class ScenarioAgentClient:
    def __init__(self, model_factory: IAgentChatModelFactory | None = None):
        self.model = (model_factory or create_agent_chat_model_factory()).create()
        if isinstance(self.model, OllamaGenerateChatModel):
            self.system_message = SystemMessage(
                "Составь краткий план API-теста по исходному заданию и OpenAPI. "
                "Указанные пользователем method, path, статусы, порядок и количество шагов сохраняй дословно. "
                "Путь / обозначает корень и не заменяется другим путём. "
                "Если задание перечисляет точные шаги, используй только их. "
                "Для каждого шага укажи method, path, входные данные, ожидаемый статус и зависимости. "
                "При наличии шаблона пути подставляй только доступные параметры или ссылки на предыдущие шаги. "
                "Используй только операции из контекста спецификации."
            )
        else:
            self.system_message = load_system_message(__file__)


    @staticmethod
    def _search_query(content: str) -> str:
        goal_match = GOAL_PATTERN.search(content)
        request = content[:500]
        return f"{request}\n{goal_match.group(1).strip()}" if goal_match else request

    async def send_prompt(
            self,
            message: HumanMessage,
            spec_context: ISpecContext,
            type_instructions: str = "",
    ):
        """Строит подробные сценарии по расширенным потокам и контексту спецификации.

        Контекст спецификации приходит снаружи: индекс собирается один раз на
        запрос генерации и переиспользуется всеми попытками.
        """
        content = message.content
        search_query = self._search_query(content)
        logger.debug(
            "scenario_agent_started prompt_length=%s search_query_length=%s",
            len(content),
            len(search_query),
        )

        docs = spec_context.search(search_query)
        logger.debug("scenario_agent_retrieved_docs count=%s", len(docs))

        allowed_endpoints = [
            f"{doc.metadata.get('method', '')} {doc.metadata.get('path', '')}".strip()
            for doc in docs
            if doc.metadata.get("method") and doc.metadata.get("path")
        ]

        if not allowed_endpoints:
            logger.debug("scenario_agent_no_allowed_endpoints")
            return NO_ENDPOINTS_MESSAGE

        context = "\n\n".join(doc.page_content for doc in docs)

        prompt = ChatPromptTemplate.from_messages([
            self.system_message,
            ("human",
             """Тебе предоставлено подробное описание сценариев тестирования (может содержать разметку и несколько разделов).
             Твоя задача — преобразовать это описание в строгую JSON-структуру согласно примеру из системного сообщения.
             Не придумывай цели. Добавляй подготовительные шаги только когда они нужны и совместимы с явными ограничениями исходного задания.
             Используй предоставленные эндпоинты как релевантный контекст спецификации. Не придумывай method/path/body-поля вне этого контекста.
             Для POST/PUT/PATCH обязательно смотри requestBody в контексте спецификации. Если requestBody содержит required/properties, перечисли в request.body все обязательные поля с конкретными тестовыми значениями или корректными {{placeholder}} из предыдущих шагов.
             Пустой request.body для POST/PUT/PATCH допустим только если в спецификации у endpoint нет requestBody или requestBody явно пустой.

             {type_instructions}

             Релевантные эндпоинты:
             {allowed_endpoints}

             Контекст спецификации (JSON-описания эндпоинтов):
             {context}

             Входное описание сценариев:
             {question}

             Если какие-то шаги не могут быть выполнены из-за отсутствия нужного эндпоинта, пропусти их, но не прерывай весь процесс ошибкой.
         """)
        ])

        rag_chain = prompt | self.model
        result = await rag_chain.ainvoke({
            "type_instructions": type_instructions,
            "allowed_endpoints": "\n".join(allowed_endpoints),
            "context": context,
            "question": content,
        })
        result_length = len(result.content) if hasattr(result, "content") else len(str(result))
        logger.debug("scenario_agent_completed endpoints=%s response_length=%s", len(allowed_endpoints), result_length)
        return result
