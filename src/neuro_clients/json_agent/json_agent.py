import pathlib

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_gigachat.chat_models import GigaChat

from src.config import config
from src.schemas.ai_schemas.json_agent_structed import TextReviewSchema


class JsonAgentClient:
    def __init__(self):
        self.model = GigaChat(
            model="GigaChat-2",
            credentials=config.GIGA_TOKEN,
            allow_any_tool_choice_fallback=True
        )
        self.agent = create_agent(
            model=self.model,
            tools=[],
            response_format=ToolStrategy(TextReviewSchema)
        )
        self.__build_system_message()

    def __build_system_message(self):
        _path = pathlib.Path(__file__).parent.absolute()
        with open(str(_path.as_posix()) + "/system_message.txt", "r") as file:
            read_system_message = file.read()
        self.system_message = SystemMessage(read_system_message) 

    async def send_prompt(self, message: HumanMessage):
        result = await self.agent.ainvoke({
            "messages": [
                {"role": "system", "content": self.system_message.content},
                {"role": "user", "content": message.content}
            ]
        })
        return result["structured_response"]