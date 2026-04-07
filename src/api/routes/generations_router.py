from fastapi import APIRouter, Depends

from src.services.json_agent_service import JsonAgentService
from src.api.dependencies import get_json_agent_dependency, get_prompt_agent_dependency, get_scenario_agent_dependency
from src.services.promt_agent_service import PromptAgentService
from src.services.scenario_agent_service import ScenarioAgentService
from src.services.promt_agent_service import PromptAgentService
from src.schemas.neuro_schemas import PromptSchema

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
        prompt: PromptSchema,
        prompt_agent: PromptAgentService = Depends(get_prompt_agent_dependency),
        scenario_agent: ScenarioAgentService = Depends(get_scenario_agent_dependency),
        json_agent: JsonAgentService = Depends(get_json_agent_dependency)
):
    result1 = await prompt_agent.prompt(prompt.text)
    result2 = await scenario_agent.prompt(result1)
    result3 = await json_agent.prompt(result2.content)

    return f"{result1}\t{result2}\t{result3}"