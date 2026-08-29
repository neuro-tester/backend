import logging
import re

from langchain_core.messages import HumanMessage

from src.application.dto.neuro import PromptAgentFirstVar
from src.application.prompts.profiles import planning_brief, profile_for
from src.domain.entities.tests import TestType

logger = logging.getLogger(__name__)

HEADING_PATTERN = re.compile(r'#+\s*.*?\n')


class FlowControl:
    """Расширяет каждый первичный сценарий в подробный список шагов.

    Раньше расширение всегда шло по e2e-правилам ("раскрой сценарий полно"),
    независимо от запрошенного вида тестирования. Теперь длина потока задаётся
    профилем: для UNIT это один основной шаг, а не цепочка из девяти.
    """

    def __init__(self, prompt_agent):
        self.prompt_agent = prompt_agent
        self.current_flow = None
        self.flow_history = []

    def _expansion_prompt(
        self,
        user_request: PromptAgentFirstVar,
        scenario: str,
        test_type: TestType | None,
    ) -> str:
        profile = profile_for(test_type)
        return (
            f"{self.prompt_agent.variations['flow_expansion']}\n\n"
            f"{planning_brief(test_type)}\n\n"
            f"Цель: {user_request.goal}\n"
            f"Сценарий: {scenario}\n"
            f"Контекст: {user_request.context}\n"
            f"Данные: {user_request.data}\n\n"
            f"Раскрой этот сценарий как {profile.title}: "
            f"{profile.step_range} шагов, не больше и не меньше.\n"
            "Включи подготовку данных, основное действие и проверку результата в пределах "
            "этого ограничения по длине.\n"
            "Выведи только список шагов, каждый с новой строки, без дополнительного текста "
            "и разметки. Например:\n"
            "1. Создать продукт\n"
            "2. Получить список продуктов\n"
            "3. Обновить продукт"
        )

    async def expanded_flows(
        self,
        user_request: PromptAgentFirstVar,
        test_type: TestType | None = None,
    ) -> list[str]:
        """Расширяет пользовательский запрос в набор тестовых потоков."""
        expanded_flows: list[str] = []

        for idx, scenario in enumerate(user_request.scenarios, start=1):
            prompt = self._expansion_prompt(user_request, scenario, test_type)
            messages = [self.prompt_agent.system_message, HumanMessage(content=prompt)]
            result = await self.prompt_agent.model.ainvoke(messages)

            expanded_text = HEADING_PATTERN.sub('', result.content.strip())
            expanded_flows.append(expanded_text)

            self.flow_history.append({
                "flow_number": idx,
                "original_scenario": scenario,
                "expanded_scenario": expanded_text,
            })

        logger.debug(
            "flow_control_expanded test_type=%s scenarios=%s flows=%s",
            test_type,
            len(user_request.scenarios),
            len(expanded_flows),
        )
        return expanded_flows
