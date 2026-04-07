import logging

from fastapi import APIRouter, Depends

from src.api.dependencies import get_json_agent, get_prompt_agent, get_scenario_agent
from src.schemas.ai_schemas.json_agent_structed import TextReviewSchema
from src.services.scenario_agent_service import ScenarioAgentService
from src.services.promt_agent_service import PromptAgentService
from src.services.json_agent_service import JsonAgentService
from src.schemas.api_schemas.neuro_schemas import PromptSchema

logger = logging.getLogger(__name__)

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


@router.post("/end-to-end", response_model=TextReviewSchema)
async def generate_e2e_sequence(
        prompt: PromptSchema,
        prompt_agent: PromptAgentService = Depends(get_prompt_agent),
        scenario_agent: ScenarioAgentService = Depends(get_scenario_agent),
        json_agent: JsonAgentService = Depends(get_json_agent)
):
    result1 = await prompt_agent.prompt(prompt.text)
    logger.info(f"RES_1:\n{result1}")
    result2 = await scenario_agent.prompt(result1)
    logger.info(f"RES_2:\n{result2.content}")
    result3 = await json_agent.prompt(result2.content)
    logger.info(f"RES_3:\n{result3}")
    return result3