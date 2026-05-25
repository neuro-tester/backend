import logging

from fastapi import Depends
from fastapi_cache import FastAPICache

from src.application.common.exceptions import NotFoundError, PermissionDeniedError
from src.application.interfaces.repositories import ITestsRepository
from src.presentation.api.dependencies.repositories import get_tests_repository
from src.application.use_cases.generate_and_validate_test import GenerateAndValidateE2ETestUseCase
from src.presentation.api.dependencies.use_cases import get_generate_and_validate_e2e_test_use_case
from src.presentation.api.middlewares.routing_middleware import Router
from src.application.use_cases.generate_test import GenerateE2ETestUseCase
from src.presentation.api.dependencies import get_current_user, get_generate_e2e_test_use_case
from src.presentation.schemas.api_schemas.neuro_schemas import PromptSchema, JSONAgentData
from src.application.dto.generation import GenerateE2ETestCommand
from src.application.dto.neuro import JSONAgentStructured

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
        current_user=Depends(get_current_user),
        use_case: GenerateE2ETestUseCase = Depends(get_generate_e2e_test_use_case),
        # use_case: GenerateAndValidateE2ETestUseCase = Depends(get_generate_and_validate_e2e_test_use_case)
):
    generated = await use_case.execute(
        GenerateE2ETestCommand(
            user_id=current_user.id,
            prompt=prompt.text,
        )
    )
    await FastAPICache.clear(namespace="tests")
    return JSONAgentData(
        test_id=generated.test_id,
        test_name=generated.test_name,
        test=JSONAgentStructured(**generated.test),
    )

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

    command = GenerateE2ETestCommand(
        user_id=saved_test.user_id,
        prompt=saved_test.test_name
    )

    generated = await use_case.execute(
        command=command,
        test_id_for_analysis=test_id,
        regeneration_prompt=None,  
    )
    await FastAPICache.clear(namespace="tests")

    return JSONAgentData(
        test_id=generated.test_id,
        test_name=generated.test_name,
        test=JSONAgentStructured(**generated.test),
    )
