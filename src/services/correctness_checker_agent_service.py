from langchain_core.messages import HumanMessage
from src.neuro_clients.correctness_checker_agent.correctness_checker_agent import CorrectCheckerAgent

class CorrectCheckerAgentService:
    def __init__(self, agent_client: CorrectCheckerAgent):
        self.agent = agent_client

    async def prompt(self, planned_message_text: str, generated_message_text: str):
        result = await self.agent.send_prompt(planned_message_text, generated_message_text)
        return result