from fastapi import Depends

from src.application.use_cases.manage_tests import (
    DeleteTestUseCase,
    GetTestUseCase,
    GetUserTestsUseCase,
    RenameTestUseCase,
    UpdateTestUseCase,
)
from src.presentation.api.dependencies import (
    get_delete_test_use_case,
    get_rename_test_use_case,
    get_test_use_case,
    get_update_test_use_case,
    get_user_tests_use_case,
)
from src.presentation.api.middlewares.routing_middleware import Router
from src.presentation.schemas.api_schemas.tests_schemas import RenameTestSchema, TestSchema, UpdateTestSchema

router = Router(
    prefix="/users",
    tags=["Тесты пользователей"]
)


@router.get("/{user_id}/tests", response_model=list[TestSchema])
async def get_user_tests(
        user_id: int,
        use_case: GetUserTestsUseCase = Depends(get_user_tests_use_case)
):
    tests = await use_case.execute(user_id)
    return [TestSchema.from_dto(test) for test in tests]


@router.get("/{user_id}/tests/{test_id}", response_model=TestSchema)
async def get_concrete_test(
        user_id: int,
        test_id: str,
        use_case: GetTestUseCase = Depends(get_test_use_case)
):
    test = await use_case.execute(test_id)
    return TestSchema.from_dto(test)


@router.put("/{user_id}/tests/{test_id}/rename", response_model=TestSchema)
async def rename_concrete_test(
        user_id: int,
        test_id: str,
        renamed_test: RenameTestSchema,
        use_case: RenameTestUseCase = Depends(get_rename_test_use_case),
):
    test = await use_case.execute(test_id, renamed_test.test_name)
    return TestSchema.from_dto(test)


@router.put("/{user_id}/tests/{test_id}", response_model=TestSchema)
async def update_concrete_test(
        user_id: int,
        test_id: str,
        updated_test: UpdateTestSchema,
        use_case: UpdateTestUseCase = Depends(get_update_test_use_case),
):
    test = await use_case.execute(user_id, test_id, updated_test.test)
    return TestSchema.from_dto(test)


@router.delete("/{user_id}/tests/{test_id}", response_model=TestSchema)
async def delete_test(
        user_id: int,
        test_id: str,
        use_case: DeleteTestUseCase = Depends(get_delete_test_use_case)
):
    deleted_test = await use_case.execute(test_id)
    return TestSchema.from_dto(deleted_test)
