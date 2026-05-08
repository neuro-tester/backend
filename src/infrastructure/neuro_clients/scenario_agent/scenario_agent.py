import pathlib
import re

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from src.config import config
from src.infrastructure.neuro_clients.gigachat_factory import create_gigachat
from src.infrastructure.neuro_clients.retrieval_model import RetrievalModelClient


class ScenarioAgentClient:
    def __init__(self):
        self.model = create_gigachat(
            model="GigaChat-2-MAX",
            credentials=config.EMB_TOKEN,
            allow_any_tool_choice_fallback=True,
            timeout=120.0,
            max_retries=2
        )
        self.__build_system_message()

    def __build_system_message(self):
        """Формирует системное сообщение для LLM-агента."""
        _path = pathlib.Path(__file__).parent.absolute()
        with open(str(_path.as_posix()) + "/system_message.txt", "r") as file:
            read_system_message = file.read()
        self.system_message = SystemMessage(read_system_message)

    async def send_prompt(self, message: HumanMessage, files: list):
        """Отправляет промт в LLM-агента и возвращает структурированный ответ в виде массива 2e2 сценариев, с учетом прикрепленных файлов."""
        content = message.content
        goal_match = re.search(r'(?:###?\s*Цель|Цель:)\s*(.+?)(?:\n|$)', content, re.DOTALL)
        search_query = goal_match.group(1).strip() if goal_match else content[:300]

        retriever_client = RetrievalModelClient()
        await retriever_client.build_model(files)
        retriever_model = await retriever_client.get_model()

        docs = retriever_model.invoke(search_query)
        if not docs:
            return "Нет релевантных эндпоинтов в контексте. Пустые доксы"

        allowed_endpoints = [
            f"{doc.metadata.get('method', '')} {doc.metadata.get('path', '')}".strip()
            for doc in docs
            if doc.metadata.get("method") and doc.metadata.get("path")
        ]

        if not allowed_endpoints:
            return "Нет релевантных эндпоинтов в контексте. Пожалуйста, уточните запрос."

        context = "\n\n".join(doc.page_content for doc in docs)

        prompt = ChatPromptTemplate.from_messages([
            self.system_message,
            ("human",
             """Тебе предоставлено подробное описание сценариев тестирования (может содержать разметку и несколько разделов). 
             Твоя задача — преобразовать это описание в строгую JSON-структуру согласно примеру из системного сообщения. 
             Не добавляй новых шагов или сценариев, не придумывай цели. Используй только эндпоинты из списка разрешённых.

             Разрешённые эндпоинты:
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
        return result
