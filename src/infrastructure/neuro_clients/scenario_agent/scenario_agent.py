import logging
import pathlib
import re

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from src.application.interfaces.llm import IAgentChatModelFactory
from src.infrastructure.neuro_clients.agent_chat_model_factory import create_agent_chat_model_factory
from src.infrastructure.neuro_clients.retrieval_model import RetrievalModelClient

logger = logging.getLogger(__name__)


class ScenarioAgentClient:
    def __init__(self, model_factory: IAgentChatModelFactory | None = None):
        self.model = (model_factory or create_agent_chat_model_factory()).create()
        self.__build_system_message()

    def __build_system_message(self):
        """Формирует системное сообщение для LLM-агента."""
        _path = pathlib.Path(__file__).parent.absolute()
        with open(str(_path.as_posix()) + "/system_message.txt", "r", encoding="utf-8") as file:
            read_system_message = file.read()
        self.system_message = SystemMessage(read_system_message)

    async def send_prompt(self, message: HumanMessage, files: list):
        """Отправляет промт в LLM-агента и возвращает структурированный ответ в виде массива 2e2 сценариев, с учетом прикрепленных файлов."""
        content = message.content
        goal_match = re.search(r'(?:###?\s*Цель|Цель:)\s*(.+?)(?:\n|$)', content, re.DOTALL)
        search_query = goal_match.group(1).strip() if goal_match else content[:300]
        logger.debug("scenario_agent_started prompt_length=%s files=%s search_query_length=%s", len(content), len(files), len(search_query))

        retriever_client = RetrievalModelClient()
        await retriever_client.build_model(files)
        retriever_model = await retriever_client.get_model()

        docs = retriever_model.invoke(search_query)
        supplemental_queries = [
            "registration register signup create user account login auth token authorization",
            f"{search_query} negative invalid unauthorized not found required fields",
            f"{search_query} requestBody schema required properties body payload example",
        ]
        for supplemental_query in supplemental_queries:
            docs.extend(retriever_model.invoke(supplemental_query))

        unique_docs = []
        seen_docs = set()
        for doc in docs:
            doc_key = (
                doc.metadata.get("method"),
                doc.metadata.get("path"),
                doc.page_content,
            )
            if doc_key in seen_docs:
                continue
            seen_docs.add(doc_key)
            unique_docs.append(doc)
        docs = unique_docs
        logger.debug("scenario_agent_retrieved_docs count=%s", len(docs))

        if not docs:
            logger.debug("scenario_agent_no_docs")
            return "Нет релевантных эндпоинтов в контексте. Пустые доксы"

        allowed_endpoints = [
            f"{doc.metadata.get('method', '')} {doc.metadata.get('path', '')}".strip()
            for doc in docs
            if doc.metadata.get("method") and doc.metadata.get("path")
        ]

        if not allowed_endpoints:
            logger.debug("scenario_agent_no_allowed_endpoints")
            return "Нет релевантных эндпоинтов в контексте. Пожалуйста, уточните запрос."

        context = "\n\n".join(doc.page_content for doc in docs)

        prompt = ChatPromptTemplate.from_messages([
            self.system_message,
            ("human",
             """Тебе предоставлено подробное описание сценариев тестирования (может содержать разметку и несколько разделов). 
             Твоя задача — преобразовать это описание в строгую JSON-структуру согласно примеру из системного сообщения. 
             Не придумывай цели. Можно добавлять подготовительные шаги, если они нужны для основного сценария: регистрация, вход, создание зависимых сущностей.
             Используй предоставленные эндпоинты как релевантный контекст спецификации. Не придумывай method/path/body-поля вне этого контекста.
             Для POST/PUT/PATCH обязательно смотри requestBody в контексте спецификации. Если requestBody содержит required/properties, перечисли в request.body все обязательные поля с конкретными тестовыми значениями или корректными {{placeholder}} из предыдущих шагов.
             Пустой request.body для POST/PUT/PATCH допустим только если в спецификации у endpoint нет requestBody или requestBody явно пустой.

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
            "allowed_endpoints": "\n".join(allowed_endpoints),
            "context": context,
            "question": message.content
        })
        result_length = len(result.content) if hasattr(result, "content") else len(str(result))
        logger.debug("scenario_agent_completed endpoints=%s response_length=%s", len(allowed_endpoints), result_length)
        return result
