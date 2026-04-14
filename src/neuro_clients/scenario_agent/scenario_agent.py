import pathlib

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_gigachat.chat_models import GigaChat

from src.neuro_clients.retrieval_model import RetrievalModelClient
from src.config import config


class ScenarioAgentClient:
    def __init__(self):
        self.model = GigaChat(
            model="GigaChat-2-MAX",
            credentials=config.EMB_TOKEN,
            allow_any_tool_choice_fallback=True
        )
        self.__build_system_message()

    def __build_system_message(self):
        _path = pathlib.Path(__file__).parent.absolute()
        with open(str(_path.as_posix()) + "/system_message.txt", "r") as file:
            read_system_message = file.read()
        self.system_message = SystemMessage(read_system_message)

    async def send_prompt(self, message: HumanMessage, files: list):
        retriever_client = RetrievalModelClient()
        await retriever_client.build_model(files)
        retriever_model = await retriever_client.get_model()

        docs = retriever_model.invoke(message.content)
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
            ("human", """Разрешенные эндпоинты: {allowed_endpoints}
             Контекст: {context}
             ТЗ: {question}
             Используй только эндпоинты из контекста. Если релевантных эндпоинтов нет — верни ошибку.
            """)      
        ])
        
        rag_chain = prompt | self.model
        result = await rag_chain.ainvoke({
            "allowed_endpoints": "\n".join(allowed_endpoints),
            "context": context,
            "question": message.content
        })
        return result
