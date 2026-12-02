import logging

from langchain_core.messages import HumanMessage
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.infrastructure.neuro_clients.system_messages import load_system_message
from src.application.interfaces.llm import IAgentChatModelFactory
from src.application.dto.neuro import PromptAgentFirstVar
from src.application.prompts.profiles import planning_brief
from src.domain.entities.tests import TestType
from src.infrastructure.neuro_clients.agent_chat_model_factory import create_agent_chat_model_factory
from src.infrastructure.neuro_clients.ollama_generate_chat_model import OllamaGenerateChatModel

logger = logging.getLogger(__name__)


class PromptAgentClient:
    def __init__(self, model_factory: IAgentChatModelFactory | None = None):
        self.model = (model_factory or create_agent_chat_model_factory()).create()
        self.system_message = load_system_message(__file__)
        self.parser = JsonOutputParser(pydantic_object=PromptAgentFirstVar)
        self.variations = {
            "flow_selection": "это режим работы, когда ты получаешь запрос от пользователя и придумываешь подходящие сценарии.",
            "flow_expansion": "это режим работы, когда ты получаешь запрос с одним сценарием и расширяешь его, добавляя ему полноту, подготовку данных, позитивные проверки и релевантные негативные/пограничные шаги"
        }


    async def send_prompt(self, message: HumanMessage, test_type: TestType | None = None):
        """Отправляет prompt в LLM-клиент и возвращает структурированный ответ в виде сгенерированных сценариев"""
        logger.debug(
            "prompt_agent_started prompt_length=%s test_type=%s",
            len(message.content),
            test_type,
        )
        prompt = ChatPromptTemplate.from_messages([
            self.system_message,
            (
                "human",
                "{planning_brief}\n\n"
                "Запрос пользователя:\n{question}\n\n"
                "Верни только валидный JSON без markdown-разметки и пояснений. "
                "JSON должен строго соответствовать схеме ниже.\n"
                "{format_instructions}",
            ),
        ])

        model = self.model
        if isinstance(model, OllamaGenerateChatModel):
            model = model.bind(format=PromptAgentFirstVar.model_json_schema())
        chain = prompt | model
        response = await chain.ainvoke({
            "planning_brief": planning_brief(test_type),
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
