from fastapi import APIRouter, Depends

from src.api.dependencies import get_prompt_agent_dependency
from src.services.promt_agent_service import PromptAgentService

router = APIRouter(
    prefix="/strict-generations",
    tags=["Прямые обращения к агентам"],
)


@router.post("/prompt-agent")
async def prompt_agent_route(
        message_text: str,
        prompt_agent: PromptAgentService = Depends(get_prompt_agent_dependency)
):
    return await prompt_agent.prompt(message_text)


@router.post("/scenario-agent")
async def scenario_agent_route():
    ...


@router.post("/json-agent")
async def json_agent_route():
    ...