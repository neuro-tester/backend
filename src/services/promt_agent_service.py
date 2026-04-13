from langchain_core.messages import HumanMessage
from src.neuro_clients.promt_agent.prompt_agent import PromptAgentClient


class PromptAgentService:
    def __init__(self, agent_client: PromptAgentClient):
        self.agent = agent_client

    async def prompt(self, message_text: str, giga_ids: list[str]):
        human_message = HumanMessage(
            content=message_text,
            additional_kwargs={'attachments': giga_ids}
        )
        result = await self.agent.send_prompt(human_message)
        return result.content