import pathlib

from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from src.application.interfaces.llm import IAgentChatModelFactory
from src.infrastructure.neuro_clients.agent_chat_model_factory import create_agent_chat_model_factory


class CorrectCheckerAgent:
    def __init__(self, model_factory: IAgentChatModelFactory | None = None):
        self.model = (model_factory or create_agent_chat_model_factory()).create()
        self.__build_system_message()

    def __build_system_message(self):
        """Формирует системное сообщение для LLM-агента."""
        _path = pathlib.Path(__file__).parent.absolute()
        with open(str(_path.as_posix()) + "/system_message.txt", "r", encoding="utf-8") as file:
            read_system_message = file.read()

        self.system_message = SystemMessage(read_system_message)

    async def send_prompt(self, planned_message: str, generated_message: str):
        """Отправляет промт в LLM-агента и возвращает структурированный ответ в
        виде оценки соответствия между запланированными сценариями и сгенерированными тестами."""
        prompt = ChatPromptTemplate.from_messages(
            [
                self.system_message,
                ("human",
                 """
                 Проверь запланированные сценарии и сгенерированные тесты.

                 Запланированные сценарии:
                 {planned_message}

                 Сгенерированные тесты:
                 {generated_message}

                 Найди расхождения, пропущенные шаги, ошибки.
                 """
                 )
            ]
        )

        chain = prompt | self.model

        response = await chain.ainvoke({
            "planned_message": planned_message,
            "generated_message": generated_message
        })

        return response
