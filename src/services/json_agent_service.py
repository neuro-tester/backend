from langchain_core.messages import HumanMessage
from src.neuro_clients.json_agent.json_agent import JsonAgentClient


class JsonAgentService:
    def __init__(self, agent_client: JsonAgentClient):
        self.agent = agent_client

    async def prompt(self, message_text: str):
        human_message = HumanMessage(
            content=message_text,
            additional_kwargs={
                'attachments': ['9be086bd-0582-4054-9d8e-c75b34438e77']
            }
        )
        result = await self.agent.send_prompt(human_message)
        return result