from typing import Literal

from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from src.infrastructure.neuro_clients.system_messages import load_system_message
from src.application.interfaces.llm import IAgentChatModelFactory
from src.application.prompts.profiles import checker_brief
from src.domain.entities.tests import TestType
from src.infrastructure.neuro_clients.agent_chat_model_factory import create_agent_chat_model_factory
from src.infrastructure.neuro_clients.ollama_generate_chat_model import OllamaGenerateChatModel


class ReviewIssue(BaseModel):
    type: Literal["missing_step", "extra_step", "logic_error", "data_error", "rule_violation", "coverage_gap"]
    scenario_index: int
    step_index: int | None
    description: str = Field(max_length=160)
    planned_reference: str = Field(max_length=100)
    generated_reference: str = Field(max_length=100)


class ReviewResult(BaseModel):
    status: Literal["ok", "issues_found"]
    issues: list[ReviewIssue] = Field(max_length=3)
    summary: str = Field(max_length=160)


class CorrectCheckerAgent:
    def __init__(self, model_factory: IAgentChatModelFactory | None = None):
        model = (model_factory or create_agent_chat_model_factory()).create()
        self._local_model = isinstance(model, OllamaGenerateChatModel)
        if self._local_model:
            review_model = model.model_copy(update={"max_tokens": min(model.max_tokens or 768, 768)})
            self.model = review_model.bind(format=ReviewResult.model_json_schema())
            self.system_message = SystemMessage(
                "Compare the generated test with the original request and the plan. "
                "Only report explicit contradictions about methods, paths, statuses, required inputs or dependencies. "
                "A deliberately expected HTTP error is a valid negative test. Follow explicit user constraints "
                "when a suggested step conflicts with them. Do not require extra operations. "
                "Keep each issue and reference brief. "
                'If the requested check is present and the steps match, return {"status":"ok","issues":[],'
                '"summary":"Matches the planned check"}. Return only a JSON object.'
            )
        else:
            self.model = model
            self.system_message = load_system_message(__file__)


    async def send_prompt(
        self,
        planned_message: str,
        generated_message: str,
        test_type: TestType | None = None,
    ):
        """Отправляет промт в LLM-агента и возвращает структурированный ответ в
        виде оценки соответствия между запланированными сценариями и сгенерированными тестами."""
        prompt = ChatPromptTemplate.from_messages(
            [
                self.system_message,
                ("human",
                 """
                 Проверь запланированные сценарии и сгенерированные тесты.

                 {type_brief}

                 Запланированные сценарии:
                 {planned_message}

                 Сгенерированные тесты:
                 {generated_message}

                 Найди расхождения, пропущенные шаги, ошибки.
                 """
                 )
            ]
        )

        chain = prompt | self.model

        response = await chain.ainvoke({
            "type_brief": "" if self._local_model else checker_brief(test_type),
            "planned_message": planned_message,
            "generated_message": generated_message
        })

        return response
