import logging

from fastapi import Depends
from fastapi_cache import FastAPICache

from src.application.common.exceptions import NotFoundError
from src.application.dto.generation import GeneratedTest, GenerateTestCommand
from src.application.dto.neuro import JSONAgentStructured
from src.application.interfaces.repositories import ITestsRepository
from src.application.use_cases.generate_and_validate_test import GenerateAndValidateE2ETestUseCase
from src.application.use_cases.generate_test import (
    GenerateE2ETestUseCase,
    GenerateIntegrationTestUseCase,
    GenerateUnitTestUseCase,
)
from src.presentation.api.dependencies import (
    get_current_user,
    get_generate_e2e_test_use_case,
    get_generate_integration_test_use_case,
    get_generate_unit_test_use_case,
)
from src.presentation.api.dependencies.repositories import get_tests_repository
from src.presentation.api.dependencies.use_cases import get_generate_and_validate_e2e_test_use_case
from src.presentation.api.middlewares.routing_middleware import Router
from src.presentation.schemas.api_schemas.neuro_schemas import JSONAgentData, PromptSchema

logger = logging.getLogger(__name__)

router = Router(
    prefix="/generation-sequences",
    tags=["Последовательности генераций"],
)


def _to_response(generated: GeneratedTest) -> JSONAgentData:
    return JSONAgentData(
        test_id=generated.test_id,
        test_name=generated.test_name,
        test=JSONAgentStructured(**generated.test),
    )


@router.post("/units", response_model=JSONAgentData)
async def generate_units_sequence(
        prompt: PromptSchema,
        current_user=Depends(get_current_user),
        use_case: GenerateUnitTestUseCase = Depends(get_generate_unit_test_use_case),
):
    generated = await use_case.execute(
        GenerateTestCommand(
            user_id=current_user.id,
            prompt=prompt.text,
            test_type=use_case.test_type,
        )
    )
    await FastAPICache.clear(namespace="tests")
    return _to_response(generated)


@router.post("/integrations", response_model=JSONAgentData)
async def generate_integrations_sequence(
        prompt: PromptSchema,
        current_user=Depends(get_current_user),
        use_case: GenerateIntegrationTestUseCase = Depends(get_generate_integration_test_use_case),
):
    generated = await use_case.execute(
        GenerateTestCommand(
            user_id=current_user.id,
            prompt=prompt.text,
            test_type=use_case.test_type,
        )
    )
    await FastAPICache.clear(namespace="tests")
    return _to_response(generated)


@router.post("/end-to-end", response_model=JSONAgentData)
async def generate_e2e_sequence(
        prompt: PromptSchema,
        current_user=Depends(get_current_user),
        use_case: GenerateE2ETestUseCase = Depends(get_generate_e2e_test_use_case),
):
    generated = await use_case.execute(
        GenerateTestCommand(
            user_id=current_user.id,
            prompt=prompt.text,
            test_type=use_case.test_type,
        )
    )
    await FastAPICache.clear(namespace="tests")
    return _to_response(generated)


@router.post("/e2e/improve/{test_id}", response_model=JSONAgentData)
async def improve_e2e_test(
    test_id: str,
    current_user=Depends(get_current_user),
    use_case: GenerateAndValidateE2ETestUseCase = Depends(get_generate_and_validate_e2e_test_use_case),
    tests_repo: ITestsRepository = Depends(get_tests_repository),
):
    saved_test = await tests_repo.get(test_id)

    if not saved_test:
        raise NotFoundError("Тест не найден")

    command = GenerateTestCommand(
        user_id=saved_test.user_id,
        prompt=saved_test.test_name,
        test_type=saved_test.test_type,
    )

    generated = await use_case.execute(
        command=command,
        test_id_for_analysis=test_id,
        regeneration_prompt=None,
    )
    await FastAPICache.clear(namespace="tests")

    return _to_response(generated)
