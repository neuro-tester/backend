import logging
from src.application.dto.progress import report_progress
from typing import Any

from src.application.common.exceptions import EmptyGenerationError, GenerationError
from src.application.dto.generation import (
    DEFAULT_RETRY_POLICY,
    GeneratedTest,
    GenerateTestCommand,
    RetryPolicy,
)
from src.application.dto.tests import CreateTestData
from src.application.interfaces.agents import ICorrectCheckerAgentService
from src.application.interfaces.repositories import ITestsRepository
from src.application.interfaces.spec_context import ISpecContext
from src.application.prompts import (
    build_regeneration_prompt,
    build_scenario_generation_prompt,
)
from src.application.use_cases.generation_pipeline import GenerationPipeline, GenerationPlan
from src.domain.entities.tests import TestScenario, TestType
from src.domain.services.checker_policy import blocking_issues, merge_checker_results
from src.domain.services.coverage_policy import validate_coverage
from src.domain.services.test_contract_validator import validate_generated_test

logger = logging.getLogger(__name__)


class BaseGenerateTestUseCase:
    """Оркестрация генерации набора тестов, общая для всех видов тестирования.

    Наследники задают только `test_type`: от него зависят профиль вида
    тестирования (длина сценариев, целевое количество, матрица покрытия) и
    значение, под которым тест сохраняется.

    Порядок работы:
      1. Загрузка файлов спецификации и построение индекса - один раз на запрос.
      2. prompt-agent -> flow-control -> scenario-agent -> json-agent.
      3. Нормализация учетных данных и request target.
      4. Детерминированные проверки контракта и покрытия, затем LLM-чекер.
      5. Перегенерации по блокирующим замечаниям в пределах `retry_policy`.
      6. Сохранение результата.

    Агентная часть живет в `GenerationPipeline` и общая с перегенерацией по
    результатам прогона; здесь остаются только проверки и политика повторов.
    """

    test_type: TestType = TestType.E2E

    def __init__(
            self,
            tests: ITestsRepository,
            pipeline: GenerationPipeline,
            correctness_checker: ICorrectCheckerAgentService,
            retry_policy: RetryPolicy = DEFAULT_RETRY_POLICY,
    ):
        self.tests = tests
        self.pipeline = pipeline
        self.correctness_checker = correctness_checker
        self.retry_policy = retry_policy

    def _blocking_issues(self, checker_result: dict[str, Any]) -> list[dict[str, Any]]:
        return blocking_issues(checker_result, self.retry_policy.retry_on_coverage_gap)

    @staticmethod
    def _validate_generated_test(generated_test: dict) -> None:
        """Проверяет, что агент вернул непустую структуру теста."""
        scenarios = generated_test.get("scenarios") if isinstance(generated_test, dict) else None
        if scenarios is None:
            raise GenerationError("Агент вернул некорректную структуру теста")

        if not scenarios:
            raise EmptyGenerationError("Не найдено релевантных маршрутов по запросу")

    def _format_checker_error(self, checker_result: dict[str, Any]) -> str:
        issues = self._blocking_issues(checker_result)
        summary = checker_result.get("summary") or "Сгенерированные тесты не прошли проверку качества"
        return f"{summary}. Issues: {issues[:5]}"

    def _salvage_valid_scenarios(
            self,
            generated_test: dict[str, Any],
            checker_result: dict[str, Any],
            spec_context: ISpecContext,
    ) -> dict[str, Any] | None:
        """Удаляет только сценарии с адресными блокирующими замечаниями.

        Quality-checker и детерминированный валидатор указывают scenario_index.
        Поэтому несколько плохих сценариев не должны уничтожать весь большой
        набор. Если хотя бы одно замечание нельзя однозначно привязать или после
        фильтрации контракт всё ещё нарушен, частичный результат не сохраняется.
        """
        scenarios = generated_test.get("scenarios") if isinstance(generated_test, dict) else None
        if not isinstance(scenarios, list) or not scenarios:
            return None

        rejected: set[int] = set()
        for issue in self._blocking_issues(checker_result):
            scenario_index = issue.get("scenario_index")
            if (
                isinstance(scenario_index, bool)
                or not isinstance(scenario_index, int)
                or not 0 <= scenario_index < len(scenarios)
            ):
                return None
            rejected.add(scenario_index)

        if not rejected:
            return generated_test

        accepted = [scenario for index, scenario in enumerate(scenarios) if index not in rejected]
        if not accepted:
            return None

        candidate = {**generated_test, "scenarios": accepted}
        contract_result = validate_generated_test(candidate, spec_context.index, self.test_type)
        coverage_result = validate_coverage(candidate, self.test_type)
        if self._blocking_issues(merge_checker_results(contract_result, coverage_result)):
            return None
        return candidate

    async def _generate_and_check(
            self,
            plan: GenerationPlan,
            spec_context: ISpecContext,
            regeneration_prompt: str | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        logger.info(
            "generation_attempt_started test_type=%s has_regeneration_prompt=%s",
            self.test_type,
            regeneration_prompt is not None,
        )
        generated_test = await self.pipeline.generate(
            plan,
            spec_context,
            self.test_type,
            regeneration_prompt=regeneration_prompt,
        )
        self._validate_generated_test(generated_test)

        # Детерминированные проверки идут первыми: они бесплатны и точны,
        # а LLM-чекер добавляет к ним содержательные замечания по замыслу.
        report_progress("validation", "Проверяем контракт API, покрытие и корректность")
        contract_result = validate_generated_test(generated_test, spec_context.index, self.test_type)
        coverage_result = validate_coverage(generated_test, self.test_type)
        llm_result = await self.correctness_checker.check(
            plan.with_request(str(plan.prompt_result)),
            generated_test,
            test_type=self.test_type,
        )
        checker_result = merge_checker_results(contract_result, coverage_result, llm_result)

        logger.info(
            "generation_attempt_completed test_type=%s scenarios=%s contract_issues=%s "
            "coverage_issues=%s blocking_issues=%s",
            self.test_type,
            len(generated_test.get("scenarios", [])),
            len(contract_result.get("issues", [])),
            len(coverage_result.get("issues", [])),
            len(self._blocking_issues(checker_result)),
        )
        return generated_test, checker_result

    async def _generate_with_empty_retry(
            self,
            plan: GenerationPlan,
            spec_context: ISpecContext,
            regeneration_prompt: str | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """Повторяет попытку, если агент вернул пустой набор сценариев.

        Бюджет здесь свой: пустой ответ - это сбой генерации, а не замечание
        чекера, и тратить на него попытки перегенерации по контракту незачем.
        """
        attempts = self.retry_policy.effective_attempts if self.retry_policy.retry_on_empty else 0

        for attempt in range(attempts + 1):
            try:
                return await self._generate_and_check(
                    plan,
                    spec_context,
                    regeneration_prompt=regeneration_prompt,
                )
            except EmptyGenerationError:
                if attempt >= attempts:
                    raise
                logger.warning(
                    "generation_empty_retry test_type=%s attempt=%s of=%s",
                    self.test_type,
                    attempt + 1,
                    attempts,
                )

        raise EmptyGenerationError("Не найдено релевантных маршрутов по запросу")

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
        spec_context = await self.pipeline.build_spec_context(command.user_id)
        plan = await self.pipeline.plan(command.prompt, self.test_type)

        generated_test, checker_result = await self._generate_with_empty_retry(
            plan,
            spec_context,
            regeneration_prompt=build_scenario_generation_prompt(),
        )

        best_generated_test = generated_test
        best_checker_result = checker_result
        best_blocking_count = len(self._blocking_issues(checker_result))

        for attempt_number in range(1, self.retry_policy.effective_attempts + 1):
            issues = self._blocking_issues(checker_result)
            if not issues:
                break

            logger.warning(
                "generation_retry_started user_id=%s attempt=%s blocking_issues=%s",
                command.user_id,
                attempt_number,
                len(issues),
            )
            report_progress("scenarios", f"Исправляем замечания: повтор {attempt_number}")
            regeneration_prompt = build_regeneration_prompt(
                checker_result.get("summary") or "Сгенерированные тесты не прошли проверку качества",
                issues,
                attempt_number,
            )
            generated_test, checker_result = await self._generate_with_empty_retry(
                plan,
                spec_context,
                regeneration_prompt=build_scenario_generation_prompt(regeneration_prompt),
            )

            current_blocking_count = len(self._blocking_issues(checker_result))
            if current_blocking_count < best_blocking_count:
                best_generated_test = generated_test
                best_checker_result = checker_result
                best_blocking_count = current_blocking_count
            elif current_blocking_count:
                logger.warning(
                    "generation_retry_stalled user_id=%s attempt=%s blocking_issues=%s best_blocking_issues=%s",
                    command.user_id,
                    attempt_number,
                    current_blocking_count,
                    best_blocking_count,
                )
                break

        remaining_issues = self._blocking_issues(checker_result)
        if remaining_issues:
            salvaged_test = self._salvage_valid_scenarios(
                best_generated_test,
                best_checker_result,
                spec_context,
            )
            if salvaged_test is None:
                logger.error(
                    "generation_failed user_id=%s test_type=%s blocking_issues=%s retries_enabled=%s attempts=%s",
                    command.user_id,
                    self.test_type,
                    best_blocking_count,
                    self.retry_policy.enabled,
                    self.retry_policy.effective_attempts,
                )
                raise GenerationError(self._format_checker_error(best_checker_result))

            generated_test = salvaged_test
            logger.warning(
                "generation_salvaged user_id=%s test_type=%s scenarios=%s rejected_scenarios=%s",
                command.user_id,
                self.test_type,
                len(generated_test["scenarios"]),
                len(best_generated_test["scenarios"]) - len(generated_test["scenarios"]),
            )

        report_progress("saving", "Сохраняем проверенный набор тестов")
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
