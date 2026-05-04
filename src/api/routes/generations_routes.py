import logging

from fastapi import Depends

from src.services.correctness_checker_agent_service import CorrectCheckerAgentService
from src.services.flow_control_service import FlowControlService
from src.api.middlewares.routing_middleware import Router

from src.api.dependencies import get_correctness_checker_agent, get_flow_control, get_json_agent, get_prompt_agent, get_scenario_agent, get_tests_service, \
    get_users_service, get_current_user
from src.schemas.api_schemas.neuro_schemas import PromptSchema, JSONAgentData
from src.services.scenario_agent_service import ScenarioAgentService
from src.services.promt_agent_service import PromptAgentService
from src.services.json_agent_service import JsonAgentService
from src.services.tests_service import TestsService
from src.services.users_service import UsersService

logger = logging.getLogger(__name__)

router = Router(
    prefix="/generation-sequences",
    tags=["Последовательности генераций"],
)

@router.post("/units")
async def generate_units_sequence():
    return {"Hello": "world"}


@router.post("/integrations")
async def generate_integrations_sequence():
    return {"Hello": "world"}


@router.post("/end-to-end", response_model=JSONAgentData)
async def generate_e2e_sequence(
        prompt: PromptSchema,
        users_service: UsersService = Depends(get_users_service),
        prompt_agent: PromptAgentService = Depends(get_prompt_agent),
        flow_control: FlowControlService = Depends(get_flow_control),
        scenario_agent: ScenarioAgentService = Depends(get_scenario_agent),
        json_agent: JsonAgentService = Depends(get_json_agent),
        checker_agent: CorrectCheckerAgentService = Depends(get_correctness_checker_agent),
        tests_service: TestsService = Depends(get_tests_service),
        current_user = Depends(get_current_user)
):
    user_files = await users_service.get_files(current_user.id)
    giga_ids = [a.giga_file_id for a in user_files.get("files")]
    logger.info(f"giga_ids: {giga_ids}")
    user_files_raws = await users_service.get_files_raws(current_user.id)
    result1 = await prompt_agent.prompt(prompt.text, giga_ids)
    logger.info(f"RES_1:\n{result1}")
    result_flows = await flow_control.generate_flows(result1)
    flow_text = "\n\n---\n\n".join(result_flows)
    logger.info(f"RES_FLOWS:\n{flow_text}")
    result2 = await scenario_agent.prompt(flow_text, user_files_raws, giga_ids)
    logger.info(f"RES_2:\n{result2.content}")
    result3 = await json_agent.prompt(result2.content, giga_ids)
    logger.info(f"RES_3:\n{result3}")
    result4 = await checker_agent.prompt(result1, result3)
    logger.info(f"RES_4:\n{result4}")
    test_name = prompt.text[:24] + "..." if len(prompt.text) > 25 else prompt.text
    created = await tests_service.create_test(current_user.id, test_name, result3.model_dump())
    logger.info(f"CREATED:\n{created}")
    # return {"success": True, "data": {"test_id": created.get("_id"), "test_name": test_name, "test": result3}}
    return JSONAgentData(
        test_id=created["_id"],
        test_name=test_name,
        test=result3
    )