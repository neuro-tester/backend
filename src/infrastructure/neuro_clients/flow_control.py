import re

from langchain_core.messages import HumanMessage

from src.application.dto.neuro import PromptAgentFirstVar


class FlowControl:
    def __init__(self, prompt_agent):
        self.prompt_agent = prompt_agent
        self.current_flow = None
        self.flow_history = []

    async def expanded_flows(self, user_request: PromptAgentFirstVar):
        """Расширяет пользовательский запрос в набор тестовых потоков."""
        expanded_flows = []

        for idx, scenario in enumerate(user_request.scenarios, start=1):
            prompt = (
                f"{self.prompt_agent.variations['flow_expansion']}\n\n"
                f"Цель: {user_request.goal}\n"
                f"Сценарий: {scenario}\n"
                f"Контекст: {user_request.context}\n"
                f"Данные: {user_request.data}\n\n"
                "Раскрой сценарий полно: подготовка данных, основное действие, проверки результата, негативные/пограничные действия, если они относятся к этому сценарию.\n"
                "Выведи только список шагов, каждый с новой строки, без дополнительного текста и разметки. Например:\n"
                "1. Создать продукт\n"
                "2. Получить список продуктов\n"
                "3. Обновить продукт"
            )
            human_message = HumanMessage(content=prompt)
            messages = [self.prompt_agent.system_message, human_message]
            result = await self.prompt_agent.model.ainvoke(messages)

            expanded_text = result.content.strip()
            expanded_text = re.sub(r'#+\s*.*?\n', '', expanded_text)
            expanded_flows.append((expanded_text))

            self.flow_history.append({
                "flow_number": idx,
                "original_scenario": scenario,
                "expanded_scenario": expanded_text
            })

        return expanded_flows
