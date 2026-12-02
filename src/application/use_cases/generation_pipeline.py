"""Общий конвейер генерации: prompt -> flow -> scenario -> json -> нормализация.

До этого конвейер был выписан дважды - в `BaseGenerateTestUseCase` и в
`RegenerateTestFromResultsUseCase`. Любая правка промтов, профилей или
веерной генерации требовала синхронной правки в двух местах, и они уже начали
расходиться (второй use case не строил spec_context через общий метод и не
применял инструкции по видам одинаково).

Проверки и политика повторов остаются в use case: они у двух сценариев разные.
"""

import asyncio
import logging

from src.application.common.exceptions import EmptyGenerationError, GenerationError
from src.application.dto.progress import report_progress
from typing import Any

from src.application.interfaces.agents import (
    IFlowControlService,
    IJsonAgentService,
    IPromptAgentService,
    IScenarioAgentService,
)
from src.application.interfaces.repositories import IUserFilesRepository
from src.application.interfaces.spec_context import ISpecContext
from src.application.prompts import type_instructions
from src.application.use_cases.normalize_tests import (
    normalize_test_credentials,
    normalize_test_request_targets,
)
from src.domain.entities.tests import TestType

logger = logging.getLogger(__name__)

FLOW_SEPARATOR = "\n\n---\n\n"


class GenerationPlan:
    """Результат планирующей части конвейера."""

    __slots__ = ("prompt_result", "flows", "user_prompt")

    def __init__(self, prompt_result: Any, flows: list[str], user_prompt: str = ""):
        self.prompt_result = prompt_result
        self.flows = flows
        self.user_prompt = user_prompt

    @property
    def flow_text(self) -> str:
        """Все потоки одной строкой - вход scenario-агента без веера."""
        return FLOW_SEPARATOR.join(self.flows)

    def with_request(self, text: str) -> str:
        if not self.user_prompt:
            return text
        return f"Исходное задание. Соблюдай явные ограничения пользователя:\n{self.user_prompt}\n\n{text}"


