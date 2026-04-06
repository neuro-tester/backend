from src.neuro_clients.json_agent.json_agent import JsonAgentClient
from src.services.json_agent_service import JsonAgentService
from src.neuro_clients.scenario_agent.scenario_agent import ScenarioAgentClient
from src.services.scenario_agent_service import ScenarioAgentService
from src.neuro_clients.promt_agent.prompt_agent import PromptAgentClient
from src.services.promt_agent_service import PromptAgentService


async def get_prompt_agent_dependency() -> PromptAgentService:
    return PromptAgentService(PromptAgentClient())

async def get_scenario_agent_dependency() -> ScenarioAgentService:
    return ScenarioAgentService(ScenarioAgentClient())

async def get_json_agent_dependency() -> JsonAgentService:
    return JsonAgentService(JsonAgentClient())
