from src.application.services_agents.result_checker import ResultCheckerAgentService
from src.infrastructure.neuro_clients.result_checker.result_checker import ResultCheckerAgentClient
from src.application.services_agents.correct_checker import CorrectCheckerAgentService
from src.application.services_agents.flow_control import FlowControlService
from src.application.services_agents.json_agent import JsonAgentService
from src.application.services_agents.prompt_agent import PromptAgentService
from src.application.services_agents.scenario_agent import ScenarioAgentService
from src.infrastructure.neuro_clients.correct_checker.correct_checker import CorrectCheckerAgent
from src.infrastructure.neuro_clients.flow_control import FlowControl
from src.infrastructure.neuro_clients.json_agent.json_agent import JsonAgentClient
from src.infrastructure.neuro_clients.prompt_agent.prompt_agent import PromptAgentClient
from src.infrastructure.neuro_clients.scenario_agent.scenario_agent import ScenarioAgentClient


async def get_prompt_agent() -> PromptAgentService:
    return PromptAgentService(PromptAgentClient())


async def get_flow_control() -> FlowControlService:
    return FlowControlService(FlowControl(PromptAgentClient()))


async def get_scenario_agent() -> ScenarioAgentService:
    return ScenarioAgentService(ScenarioAgentClient())


async def get_json_agent() -> JsonAgentService:
    return JsonAgentService(JsonAgentClient())


async def get_correctness_checker_agent() -> CorrectCheckerAgentService:
    return CorrectCheckerAgentService(CorrectCheckerAgent())

async def get_result_checker_agent() -> ResultCheckerAgentService:
    return ResultCheckerAgentService(ResultCheckerAgentClient())
