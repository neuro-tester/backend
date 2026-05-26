import json
import logging

from src.application.dto.checker import TestAnalysis
from src.infrastructure.neuro_clients.result_checker.result_checker import ResultCheckerAgentClient
from src.application.interfaces.agents import IResultCheckerAgentService
from langchain_core.messages import HumanMessage


class ResultCheckerAgentService(IResultCheckerAgentService):
    def __init__(self, agent_client: ResultCheckerAgentClient):
        self.agent = agent_client

    async def analyze(
            self,
            extended_spec: str,
            scenarios_json: dict,
            execution_results: dict,
            file_ids: list[str] | None = None,
    ) -> TestAnalysis:
        
        question = f"""Расширенное ТЗ:
    {extended_spec}

    Файл спецификации API прикреплен к сообщению через GigaChat attachments.
    Используй его как основной источник правды по endpoint, method, request/response schema и статус-кодам.

    Сгенерированные сценарии:
    {json.dumps(scenarios_json, ensure_ascii=False, indent=2)}

    Результаты выполнения тестов:
    {json.dumps(execution_results, ensure_ascii=False, indent=2)}
    """

        try:
            logging.info("[Checker] Отправка запроса на анализ, attachments=%s", len(file_ids or []))

            raw_response = await self.agent.send_prompt(
                HumanMessage(
                    content=question,
                    additional_kwargs={"attachments": file_ids or []},
                )
            )
            
            logging.info(f"[Checker] Raw ответ получен (длина: {len(raw_response)} символов)")

            raw_response = raw_response.strip()
            if raw_response.startswith("```json"):
                raw_response = raw_response.split("```json")[1].split("```")[0]
            elif raw_response.startswith("```"):
                raw_response = raw_response.split("```")[1]

            parsed = json.loads(raw_response)

            analysis = TestAnalysis.model_validate(parsed)
            
            logging.info(f"[Checker] ✅ Анализ успешно выполнен")
            logging.info(f"   Success Rate : {analysis.overall_success_rate:.1%}")
            logging.info(f"   Classification: {analysis.error_classification}")
            logging.info(f"   Regeneration needed: {analysis.regeneration_needed}")

            if analysis.regeneration_prompt:
                logging.info(f"   Regeneration prompt length: {len(analysis.regeneration_prompt)}")

            return analysis

        except json.JSONDecodeError as e:
            logging.error(f"[Checker] JSON Decode Error: {e}")
            logging.error(f"Raw response was: {raw_response[:500]}...")
        except Exception as e:
            logging.error(f"[Checker] Validation or other error: {e}", exc_info=True)

        logging.warning("[Checker] Используем fallback-анализ")
        return TestAnalysis(
            overall_success_rate=0.0,
            passed_count=0,
            failed_count=0,
            total_scenarios=0,
            error_classification="UNKNOWN",
            summary="Не удалось корректно распарсить ответ от LLM",
            detailed_analysis="Модель вернула некорректный JSON",
            failed_scenarios=[],
            is_generation_problem=True,
            regeneration_needed=True,
            regeneration_prompt="Исправь сценарии: заполни все обязательные поля в POST/PUT запросах, используй корректные значения и плейсхолдеры.",
            possible_root_causes=["Ошибка формата ответа LLM"],
            recommendations=["Улучшить system prompt чекера"],
            confidence=0.3
        )
