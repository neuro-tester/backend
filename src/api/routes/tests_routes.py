from fastapi import Depends

from src.api.middlewares.routing_middleware import Router

from src.api.dependencies import get_tests_service
from src.schemas.api_schemas.tests_schemas import TestSchema
from src.services.tests_service import TestsService

router = Router(
    prefix="/users",
    tags=["Тесты пользователей"]
)


@router.get("/{user_id}/tests", response_model=list[TestSchema])
async def get_user_tests(
        user_id: int,
        tests_service: TestsService = Depends(get_tests_service)
):
    tests = await tests_service.get_by_user(user_id)
    return tests


@router.get("/{user_id}/tests/{test_id}", response_model=TestSchema)
async def get_concrete_test(
        user_id: int,
        test_id: str,
        tests_service: TestsService = Depends(get_tests_service)
):
    test = await tests_service.get_by_id(test_id)
    return test


@router.delete("/{user_id}/tests/{test_id}", response_model=TestSchema)
async def delete_test(
        user_id: int,
        test_id: str,
        tests_service: TestsService = Depends(get_tests_service)
):
    deleted_test = await tests_service.delete_by_id(test_id)
    return deleted_test