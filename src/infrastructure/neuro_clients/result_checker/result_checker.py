import pathlib
from langchain_core.messages import HumanMessage, SystemMessage

from src.application.interfaces.llm import IAgentChatModelFactory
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
        prompt_message = HumanMessage(
            content=(
                f"{message.content}\n\n"
                "Верни только валидный JSON без markdown-разметки и пояснений. "
                "JSON должен строго соответствовать схеме из системной инструкции."
            ),
            additional_kwargs=message.additional_kwargs,
        )

        response = await self.model.ainvoke([self.system_message, prompt_message])

        if hasattr(response, "content"):
            return response.content
        elif isinstance(response, str):
            return response
        else:
            return str(response)
