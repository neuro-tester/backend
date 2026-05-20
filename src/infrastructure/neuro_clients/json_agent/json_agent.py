import json
import logging
import pathlib

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.application.interfaces.llm import IAgentChatModelFactory
from src.application.dto.neuro import JSONAgentStructured
from src.infrastructure.neuro_clients.agent_chat_model_factory import create_agent_chat_model_factory

logger = logging.getLogger(__name__)


class JsonAgentClient:
    def __init__(self, model_factory: IAgentChatModelFactory | None = None):
        self.model = (model_factory or create_agent_chat_model_factory()).create()
        self.__build_system_message()

        self.parser = JsonOutputParser(pydantic_object=JSONAgentStructured)

    def __build_system_message(self):
        """Формирует системное сообщение для LLM-агента."""
        _path = pathlib.Path(__file__).parent.absolute()
        with open(str(_path.as_posix()) + "/system_message.txt", "r") as file:
            read_system_message = file.read()

        self.system_message = SystemMessage(read_system_message)

    async def send_prompt(self, message: HumanMessage):
        """Отправляет промт в LLM-агента и возвращает структурированный ответ в виде JSON-тестов, соответствующий схеме JSONAgentStructured."""

        prompt = ChatPromptTemplate.from_messages([
            self.system_message,
            ("human", "{question}\n\n{format_instructions}")
        ])

        chain = prompt | self.model
        response = await chain.ainvoke(
            {
                "question": message.content,
                "format_instructions": str(self.parser.get_format_instructions())
            }
        )
        try:
            parsed = self.parser.parse(response.content)
            if isinstance(parsed, list):
                return JSONAgentStructured(scenarios=parsed)
            elif isinstance(parsed, dict):
                return JSONAgentStructured.model_validate(parsed)
            else:
                raise ValueError(f"Unexpected parsed type: {type(parsed)}")
        except Exception as e:
            logger.error(f"Failed to parse JSON or validate schema: {e}")
            try:
                data = json.loads(response.content)
                if isinstance(data, list):
                    return JSONAgentStructured(scenarios=data)
                else:
                    return JSONAgentStructured.model_validate(data)
            except:
                return JSONAgentStructured(scenarios=[])