class GenerationPipeline:
    """Агентная часть генерации, одинаковая для всех видов тестирования."""

    def __init__(
            self,
            files: IUserFilesRepository,
            prompt_generator: IPromptAgentService,
            flow_generator: IFlowControlService,
            scenario_generator: IScenarioAgentService,
            json_generator: IJsonAgentService,
            fanout_enabled: bool = True,
            scenario_concurrency: int = 4,
    ):
        self.files = files
        self.prompt_generator = prompt_generator
        self.flow_generator = flow_generator
        self.scenario_generator = scenario_generator
        self.json_generator = json_generator
        self.fanout_enabled = fanout_enabled
        self.scenario_concurrency = max(1, scenario_concurrency)

    async def build_spec_context(self, user_id: int) -> ISpecContext:
        """Собирает индекс спецификации один раз на весь запрос генерации."""
        # Импорт отложенный: SpecContextProvider тянет за собой Chroma и клиент
        # эмбеддингов, а агентная часть конвейера должна оставаться проверяемой
        # без векторного стора.
        from src.application.services_agents.spec_context import SpecContextProvider

        report_progress("context", "Загружаем спецификации API")
        files_raw = await self.files.get_raws_by_user_id(user_id)
        spec_context = SpecContextProvider()
        await spec_context.build(files_raw)
        if spec_context.is_empty:
            raise EmptyGenerationError("Загрузите спецификацию OpenAPI с HTTP-операциями")
        logger.info("generation_context_loaded user_id=%s files=%s", user_id, len(files_raw))
        return spec_context

    async def plan(self, prompt: str, test_type: TestType) -> GenerationPlan:
        """Расширяет пользовательский запрос в набор тестовых потоков."""
        report_progress("planning", "Уточняем запрос и составляем план покрытия")
        prompt_result = await self.prompt_generator.generate(prompt, test_type=test_type)
        logger.info("generation_prompt_agent_completed test_type=%s", test_type)

        flows = await self.flow_generator.generate(prompt_result, test_type=test_type)
        logger.info(
            "generation_flows_completed test_type=%s flows=%s",
            test_type,
            len(flows),
        )
        flows = list(dict.fromkeys(flow.strip() for flow in flows if flow and flow.strip()))
        if not flows and not prompt.strip():
            raise EmptyGenerationError("Не удалось составить план сценариев. Уточните запрос.")
        return GenerationPlan(prompt_result=prompt_result, flows=flows or [prompt], user_prompt=prompt)

    @staticmethod
    def _as_text(scenario_result: Any) -> str:
        if scenario_result is None:
            return ""
        return getattr(scenario_result, "content", None) or str(scenario_result)

    async def _scenario_text_single(
            self,
            flow_text: str,
            spec_context: ISpecContext,
            test_type: TestType,
            regeneration_prompt: str | None,
    ) -> str:
        result = await self.scenario_generator.generate(
            flow_text,
            spec_context,
            regeneration_prompt=regeneration_prompt,
            type_instructions=type_instructions(test_type),
        )
        return self._as_text(result)

    async def _scenario_texts_fanout(
            self,
            plan: GenerationPlan,
            spec_context: ISpecContext,
            test_type: TestType,
            regeneration_prompt: str | None,
    ) -> list[str]:
        """Вызывает scenario-агента на каждый поток и склеивает результаты.

        Один вызов на склеенный текст заставлял модель сжимать N потоков под
        общий лимит токенов - это и было потолком количества сценариев. Здесь
        каждый поток получает полный бюджет и полное внимание модели.
        """
        semaphore = asyncio.Semaphore(self.scenario_concurrency)

        async def run(index: int, flow: str) -> str | None:
            async with semaphore:
                for attempt in range(2):
                    try:
                        text = await self._scenario_text_single(
                            plan.with_request(flow), spec_context, test_type, regeneration_prompt,
                        )
                        if not text.strip():
                            raise EmptyGenerationError("Пустой ответ для потока сценариев")
                        return text
                    except Exception as error:
                        if attempt == 1:
                            logger.warning("scenario_flow_failed index=%s error=%s", index, type(error).__name__)
                            return None
                return None

        results = await asyncio.gather(*(run(index, flow) for index, flow in enumerate(plan.flows)))
        texts = [text for text in results if text and text.strip()]
        if len(texts) != len(plan.flows):
            raise GenerationError(f"Не удалось построить {len(plan.flows) - len(texts)} из {len(plan.flows)} потоков. Неполный набор не сохранён.")

        logger.info(
            "scenario_fanout_completed test_type=%s flows=%s succeeded=%s concurrency=%s",
            test_type,
            len(plan.flows),
            len(texts),
            self.scenario_concurrency,
        )
        return texts

    async def scenario_text(
            self,
            plan: GenerationPlan,
            spec_context: ISpecContext,
            test_type: TestType,
            regeneration_prompt: str | None = None,
    ) -> str:
        """Текстовые сценарии по плану - веером или одним вызовом."""
        report_progress("scenarios", "Создаём сценарии по плану")
        if not plan.flows:
            raise EmptyGenerationError("План сценариев пуст")
        if self.fanout_enabled and len(plan.flows) > 1:
            return FLOW_SEPARATOR.join(await self._scenario_texts_fanout(
                plan, spec_context, test_type, regeneration_prompt,
            ))
        return await self._scenario_text_single(
            plan.with_request(plan.flow_text),
            spec_context,
            test_type,
            regeneration_prompt,
        )

    async def to_test(
            self,
            scenario_text: str,
            test_type: TestType | None = None,
            previous_test: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Переводит текстовые сценарии в исполнимый JSON и нормализует его."""
        if not scenario_text.strip():
            raise EmptyGenerationError("Агент вернул пустые сценарии")
        report_progress("assembly", "Собираем исполнимые запросы и проверки")
        generated_test = await self.json_generator.generate(scenario_text, test_type=test_type)
        return normalize_test_request_targets(
            normalize_test_credentials(generated_test),
            previous_test=previous_test,
        )

    async def generate(
            self,
            plan: GenerationPlan,
            spec_context: ISpecContext,
            test_type: TestType,
            regeneration_prompt: str | None = None,
            previous_test: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Полный проход от плана до нормализованного теста."""
        if self.fanout_enabled and len(plan.flows) > 1:
            report_progress("scenarios", "Создаём сценарии по каждому потоку")
            texts = await self._scenario_texts_fanout(plan, spec_context, test_type, regeneration_prompt)
            report_progress("assembly", "Собираем тесты отдельно для каждого потока")
            semaphore = asyncio.Semaphore(self.scenario_concurrency)

            async def convert(text):
                async with semaphore:
                    result = await self.to_test(plan.with_request(text), test_type=test_type, previous_test=previous_test)
                    if not isinstance(result, dict) or not result.get("scenarios"):
                        raise EmptyGenerationError("При сборке потеряны сценарии потока")
                    return result

            # TaskGroup отменяет соседние вызовы при ошибке или отключении клиента.
            try:
                async with asyncio.TaskGroup() as group:
                    tasks = [group.create_task(convert(text)) for text in texts]
            except ExceptionGroup as errors:
                raise GenerationError("Не удалось собрать все потоки тестов. Неполный набор не сохранён.") from errors
            return {"scenarios": [scenario for task in tasks for scenario in task.result()["scenarios"]]}
        text = await self.scenario_text(plan, spec_context, test_type, regeneration_prompt)
        return await self.to_test(
            plan.with_request(text) if text.strip() else text,
            test_type=test_type,
            previous_test=previous_test,
        )


__all__ = ["FLOW_SEPARATOR", "GenerationPipeline", "GenerationPlan"]
