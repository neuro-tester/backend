import logging

from fastapi import Depends

from src.api.middlewares.routing_middleware import Router
from src.api.dependencies import get_tests_service, get_test_executor, get_current_user
from src.http_client.test_executor import TestExecutor
from src.schemas.api_schemas.tests_schemas import TestSchema
from src.schemas.neuro_schemas.json_agent_structed import JSONAgentStructured
from src.services.tests_service import TestsService

logger = logging.getLogger(__name__)

router = Router(
    prefix="/executor",
    tags=["Исполнитель тестов"]
)


@router.post("/start-sending/{test_id}", response_model=TestSchema)
async def start_sending_requests(
        test_id: str,
        base_url: str,
        tests_service: TestsService = Depends(get_tests_service),
        test_executor: TestExecutor = Depends(get_test_executor),
        current_user = Depends(get_current_user)
):
    test = await tests_service.get_by_id(test_id)
    logger.info(f"FOUND_TEST\n{test}")
    test_task = JSONAgentStructured(**test.get("test"))
    result = await test_executor.run_e2e(base_url, test_task)
    updated = await tests_service.update_by_id(test_id, test.get("test"))
    logger.info(f"UPDATED\n{updated}")
    return {"test_id": updated.get("_id"), "test_name": updated.get("test_name"), "test": result.model_dump()}