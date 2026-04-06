from fastapi import APIRouter, Depends

from src.api.dependencies import get_prompt_agent_dependency, get_scenario_agent_dependency
from src.services.promt_agent_service import PromptAgentService
from src.services.scenario_agent_service import ScenarioAgentService

router = APIRouter(
    prefix="/generation-sequences",
    tags=["Последовательности генераций"],
)

@router.post("/units")
async def generate_units_sequence():
    return {"Hello": "world"}


@router.post("/integrations")
async def generate_integrations_sequence():
    return {"Hello": "world"}


@router.post("/end-to-end")
async def generate_e2e_sequence(
        message_text: str,
        prompt_agent: PromptAgentService = Depends(get_prompt_agent_dependency),
        scenario_agent: ScenarioAgentService = Depends(get_scenario_agent_dependency)
):
    result1 = await prompt_agent.prompt(message_text)
    #return result1
    result2 = await scenario_agent.prompt(result1)
    return f"{result1}\t{result2}"