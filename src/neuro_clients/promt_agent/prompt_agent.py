import pathlib

from langchain_gigachat.chat_models import GigaChat
from langchain_core.messages import HumanMessage, SystemMessage

from src.config import config


class PromptAgentClient:
    def __init__(self):
        self.model = GigaChat(
            model="GigaChat-2-MAX",
            credentials=config.EMB_TOKEN,
            temperature=0.7
        )
        self.__build_system_message()

    def __build_system_message(self):
        _path = pathlib.Path(__file__).parent.absolute()
        with open(str(_path.as_posix()) + "/system_message.txt", "r") as file:
            read_system_message = file.read()
        self.system_message = SystemMessage(read_system_message)

    async def send_prompt(self, message: HumanMessage):
        messages = [self.system_message, message]
        result = await self.model.ainvoke(messages)
        return result