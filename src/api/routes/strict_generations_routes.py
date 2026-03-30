from fastapi import APIRouter, Depends

router = APIRouter(
    prefix="/strict-generations",
    tags=["Прямые обращения к агентам"],
)


@router.post("/prompt-agent")
async def prompt_agent_route():
    ...


@router.post("/scenario-agent")
async def scenario_agent_route():
    ...


@router.post("/json-agent")
async def json_agent_route():
    ...