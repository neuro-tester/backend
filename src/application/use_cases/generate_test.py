from typing import Literal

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
from src.domain.entities.tests import TestScenario


class GenerateE2ETestUseCase:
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

    async def execute(self, command: GenerateE2ETestCommand) -> GeneratedTest:
        """
        Генерирует e2e-тест по пользовательскому запросу и файлам контекста.

        Args:
            command: Команда с идентификатором пользователя и текстовым запросом на генерацию.

        Returns:
            DTO созданного теста с идентификатором, названием и структурой сценариев.
        """
        user_files = await self.files.get_by_user_id(command.user_id)
        file_ids = [file.giga_file_id for file in user_files]
        files_raw = await self.files.get_raws_by_user_id(command.user_id)

        prompt_result = await self.prompt_generator.generate(command.prompt, file_ids)
        flows = await self.flow_generator.generate(prompt_result)
        flow_text = "\n\n---\n\n".join(flows)
        scenario_result = await self.scenario_generator.generate(flow_text, files_raw, file_ids)
        scenario_text = scenario_result.content if hasattr(scenario_result, "content") else str(scenario_result)
        generated_test = await self.json_generator.generate(scenario_text, file_ids)
        self._validate_generated_test(generated_test)
        await self.correctness_checker.check(prompt_result, generated_test)

        test_name = TestScenario.build_name(command.prompt)
        created_test = await self.tests.create(
            CreateTestData(
                user_id=command.user_id,
                test_name=test_name,
                test=generated_test,
            )
        )
        return GeneratedTest(
            test_id=created_test.test_id,
            test_name=created_test.test_name,
            test=created_test.test,
        )
