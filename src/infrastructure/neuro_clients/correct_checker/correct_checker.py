from langchain_core.prompts import ChatPromptTemplate

from src.infrastructure.neuro_clients.system_messages import load_system_message
from src.application.interfaces.llm import IAgentChatModelFactory
from src.application.prompts.profiles import checker_brief
from src.domain.entities.tests import TestType
from src.infrastructure.neuro_clients.agent_chat_model_factory import create_agent_chat_model_factory


class CorrectCheckerAgent:
    def __init__(self, model_factory: IAgentChatModelFactory | None = None):
        self.model = (model_factory or create_agent_chat_model_factory()).create()
        self.system_message = load_system_message(__file__)


    async def send_prompt(
        self,
        planned_message: str,
        generated_message: str,
        test_type: TestType | None = None,
    ):
        """Отправляет промт в LLM-агента и возвращает структурированный ответ в
        виде оценки соответствия между запланированными сценариями и сгенерированными тестами."""
        prompt = ChatPromptTemplate.from_messages(
            [
                self.system_message,
                ("human",
                 """
                 Проверь запланированные сценарии и сгенерированные тесты.

                 {type_brief}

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
            "type_brief": checker_brief(test_type),
            "planned_message": planned_message,
            "generated_message": generated_message
        })

        return response
