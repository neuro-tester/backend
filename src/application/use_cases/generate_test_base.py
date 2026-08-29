import logging
from typing import Any

from src.application.common.exceptions import EmptyGenerationError, GenerationError
from src.application.dto.generation import GeneratedTest, GenerateTestCommand
from src.application.dto.tests import CreateTestData
from src.application.interfaces.agents import (
    ICorrectCheckerAgentService,
    IFlowControlService,
    IJsonAgentService,
    IPromptAgentService,
    IScenarioAgentService,
)
from src.application.interfaces.repositories import ITestsRepository, IUserFilesRepository
from src.application.prompts import (
    build_regeneration_prompt,
    build_scenario_generation_prompt,
    type_instructions,
)
from src.application.interfaces.spec_context import ISpecContext
from src.application.services_agents.spec_context import SpecContextProvider
from src.application.use_cases.normalize_tests import (
    normalize_test_credentials,
    normalize_test_request_targets,
)
from src.domain.entities.tests import TestScenario, TestType
from src.domain.services.checker_policy import blocking_issues, merge_checker_results
from src.domain.services.test_contract_validator import validate_generated_test

logger = logging.getLogger(__name__)


class BaseGenerateTestUseCase:
    """Оркестрация генерации набора тестов, общая для всех видов тестирования.

    Наследники задают только `test_type`: от него зависят инструкции
    scenario-агента и значение, под которым тест сохраняется.

    Порядок работы:
      1. Загрузка файлов спецификации пользователя из S3.
      2. Построение индекса спецификации - один раз на запрос.
      3. prompt-agent -> flow-control -> scenario-agent -> json-agent.
      4. Нормализация учетных данных и request target.
      5. Детерминированная проверка контракта, затем LLM-чекер.
      6. До MAX_REGENERATION_ATTEMPTS перегенераций по блокирующим замечаниям.
      7. Сохранение результата.
    """

    MAX_REGENERATION_ATTEMPTS = 2
    test_type: TestType = TestType.E2E

    def __init__(
            self,
            files: IUserFilesRepository,
            tests: ITestsRepository,
            prompt_generator: IPromptAgentService,
            flow_generator: IFlowControlService,
            scenario_generator: IScenarioAgentService,
            json_generator: IJsonAgentService,
            correctness_checker: ICorrectCheckerAgentService,
    ):
        self.files = files
        self.tests = tests
        self.prompt_generator = prompt_generator
        self.flow_generator = flow_generator
        self.scenario_generator = scenario_generator
        self.json_generator = json_generator
        self.correctness_checker = correctness_checker

    @staticmethod
    def _validate_generated_test(generated_test: dict) -> None:
        """Проверяет, что агент вернул непустую структуру теста."""
        scenarios = generated_test.get("scenarios") if isinstance(generated_test, dict) else None
        if scenarios is None:
            raise GenerationError("Агент вернул некорректную структуру теста")

        if not scenarios:
            raise EmptyGenerationError("Не найдено релевантных маршрутов по запросу")

    @staticmethod
    def _normalize(generated_test: dict[str, Any]) -> dict[str, Any]:
        """Приводит сгенерированный тест к исполнимому виду.

        `normalize_test_request_targets` убирает расхождение между step.path и
        устаревшим дублем request.path, который executor всё равно игнорирует.
        """
        return normalize_test_request_targets(normalize_test_credentials(generated_test))

    @staticmethod
    def _format_checker_error(checker_result: dict[str, Any]) -> str:
        issues = blocking_issues(checker_result)
        summary = checker_result.get("summary") or "Сгенерированные тесты не прошли проверку качества"
        return f"{summary}. Issues: {issues[:5]}"

    async def _generate_and_check(
            self,
            prompt_result: Any,
            flow_text: str,
            spec_context: ISpecContext,
            regeneration_prompt: str | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        logger.info(
            "generation_attempt_started test_type=%s has_regeneration_prompt=%s",
            self.test_type,
            regeneration_prompt is not None,
        )
        scenario_result = await self.scenario_generator.generate(
            flow_text,
            spec_context,
            regeneration_prompt=regeneration_prompt,
            type_instructions=type_instructions(self.test_type),
        )
        scenario_text = scenario_result.content if hasattr(scenario_result, "content") else str(scenario_result)

        generated_test = await self.json_generator.generate(scenario_text)
        generated_test = self._normalize(generated_test)
        self._validate_generated_test(generated_test)

        # Детерминированная проверка идёт первой: она бесплатна и точна,
        # а LLM-чекер добавляет к ней содержательные замечания по замыслу.
        contract_result = validate_generated_test(generated_test, spec_context.index)
        llm_result = await self.correctness_checker.check(prompt_result, generated_test)
        checker_result = merge_checker_results(contract_result, llm_result)

        logger.info(
            "generation_attempt_completed test_type=%s scenarios=%s contract_issues=%s blocking_issues=%s",
            self.test_type,
            len(generated_test.get("scenarios", [])),
            len(contract_result.get("issues", [])),
            len(blocking_issues(checker_result)),
        )
        return generated_test, checker_result

    async def _build_spec_context(self, user_id: int) -> ISpecContext:
        """Собирает индекс спецификации один раз на весь запрос генерации."""
        files_raw = await self.files.get_raws_by_user_id(user_id)
        spec_context = SpecContextProvider()
        await spec_context.build(files_raw)
        logger.info("generation_context_loaded user_id=%s files=%s", user_id, len(files_raw))
        return spec_context

    async def execute(self, command: GenerateTestCommand) -> GeneratedTest:
        """
        Генерирует набор тестов по пользовательскому запросу и файлам контекста.

        Args:
            command: Команда с идентификатором пользователя и текстовым запросом на генерацию.

        Returns:
            DTO созданного теста с идентификатором, названием и структурой сценариев.
        """
        logger.info(
            "generation_started user_id=%s test_type=%s prompt_length=%s",
            command.user_id,
            self.test_type,
            len(command.prompt),
        )
        spec_context = await self._build_spec_context(command.user_id)

        prompt_result = await self.prompt_generator.generate(command.prompt)
        logger.info("generation_prompt_agent_completed user_id=%s", command.user_id)

        flows = await self.flow_generator.generate(prompt_result)
        flow_text = "\n\n---\n\n".join(flows)
        logger.info(
            "generation_flows_completed user_id=%s flows=%s flow_text_length=%s",
            command.user_id,
            len(flows),
            len(flow_text),
        )

        generated_test, checker_result = await self._generate_and_check(
            prompt_result,
            flow_text,
            spec_context,
            regeneration_prompt=build_scenario_generation_prompt(),
        )

        for attempt_number in range(1, self.MAX_REGENERATION_ATTEMPTS + 1):
            issues = blocking_issues(checker_result)
            if not issues:
                break

            logger.warning(
                "generation_retry_started user_id=%s attempt=%s blocking_issues=%s",
                command.user_id,
                attempt_number,
                len(issues),
            )
            regeneration_prompt = build_regeneration_prompt(
                checker_result.get("summary") or "Сгенерированные тесты не прошли проверку качества",
                issues,
                attempt_number,
            )
            generated_test, checker_result = await self._generate_and_check(
                prompt_result,
                flow_text,
                spec_context,
                regeneration_prompt=build_scenario_generation_prompt(regeneration_prompt),
            )

        if blocking_issues(checker_result):
            logger.error(
                "generation_failed user_id=%s test_type=%s blocking_issues=%s",
                command.user_id,
                self.test_type,
                len(blocking_issues(checker_result)),
            )
            raise GenerationError(self._format_checker_error(checker_result))

        return await self._save(command, generated_test)

    async def _save(self, command: GenerateTestCommand, generated_test: dict[str, Any]) -> GeneratedTest:
        test_name = TestScenario.build_name(command.prompt)
        created_test = await self.tests.create(
            CreateTestData(
                user_id=command.user_id,
                test_name=test_name,
                test=generated_test,
                test_type=self.test_type,
            )
        )
        logger.info(
            "generation_completed user_id=%s test_id=%s test_type=%s scenarios=%s",
            command.user_id,
            created_test.test_id,
            self.test_type,
            len(generated_test.get("scenarios", [])),
        )
        return GeneratedTest(
            test_id=created_test.test_id,
            test_name=created_test.test_name,
            test=created_test.test,
            test_type=self.test_type,
        )


__all__ = ["BaseGenerateTestUseCase"]
