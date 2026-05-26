import logging
from typing import Any, Literal

from src.application.common.exceptions import EmptyGenerationError, GenerationError
from src.application.dto.generation import GenerateE2ETestCommand, GeneratedTest
from src.application.dto.tests import CreateTestData
from src.application.interfaces.agents import (
    ICorrectCheckerAgentService,
    IFlowControlService,
    IJsonAgentService,
    IPromptAgentService,
    IScenarioAgentService,
)
from src.application.interfaces.repositories import ITestsRepository, IUserFilesRepository
from src.application.use_cases.normalize_tests import normalize_test_credentials
from src.domain.entities.tests import TestScenario

logger = logging.getLogger(__name__)


class GenerateE2ETestUseCase:
    MAX_REGENERATION_ATTEMPTS = 2
    SOFT_ISSUE_TYPES = {
        "coverage_gap",
        "insufficient_coverage",
        "missing_step",
        "extra_step",
        "logic_error",
    }
    SOFT_ISSUE_MARKERS = (
        "недостаточное покрытие",
        "непокрыт",
        "покрыт",
        "happy path",
        "негативн",
        "пограничн",
        "coverage",
        "лишний шаг",
        "лишние шаги",
        "extra step",
        "missing step",
        "пропущен",
        "пропуски",
        "отсутствует шаг",
    )
    BLOCKING_ISSUE_MARKERS = (
        "неверный endpoint",
        "неверный path",
        "неверный method",
        "неправильный endpoint",
        "неправильный path",
        "неправильный method",
        "endpoint не найден",
        "path не найден",
        "не существует",
        "не соответствует спецификации",
        "вне спецификации",
        "придуман",
        "несуществующий endpoint",
        "несуществующий path",
        "request.path",
        "неверные имена полей",
        "неверное поле",
        "лишнее поле",
        "отсутствует обязательное поле",
        "обязательное поле",
        "schema",
        "body field",
        "query field",
        "header field",
        "placeholder",
        "extract_to_shared_data",
        "не извлекается",
        "не создана переменная",
        "нет шага, который",
        "идентификатор",
        "id не",
        "token",
        "токен",
        "authorization",
        "авторизац",
        "login без",
        "регистрац",
        "русск",
        "описани",
        "невалидн",
        "invalid",
        "wrong",
        "unknown",
    )
    CHECKER_PREVENTION_INSTRUCTIONS = (
        "Preventive quality-checker instructions for scenario generation:\n"
        "1. Перед выводом каждого шага проверь, что method/path существуют в предоставленном контексте спецификации.\n"
        "2. Копируй path буквально из спецификации; path-параметры записывай как {{variable}}, а не русским описанием и не одинарными {variable}.\n"
        "3. request.body/query_params/headers должны содержать только поля из request schema или явно заданные во входном сценарии.\n"
        "4. Не используй русские описания вместо данных: 'Идентификатор корзины', 'ID товара', 'Токен авторизации' запрещены в path/body/query/header.\n"
        "5. Каждый {{variable}} должен быть создан раньше в этом же сценарии через extract_to_shared_data или задан в shared_data как placeholder.\n"
        "6. Если нужен login, по возможности сначала добавь регистрацию/создание аккаунта; данные регистрации и login должны совпадать.\n"
        "7. Для авторизованных шагов явно извлекай токен и передавай Authorization: Bearer {{token}}, если спецификация использует Bearer.\n"
        "8. response и response_status_code оставляй null: их заполняет executor после выполнения.\n"
        "9. expected_status_code указывай конкретным HTTP-кодом, соответствующим позитивному или негативному сценарию.\n"
        "10. Покрытие позитивных/негативных кейсов желательно, но важнее исполнимость: дополнительные проверочные запросы допустимы, если они валидны по спецификации и используют корректные данные.\n"
        "11. Если сомневаешься между полнотой покрытия и точностью контракта, выбирай точность контракта: меньше тестов лучше, чем выдуманные path/body/header.\n"
        "12. Для POST/PUT/PATCH с requestBody.required/properties обязательно заполни body всеми обязательными полями. Пустой body допустим только для endpoint без requestBody или для явного негативного кейса отсутствия body.\n"
        "13. Для позитивного создания/изменения сущности сначала найди requestBody schema в контексте и выпиши конкретный body с валидными значениями.\n"
        "14. Если создаешь несколько аккаунтов, email/username должны быть уникальными в каждом сценарии. Не используй один и тот же test@example.com во всех сценариях. При этом registration и login внутри одного сценария должны использовать одинаковые email/password.\n"
    )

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
        """
        Проверяет, что агент вернул непустую структуру e2e-теста.

        Args:
            generated_test: Сырые данные теста, полученные от JSON-агента.

        Returns:
            None.
        """
        scenarios = generated_test.get("scenarios") if isinstance(generated_test, dict) else None
        if scenarios is None:
            raise GenerationError("Агент вернул некорректную структуру e2e-теста")

        if not scenarios:
            raise EmptyGenerationError("Не найдено релевантных маршрутов по запросу")

    @staticmethod
    def _checker_found_issues(checker_result: Any) -> bool:
        return isinstance(checker_result, dict) and checker_result.get("status") == "issues_found"

    @staticmethod
    def _issue_text(issue: dict[str, Any]) -> str:
        return " ".join(
            str(issue.get(key) or "").lower()
            for key in ("type", "description", "planned_reference", "generated_reference")
        )

    @classmethod
    def _has_blocking_marker(cls, issue: dict[str, Any]) -> bool:
        text = cls._issue_text(issue)
        return any(marker in text for marker in cls.BLOCKING_ISSUE_MARKERS)

    @classmethod
    def _is_soft_nonblocking_issue(cls, issue: dict[str, Any]) -> bool:
        issue_type = str(issue.get("type") or "").strip().lower()
        if issue_type in cls.SOFT_ISSUE_TYPES and not cls._has_blocking_marker(issue):
            return True

        text = cls._issue_text(issue)
        has_soft_marker = any(marker in text for marker in cls.SOFT_ISSUE_MARKERS)
        return has_soft_marker and not cls._has_blocking_marker(issue)

    @classmethod
    def _blocking_checker_issues(cls, checker_result: Any) -> list[dict[str, Any]]:
        if not cls._checker_found_issues(checker_result):
            return []

        issues = checker_result.get("issues") or []
        if not isinstance(issues, list):
            return []

        return [
            issue
            for issue in issues
            if isinstance(issue, dict) and not cls._is_soft_nonblocking_issue(issue)
        ]

    @classmethod
    def _checker_found_blocking_issues(cls, checker_result: Any) -> bool:
        return bool(cls._blocking_checker_issues(checker_result))

    @staticmethod
    def _build_regeneration_prompt(checker_result: dict[str, Any], attempt_number: int) -> str:
        issues = GenerateE2ETestUseCase._blocking_checker_issues(checker_result)
        summary = checker_result.get("summary") or "Сгенерированные тесты не прошли проверку качества"
        issue_lines = []
        for index, issue in enumerate(issues[:10], start=1):
            issue_lines.append(
                (
                    f"{index}. type={issue.get('type')}; "
                    f"scenario_index={issue.get('scenario_index')}; "
                    f"step_index={issue.get('step_index')}; "
                    f"description={issue.get('description')}; "
                    f"expected={issue.get('planned_reference')}; "
                    f"actual={issue.get('generated_reference')}"
                )
            )

        return (
            f"Перегенерируй сценарии и JSON, исправив замечания quality-checker. Попытка перегенерации: {attempt_number}.\n"
            f"Summary: {summary}\n"
            "Issues:\n"
            + "\n".join(issue_lines)
            + "\n\nТребования к перегенерации:\n"
              "- Не сокращай покрытие positive/negative сценариев, если это можно сделать без выдуманных endpoint/path/body-полей.\n"
              "- Исправь extract_to_shared_data и все placeholder-подстановки.\n"
              "- Используй одинаковые учетные данные регистрации и login.\n"
              "- Используй только корректные endpoint path, method и request-поля из спецификации.\n"
              "- Для POST/PUT/PATCH с requestBody.required/properties заполни все обязательные поля body валидными значениями или {{placeholder}}.\n"
              "- Для авторизованных запросов извлекай token и передавай Authorization: Bearer {{token}}.\n"
              "- Для каждого {{variable}} должен быть предыдущий шаг с extract_to_shared_data, который создаёт эту переменную.\n"
              "- Нельзя использовать русские описания как значения path/body/header: используй реальные статические значения или {{placeholder}}.\n"
              "- Нельзя использовать endpoint checkout/cart/item/product с ID, который уже был слит, удалён или не был создан.\n"
              "- Если checker указал конкретный scenario_index/step_index по contract/data/auth ошибке, исправь именно этот сценарий и шаг, но не удаляй остальные валидные сценарии.\n"
              "- Перед финальным ответом сделай внутреннюю проверку: все method/path существуют в спецификации, body-поля совпадают со schema, expected_status_code соответствует позитивному или негативному кейсу."
        )

    @classmethod
    def _build_scenario_generation_prompt(cls, regeneration_prompt: str | None = None) -> str:
        if not regeneration_prompt:
            return cls.CHECKER_PREVENTION_INSTRUCTIONS
        return f"{cls.CHECKER_PREVENTION_INSTRUCTIONS}\n\nКонкретные замечания прошлой проверки:\n{regeneration_prompt}"

    @staticmethod
    def _format_checker_error(checker_result: dict[str, Any]) -> str:
        issues = GenerateE2ETestUseCase._blocking_checker_issues(checker_result)
        summary = checker_result.get("summary") or "Сгенерированные тесты не прошли проверку качества"
        return f"{summary}. Issues: {issues[:5]}"

    async def _generate_and_check(
            self,
            prompt_result: Any,
            flow_text: str,
            files_raw: list[bytes | str],
            file_ids: list[str],
            regeneration_prompt: str | None = None,
    ) -> tuple[dict[str, Any], Any]:
        logger.info(
            "generation_attempt_started has_regeneration_prompt=%s file_ids=%s files_raw=%s",
            regeneration_prompt is not None,
            len(file_ids),
            len(files_raw),
        )
        scenario_result = await self.scenario_generator.generate(
            flow_text,
            files_raw,
            file_ids,
            regeneration_prompt=regeneration_prompt,
        )
        scenario_text = scenario_result.content if hasattr(scenario_result, "content") else str(scenario_result)
        generated_test = await self.json_generator.generate(scenario_text, file_ids)
        generated_test = normalize_test_credentials(generated_test)
        self._validate_generated_test(generated_test)
        checker_result = await self.correctness_checker.check(prompt_result, generated_test)
        scenarios_count = len(generated_test.get("scenarios", [])) if isinstance(generated_test, dict) else 0
        blocking_count = len(self._blocking_checker_issues(checker_result))
        logger.info(
            "generation_attempt_completed scenarios=%s checker_status=%s blocking_issues=%s",
            scenarios_count,
            checker_result.get("status") if isinstance(checker_result, dict) else type(checker_result).__name__,
            blocking_count,
        )
        return generated_test, checker_result

    async def execute(self, command: GenerateE2ETestCommand) -> GeneratedTest:
        """
        Генерирует e2e-тест по пользовательскому запросу и файлам контекста.

        Args:
            command: Команда с идентификатором пользователя и текстовым запросом на генерацию.

        Returns:
            DTO созданного теста с идентификатором, названием и структурой сценариев.
        """
        logger.info("e2e_generation_started user_id=%s prompt_length=%s", command.user_id, len(command.prompt))
        user_files = await self.files.get_by_user_id(command.user_id)
        file_ids = [file.giga_file_id for file in user_files]
        files_raw = await self.files.get_raws_by_user_id(command.user_id)
        logger.info("e2e_generation_context_loaded user_id=%s files=%s", command.user_id, len(file_ids))

        prompt_result = await self.prompt_generator.generate(command.prompt, file_ids)
        logger.info("e2e_generation_prompt_agent_completed user_id=%s", command.user_id)
        flows = await self.flow_generator.generate(prompt_result)
        flow_text = "\n\n---\n\n".join(flows)
        logger.info("e2e_generation_flows_completed user_id=%s flows=%s flow_text_length=%s", command.user_id, len(flows), len(flow_text))
        generated_test, checker_result = await self._generate_and_check(
            prompt_result,
            flow_text,
            files_raw,
            file_ids,
            regeneration_prompt=self._build_scenario_generation_prompt(),
        )

        for attempt_number in range(1, self.MAX_REGENERATION_ATTEMPTS + 1):
            if not self._checker_found_blocking_issues(checker_result):
                break

            regeneration_prompt = self._build_regeneration_prompt(checker_result, attempt_number)
            logger.warning(
                "e2e_generation_retry_started user_id=%s attempt=%s blocking_issues=%s",
                command.user_id,
                attempt_number,
                len(self._blocking_checker_issues(checker_result)),
            )
            generated_test, checker_result = await self._generate_and_check(
                prompt_result,
                flow_text,
                files_raw,
                file_ids,
                regeneration_prompt=self._build_scenario_generation_prompt(regeneration_prompt),
            )

        if self._checker_found_blocking_issues(checker_result):
            logger.error(
                "e2e_generation_failed user_id=%s blocking_issues=%s",
                command.user_id,
                len(self._blocking_checker_issues(checker_result)),
            )
            raise GenerationError(self._format_checker_error(checker_result))

        test_name = TestScenario.build_name(command.prompt)
        scenarios_count = len(generated_test.get("scenarios", [])) if isinstance(generated_test, dict) else 0
        created_test = await self.tests.create(
            CreateTestData(
                user_id=command.user_id,
                test_name=test_name,
                test=generated_test,
            )
        )
        logger.info(
            "e2e_generation_completed user_id=%s test_id=%s scenarios=%s",
            command.user_id,
            created_test.test_id,
            scenarios_count,
        )
        return GeneratedTest(
            test_id=created_test.test_id,
            test_name=created_test.test_name,
            test=created_test.test,
        )
