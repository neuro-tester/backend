import logging

from src.application.common.exceptions import NotFoundError
from src.application.dto.checker import TestAnalysis
from src.application.dto.generation import GeneratedTest, GenerateTestCommand
from src.application.dto.tests import CreateTestData
from src.application.interfaces.agents import (
    IFlowControlService,
    IJsonAgentService,
    IPromptAgentService,
    IResultCheckerAgentService,
    IScenarioAgentService,
)
from src.application.interfaces.repositories import ITestsRepository, IUserFilesRepository
from src.application.prompts import type_instructions
from src.application.services_agents.spec_context import SpecContextProvider
from src.application.use_cases.normalize_tests import (
    normalize_test_credentials,
    normalize_test_request_targets,
)
from src.domain.entities.tests import TestType

logger = logging.getLogger(__name__)

# Сколько операций спецификации отдавать result-checker'у как источник правды.
RESULT_CHECKER_SPEC_LIMIT = 40


class GenerateAndValidateE2ETestUseCase:
    """Перегенерация теста по разбору результатов его предыдущего выполнения.

    Отличие от `BaseGenerateTestUseCase`: точка входа - уже выполненный тест,
    а промт перегенерации приходит от result-checker, а не от correctness-checker.
    """

    def __init__(
        self,
        files: IUserFilesRepository,
        tests: ITestsRepository,
        prompt_generator: IPromptAgentService,
        flow_generator: IFlowControlService,
        scenario_generator: IScenarioAgentService,
        json_generator: IJsonAgentService,
        result_checker: IResultCheckerAgentService,
    ):
        self.files = files
        self.tests = tests
        self.prompt_generator = prompt_generator
        self.flow_generator = flow_generator
        self.scenario_generator = scenario_generator
        self.json_generator = json_generator
        self.result_checker = result_checker

    async def execute(
        self,
        command: GenerateTestCommand,
        test_id_for_analysis: str | None = None,
        regeneration_prompt: str | None = None,
    ) -> GeneratedTest:
        logger.info("improve_generation_started test_id_for_analysis=%s", test_id_for_analysis)

        files_raw = await self.files.get_raws_by_user_id(command.user_id)
        spec_context = SpecContextProvider()
        await spec_context.build(files_raw)

        saved_test = None
        test_type = command.test_type

        if test_id_for_analysis:
            saved_test = await self.tests.get(test_id_for_analysis)
            if not saved_test:
                raise NotFoundError("Тест не найден")

            test_type = saved_test.test_type
            execution_results = saved_test.execution_results
            if execution_results is None:
                raise ValueError("Тест ещё не выполнялся. Сначала нажмите «Выполнить».")

            analysis: TestAnalysis = await self.result_checker.analyze(
                extended_spec=command.prompt,
                scenarios_json=saved_test.test,
                execution_results=execution_results,
                spec_text=spec_context.context_text(command.prompt, limit=RESULT_CHECKER_SPEC_LIMIT),
            )

            logger.info(
                "result_checker_summary success_rate=%.3f classification=%s summary=%s",
                analysis.overall_success_rate,
                analysis.error_classification,
                analysis.summary,
            )

            if analysis.regeneration_prompt:
                regeneration_prompt = analysis.regeneration_prompt
                logger.info("result_checker_regeneration_prompt_received length=%s", len(regeneration_prompt))

        prompt_result = await self.prompt_generator.generate(command.prompt)
        flows = await self.flow_generator.generate(prompt_result)
        flow_text = "\n\n---\n\n".join(flows)

        scenario_result = await self.scenario_generator.generate(
            flow_text=flow_text,
            spec_context=spec_context,
            regeneration_prompt=regeneration_prompt,
            type_instructions=type_instructions(test_type),
        )

        scenario_text = getattr(scenario_result, "content", str(scenario_result))
        generated_test = await self.json_generator.generate(scenario_text)
        generated_test = normalize_test_request_targets(
            normalize_test_credentials(generated_test),
            previous_test=saved_test.test if saved_test else None,
        )

        if test_id_for_analysis and saved_test is not None:
            updated_test = await self.tests.update(test_id=saved_test.test_id, test=generated_test)
            return GeneratedTest(
                test_id=updated_test.test_id,
                test_name=saved_test.test_name,
                test=updated_test.test,
                test_type=test_type,
            )

        test_name = command.prompt[:70]
        new_test = await self.tests.create(
            CreateTestData(
                user_id=command.user_id,
                test_name=test_name,
                test=generated_test,
                test_type=test_type or TestType.E2E,
            )
        )
        return GeneratedTest(
            test_id=new_test.test_id,
            test_name=test_name,
            test=new_test.test,
            test_type=test_type,
        )
