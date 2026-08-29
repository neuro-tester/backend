import pathlib
import logging

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.application.interfaces.llm import IAgentChatModelFactory
from src.application.dto.neuro import PromptAgentFirstVar
from src.infrastructure.neuro_clients.agent_chat_model_factory import create_agent_chat_model_factory

logger = logging.getLogger(__name__)


class PromptAgentClient:
    def __init__(self, model_factory: IAgentChatModelFactory | None = None):
        self.model = (model_factory or create_agent_chat_model_factory()).create()
        self.__build_system_message()
        self.parser = JsonOutputParser(pydantic_object=PromptAgentFirstVar)
        self.variations = {
            "flow_selection": "это режим работы, когда ты получаешь запрос от пользователя и придумываешь подходящие сценарии.",
            "flow_expansion": "это режим работы, когда ты получаешь запрос с одним сценарием и расширяешь его, добавляя ему полноту, подготовку данных, позитивные проверки и релевантные негативные/пограничные шаги"
        }

    def __build_system_message(self):
        """Формирует системное сообщение для LLM-агента."""
        _path = pathlib.Path(__file__).parent.absolute()
        with open(str(_path.as_posix()) + "/system_message.txt", "r", encoding="utf-8") as file:
            read_system_message = file.read()
        self.system_message = SystemMessage(read_system_message)

    async def send_prompt(self, message: HumanMessage):
        """Отправляет prompt в LLM-клиент и возвращает структурированный ответ в виде сгенерированных сценариев"""
        logger.debug("prompt_agent_started prompt_length=%s", len(message.content))
        prompt = ChatPromptTemplate.from_messages([
            self.system_message,
            (
                "human",
                "{question}\n\n"
                "Верни только валидный JSON без markdown-разметки и пояснений. "
                "JSON должен строго соответствовать схеме ниже.\n"
                "{format_instructions}",
            ),
        ])

        chain = prompt | self.model
        response = await chain.ainvoke({
            "question": message.content,
            "format_instructions": self.parser.get_format_instructions(),
        })
        logger.debug("prompt_agent_raw_response_received length=%s", len(response.content))

        try:
            parsed = self.parser.parse(response.content)
            result = PromptAgentFirstVar.model_validate(parsed)
            logger.debug("prompt_agent_completed scenarios=%s", len(result.scenarios))
            return result
        except Exception as e:
            logger.error("Failed to parse prompt agent response: %s", e)
            return PromptAgentFirstVar(
                goal=message.content,
                scenarios=[],
                context="Не удалось разобрать ответ LLM в ожидаемую структуру.",
                data="",
            )
