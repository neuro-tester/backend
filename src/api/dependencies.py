from src.neuro_clients.promt_agent.prompt_agent import PromptAgentClient
from src.services.promt_agent_service import PromptAgentService


async def get_prompt_agent_dependency() -> PromptAgentService:
    return PromptAgentService(PromptAgentClient())