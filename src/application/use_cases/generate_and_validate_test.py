import logging
from typing import Literal

from src.application.common.exceptions import NotFoundError
from src.application.interfaces.test_executor import ITestExecutor
from src.application.dto.generation import GenerateE2ETestCommand, GeneratedTest
from src.application.dto.tests import CreateTestData
from src.application.interfaces.agents import (
    IPromptAgentService,
    IFlowControlService,
    IScenarioAgentService,
    IJsonAgentService,
)
from src.application.interfaces.repositories import IUserFilesRepository, ITestsRepository

# src/application/use_cases/generate_and_validate_test.py

import logging
import json
from typing import Optional

from src.application.dto.generation import GenerateE2ETestCommand, GeneratedTest
from src.application.dto.tests import CreateTestData
from src.application.dto.checker import TestAnalysis
from src.application.interfaces.agents import (
    IPromptAgentService,
    IFlowControlService,
    IScenarioAgentService,
    IJsonAgentService,
    IResultCheckerAgentService,
)
from src.application.interfaces.repositories import IUserFilesRepository, ITestsRepository
from src.application.use_cases.normalize_tests import normalize_test_credentials

logger = logging.getLogger(__name__)

class GenerateAndValidateE2ETestUseCase:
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
        command: GenerateE2ETestCommand,
        test_id_for_analysis: str | None = None,
        regeneration_prompt: str | None = None,
    ) -> GeneratedTest:
        logger.info("improve_generation_started test_id_for_analysis=%s", test_id_for_analysis)

        saved_test = None
        user_files = await self.files.get_by_user_id(command.user_id)
        file_ids = [f.giga_file_id for f in user_files]
        files_raw = await self.files.get_raws_by_user_id(command.user_id)

        if test_id_for_analysis:
            saved_test = await self.tests.get(test_id_for_analysis)
            if not saved_test:
                raise NotFoundError("Тест не найден")

            execution_results = saved_test.execution_results
            if execution_results is None:
                raise ValueError("Тест ещё не выполнялся. Сначала нажмите «Выполнить».")

            analysis: TestAnalysis = await self.result_checker.analyze(
                extended_spec=command.prompt,    
                scenarios_json=saved_test.test,       
                execution_results=execution_results,
                file_ids=file_ids,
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

        prompt_result = await self.prompt_generator.generate(command.prompt, file_ids)
        flows = await self.flow_generator.generate(prompt_result)
        flow_text = "\n\n---\n\n".join(flows)

        scenario_result = await self.scenario_generator.generate(
            flow_text=flow_text,
            files_raw=files_raw,
            file_ids=file_ids,
            regeneration_prompt=regeneration_prompt
        )

        scenario_text = getattr(scenario_result, "content", str(scenario_result))
        generated_test = await self.json_generator.generate(scenario_text, file_ids)
        generated_test = normalize_test_credentials(generated_test)

        # Сохранение
        if test_id_for_analysis and saved_test is not None:

            updated_test = await self.tests.update(
                test_id=saved_test.test_id,
                test=generated_test
            )
            return GeneratedTest(
                test_id=updated_test.test_id,
                test_name=saved_test.test_name,   
                test=updated_test.test
            )
        else:
            test_name = f"{command.prompt[:70]}"   
            new_test = await self.tests.create(CreateTestData(
                user_id=command.user_id,
                test_name=test_name,
                test=generated_test
            ))
            return GeneratedTest(
                test_id=new_test.test_id,
                test_name=test_name,
                test=new_test.test
            )
