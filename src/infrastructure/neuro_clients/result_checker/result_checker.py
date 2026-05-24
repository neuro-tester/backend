import pathlib
import logging

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.application.interfaces.llm import IAgentChatModelFactory
from src.application.dto.neuro import PromptAgentFirstVar
from src.infrastructure.neuro_clients.agent_chat_model_factory import create_agent_chat_model_factory


class ResultCheckerAgentClient:
    def __init__(self, model_factory: IAgentChatModelFactory | None = None):
        self.model = (model_factory or create_agent_chat_model_factory()).create()
        self.__build_system_message()
        
    def __build_system_message(self):
        _path = pathlib.Path(__file__).parent.absolute()
        with open(str(_path.as_posix()) + "/system_message.txt", "r") as file:
            read_system_message = file.read()
        self.system_message = SystemMessage(read_system_message)

    async def send_prompt(self, message: HumanMessage):
        """Асинхронная отправка промпта"""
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
            "format_instructions": "",
        })

        if hasattr(response, "content"):
            return response.content
        elif isinstance(response, str):
            return response
        else:
            return str(response)