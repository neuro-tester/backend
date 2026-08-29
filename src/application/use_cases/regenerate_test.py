import logging

from src.application.common.exceptions import NotFoundError
from src.application.dto.checker import TestAnalysis
from src.application.dto.generation import GeneratedTest, GenerateTestCommand
from src.application.dto.tests import CreateTestData
from src.application.interfaces.agents import IResultCheckerAgentService
from src.application.interfaces.repositories import ITestsRepository
from src.application.use_cases.generation_pipeline import GenerationPipeline
from src.domain.entities.tests import TestType

logger = logging.getLogger(__name__)

# Сколько операций спецификации отдавать result-checker'у как источник правды.
RESULT_CHECKER_SPEC_LIMIT = 40


class RegenerateTestFromResultsUseCase:
    """Перегенерация теста по разбору результатов его предыдущего выполнения.

    Отличие от `BaseGenerateTestUseCase`: точка входа - уже выполненный тест,
    а промт перегенерации приходит от result-checker, а не от correctness-checker.
    Агентная часть при этом общая - `GenerationPipeline`.
    """

    def __init__(
        self,
        tests: ITestsRepository,
        pipeline: GenerationPipeline,
        result_checker: IResultCheckerAgentService,
    ):
        self.tests = tests
        self.pipeline = pipeline
        self.result_checker = result_checker

    async def _analysis_prompt(
        self,
        command: GenerateTestCommand,
        saved_test,
        spec_context,
    ) -> str | None:
        """Промт перегенерации по разбору прошлого прогона."""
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
            logger.info(
                "result_checker_regeneration_prompt_received length=%s",
                len(analysis.regeneration_prompt),
            )
            return analysis.regeneration_prompt
        return None

    async def execute(
        self,
        command: GenerateTestCommand,
        test_id_for_analysis: str | None = None,
        regeneration_prompt: str | None = None,
    ) -> GeneratedTest:
        logger.info("improve_generation_started test_id_for_analysis=%s", test_id_for_analysis)

        spec_context = await self.pipeline.build_spec_context(command.user_id)

        saved_test = None
        test_type = command.test_type or TestType.E2E

        if test_id_for_analysis:
            saved_test = await self.tests.get(test_id_for_analysis)
            if not saved_test:
                raise NotFoundError("Тест не найден")

            test_type = saved_test.test_type or TestType.E2E
            analysis_prompt = await self._analysis_prompt(command, saved_test, spec_context)
            if analysis_prompt:
                regeneration_prompt = analysis_prompt

        plan = await self.pipeline.plan(command.prompt, test_type)
        generated_test = await self.pipeline.generate(
            plan,
            spec_context,
            test_type,
            regeneration_prompt=regeneration_prompt,
            previous_test=saved_test.test if saved_test else None,
        )

        if saved_test is not None:
            updated_test = await self.tests.update(test_id=saved_test.test_id, test=generated_test)
            logger.info(
                "improve_generation_completed test_id=%s test_type=%s scenarios=%s",
                saved_test.test_id,
                test_type,
                len(generated_test.get("scenarios", [])),
            )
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
                test_type=test_type,
            )
        )
        return GeneratedTest(
            test_id=new_test.test_id,
            test_name=test_name,
            test=new_test.test,
            test_type=test_type,
        )


__all__ = ["RESULT_CHECKER_SPEC_LIMIT", "RegenerateTestFromResultsUseCase"]
