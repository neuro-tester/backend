from fastapi import APIRouter, Depends

from src.api.dependencies import get_prompt_agent, get_scenario_agent, get_json_agent
from src.services.scenario_agent_service import ScenarioAgentService
from src.services.promt_agent_service import PromptAgentService
from src.services.json_agent_service import JsonAgentService
from src.schemas.api_schemas.neuro_schemas import PromptSchema

router = APIRouter(
    prefix="/strict-generations",
    tags=["Прямые обращения к агентам"],
)


@router.post("/prompt-agent")
async def prompt_agent_route(
        prompt: PromptSchema,
        prompt_agent: PromptAgentService = Depends(get_prompt_agent)
):
    return await prompt_agent.prompt(prompt.text)


@router.post("/scenario-agent")
async def scenario_agent_route(
        prompt: PromptSchema,
        scenario_agent: ScenarioAgentService = Depends(get_scenario_agent)
):
    return await scenario_agent.prompt(prompt.text)


@router.post("/json-agent")
async def json_agent_route(
        prompt: PromptSchema,
        json_agent: JsonAgentService = Depends(get_json_agent)
):
    return await json_agent.prompt(prompt.text)