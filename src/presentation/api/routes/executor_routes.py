import logging

from fastapi import Depends, Query
from fastapi_cache import FastAPICache

from src.application.dto.tests import ExecuteTestCommand
from src.application.use_cases.execute_test import ExecuteE2ETestUseCase
from src.presentation.api.dependencies import get_current_user, get_execute_e2e_test_use_case
from src.presentation.api.middlewares.routing_middleware import Router
from src.presentation.schemas.api_schemas.tests_schemas import TestSchema

logger = logging.getLogger(__name__)

router = Router(
    prefix="/executor",
    tags=["Исполнитель тестов"]
)


@router.post("/start-sending/{test_id}", response_model=TestSchema)
async def start_sending_requests(
        test_id: str,
        base_url: str | None = Query(default=None),
        auth_token: str | None = Query(default=None),
        current_user=Depends(get_current_user),
        use_case: ExecuteE2ETestUseCase = Depends(get_execute_e2e_test_use_case),
):
    updated = await use_case.execute(
        ExecuteTestCommand(
            user_id=current_user.id,
            test_id=test_id,
            base_url=base_url,
            auth_token=auth_token,
            is_admin=current_user.is_admin(),
        )
    )
    await FastAPICache.clear(namespace="tests")
    logger.info("test_execution_updated test_id=%s user_id=%s", test_id, current_user.id)
    return TestSchema.from_dto(updated)
