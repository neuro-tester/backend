from fastapi import APIRouter, Depends

from src.api.dependencies import get_tests_service
from src.services.tests_service import TestsService

router = APIRouter(
    prefix="/users",
    tags=["Тесты пользователей"]
)


@router.get("/{user_id}/tests")
async def get_user_tests(
        user_id: int,
        tests_service: TestsService = Depends(get_tests_service)
):
    tests = await tests_service.get_by_user(user_id)
    return {"success": True, "data": tests}


@router.get("/{user_id}/tests/{test_id}")
async def get_concrete_test(
        user_id: int,
        test_id: str,
        tests_service: TestsService = Depends(get_tests_service)
):
    test = await tests_service.get_by_id(test_id)
    return {"success": True, "data": test}


@router.delete("/{user_id}/tests/{test_id}")
async def delete_test(
        user_id: int,
        test_id: str,
        tests_service: TestsService = Depends(get_tests_service)
):
    deleted_test = await tests_service.delete_by_id(test_id)
    return {"success": True, "data": deleted_test}