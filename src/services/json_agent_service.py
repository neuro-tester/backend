from langchain_core.messages import HumanMessage
from src.neuro_clients.json_agent.json_agent import JsonAgentClient


class JsonAgentService:
    def __init__(self, agent_client: JsonAgentClient):
        self.agent = agent_client

    async def prompt(self, message_text: str):
        human_message = HumanMessage(
            content=message_text,
            additional_kwargs={
                'attachments': ['47be70de-2135-4d15-ab31-fded0bd5a4a6']
            }
        )
        result = await self.agent.send_prompt(human_message)
        return result