import logging

from fastapi import Depends
from src.presentation.generation_stream import generation_stream
from fastapi_cache import FastAPICache

from src.application.common.exceptions import NotFoundError, PermissionDeniedError
from src.application.dto.generation import GeneratedTest, GenerateTestCommand
from src.application.dto.neuro import JSONAgentStructured
from src.application.interfaces.repositories import ITestsRepository
from src.application.use_cases.regenerate_test import RegenerateTestFromResultsUseCase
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
from src.presentation.api.dependencies.use_cases import get_regenerate_test_use_case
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
        stream: bool = False,
        current_user=Depends(get_current_user),
        use_case: GenerateUnitTestUseCase = Depends(get_generate_unit_test_use_case),
):
    async def operation():
        generated = await use_case.execute(GenerateTestCommand(
            user_id=current_user.id, prompt=prompt.text, test_type=use_case.test_type,
        ))
        await FastAPICache.clear(namespace="tests")
        return _to_response(generated)

    return generation_stream(operation) if stream else await operation()


@router.post("/integrations", response_model=JSONAgentData)
async def generate_integrations_sequence(
        prompt: PromptSchema,
        stream: bool = False,
        current_user=Depends(get_current_user),
        use_case: GenerateIntegrationTestUseCase = Depends(get_generate_integration_test_use_case),
):
    async def operation():
        generated = await use_case.execute(GenerateTestCommand(
            user_id=current_user.id, prompt=prompt.text, test_type=use_case.test_type,
        ))
        await FastAPICache.clear(namespace="tests")
        return _to_response(generated)

    return generation_stream(operation) if stream else await operation()


@router.post("/end-to-end", response_model=JSONAgentData)
async def generate_e2e_sequence(
        prompt: PromptSchema,
        stream: bool = False,
        current_user=Depends(get_current_user),
        use_case: GenerateE2ETestUseCase = Depends(get_generate_e2e_test_use_case),
):
    async def operation():
        generated = await use_case.execute(GenerateTestCommand(
            user_id=current_user.id, prompt=prompt.text, test_type=use_case.test_type,
        ))
        await FastAPICache.clear(namespace="tests")
        return _to_response(generated)

    return generation_stream(operation) if stream else await operation()


async def _improve_test(
    test_id: str,
    current_user,
    use_case: RegenerateTestFromResultsUseCase,
    tests_repo: ITestsRepository,
) -> JSONAgentData:
    """Перегенерация сохранённого теста по разбору его прошлого прогона."""
    saved_test = await tests_repo.get(test_id)

    if not saved_test:
        raise NotFoundError("Тест не найден")

    # Владение проверяется здесь, а не в use case: маршрут берет user_id из самого
    # теста, поэтому без этой проверки любой авторизованный пользователь может
    # перезаписать чужой тест и запустить генерацию по чужим файлам спецификации.
    if not current_user.is_admin() and saved_test.user_id != current_user.id:
        logger.warning(
            "improve_test_denied test_id=%s owner_id=%s requester_id=%s",
            test_id,
            saved_test.user_id,
            current_user.id,
        )
        raise PermissionDeniedError("Нет доступа к тестовому сценарию")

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


@router.post("/improve/{test_id}", response_model=JSONAgentData)
async def improve_test(
    test_id: str,
    current_user=Depends(get_current_user),
    use_case: RegenerateTestFromResultsUseCase = Depends(get_regenerate_test_use_case),
    tests_repo: ITestsRepository = Depends(get_tests_repository),
):
    return await _improve_test(test_id, current_user, use_case, tests_repo)


# Прежний путь остаётся алиасом на один релиз: фронтенд переключается сразу,
# внешние интеграции - в своём темпе. Вид теста всегда брался из самого теста,
# поэтому "e2e" в пути ничего не означал и до этого. Отдельная функция, а не
# второй декоратор: Router оборачивает ответ, и стек декораторов обернул бы его дважды.
@router.post("/e2e/improve/{test_id}", response_model=JSONAgentData, include_in_schema=False)
async def improve_e2e_test_deprecated(
    test_id: str,
    current_user=Depends(get_current_user),
    use_case: RegenerateTestFromResultsUseCase = Depends(get_regenerate_test_use_case),
    tests_repo: ITestsRepository = Depends(get_tests_repository),
):
    logger.info("deprecated_route_used path=/generation-sequences/e2e/improve test_id=%s", test_id)
    return await _improve_test(test_id, current_user, use_case, tests_repo)
