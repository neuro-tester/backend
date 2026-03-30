from langchain_core.messages import AIMessage, HumanMessage

from src.neuro_clients.promt_agent.prompt_agent import PromptAgentClient


class PromptAgentService:
    def __init__(self, agent_client: PromptAgentClient):
        self.agent = agent_client

    async def prompt(self, message_text: str):
        human_message = HumanMessage(
            content=message_text,
            additional_kwargs={
                'attachments': ['47be70de-2135-4d15-ab31-fded0bd5a4a6']
            }
        )
        result = await self.agent.send_prompt(human_message)
        return result.content