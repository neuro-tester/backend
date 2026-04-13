from langchain_core.messages import HumanMessage
from src.neuro_clients.scenario_agent.scenario_agent import ScenarioAgentClient


class ScenarioAgentService:
    def __init__(self, agent_client: ScenarioAgentClient):
        self.agent = agent_client

    async def prompt(self, message_text: str, files: list, giga_ids: list[str]):
        human_message = HumanMessage(
            content=message_text,
            additional_kwargs={'attachments': giga_ids}
        )
        result = await self.agent.send_prompt(human_message, files)
        return result
    