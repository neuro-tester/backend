import json
import logging
from json import JSONDecodeError

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.infrastructure.neuro_clients.system_messages import load_system_message
from src.application.interfaces.llm import IAgentChatModelFactory
from src.application.dto.neuro import JSONAgentStructured
from src.application.prompts.profiles import json_brief
from src.domain.entities.tests import TestType
from src.infrastructure.neuro_clients.agent_chat_model_factory import create_agent_chat_model_factory
from src.infrastructure.neuro_clients.ollama_generate_chat_model import OllamaGenerateChatModel

logger = logging.getLogger(__name__)


class TruncatedJsonResponseError(ValueError):
    """Raised when LLM output looks like an unfinished JSON document."""


class JsonAgentClient:
    def __init__(self, model_factory: IAgentChatModelFactory | None = None):
        model = (model_factory or create_agent_chat_model_factory()).create()
        if isinstance(model, OllamaGenerateChatModel):
            self.model = model.bind(format=JSONAgentStructured.model_json_schema())
            self.system_message = SystemMessage(
                "Преобразуй план API-теста в JSON по схеме. Явные ограничения исходного задания имеют приоритет. "
                "Копируй method, path и expected_status_code дословно, сохраняя порядок и число шагов. "
                "Путь / является отдельным допустимым путём. Не подменяй путь, даже если план предлагает другой. "
                "Нумеруй step_order с 1. Статус запиши строкой. Если входных данных нет, "
                "используй пустые объекты query_params, headers и body. Для ещё не выполненного шага поставь response=null. "
                "Возвращай только JSON."
            )
        else:
            self.model = model
            self.system_message = load_system_message(__file__)

        self.parser = JsonOutputParser(pydantic_object=JSONAgentStructured)


    async def send_prompt(self, message: HumanMessage, test_type: TestType | None = None):
        """Отправляет промт в LLM-агента и возвращает структурированный ответ в виде JSON-тестов, соответствующий схеме JSONAgentStructured."""
        logger.debug(
            "json_agent_started prompt_length=%s test_type=%s",
            len(message.content),
            test_type,
        )

        prompt = ChatPromptTemplate.from_messages([
            self.system_message,
            ("human", "{type_brief}\n\n{question}\n\n{format_instructions}")
        ])

        chain = prompt | self.model
        response = await chain.ainvoke(
            {
                "type_brief": json_brief(test_type),
                "question": message.content,
                "format_instructions": str(self.parser.get_format_instructions())
            }
        )
        logger.debug("json_agent_raw_response_received length=%s", len(response.content))
        parsed = await self._parse_or_repair_response(response.content, message.content)
        logger.debug("json_agent_completed scenarios=%s", len(parsed.scenarios))
        return parsed

    @staticmethod
    def _strip_markdown_fence(content: str) -> str:
        text = content.strip()
        if text.startswith("```json"):
            return text.split("```json", 1)[1].split("```", 1)[0].strip()
        if text.startswith("```"):
            return text.split("```", 1)[1].split("```", 1)[0].strip()
        return text

    @classmethod
    def _extract_json_candidate(cls, content: str) -> str:
        text = cls._strip_markdown_fence(content)
        starts = [index for index in (text.find("["), text.find("{")) if index >= 0]
        if not starts:
            raise ValueError("JSON response does not contain '[' or '{'")

        start = min(starts)
        opening = text[start]
        closing = "]" if opening == "[" else "}"
        stack = [closing]
        in_string = False
        escaped = False

        for index in range(start + 1, len(text)):
            char = text[index]
            if escaped:
                escaped = False
                continue
            if char == "\\":
                escaped = True
                continue
            if char == '"':
                in_string = not in_string
                continue
            if in_string:
                continue

            if char == "{":
                stack.append("}")
            elif char == "[":
                stack.append("]")
            elif char in ("}", "]"):
                if not stack or char != stack[-1]:
                    raise ValueError(f"Unexpected JSON closing bracket '{char}' at char {index}")
                stack.pop()
                if not stack:
                    return text[start:index + 1]

        raise TruncatedJsonResponseError("JSON response looks truncated before closing all brackets")

    @classmethod
    def _loads_json_agent_content(cls, content: str) -> object:
        candidate = cls._extract_json_candidate(content)
        logger.debug("json_agent_candidate_extracted length=%s", len(candidate))
        try:
            return json.loads(candidate)
        except JSONDecodeError as error:
            tail_window = max(0, len(candidate) - 2000)
            if error.pos >= tail_window and (
                "Unterminated string" in error.msg
                or "Expecting value" in error.msg
                or "Expecting ',' delimiter" in error.msg
            ):
                raise TruncatedJsonResponseError(str(error)) from error
            raise

    def _parse_json_agent_content(self, content: str) -> JSONAgentStructured:
        try:
            parsed = self.parser.parse(content)
            if isinstance(parsed, list):
                return JSONAgentStructured(scenarios=parsed)
            elif isinstance(parsed, dict):
                return JSONAgentStructured.model_validate(parsed)
            else:
                raise ValueError(f"Unexpected parsed type: {type(parsed)}")
        except Exception:
            data = self._loads_json_agent_content(content)
            if isinstance(data, list):
                return JSONAgentStructured(scenarios=data)
            return JSONAgentStructured.model_validate(data)

    async def _parse_or_repair_response(self, content: str, original_question: str) -> JSONAgentStructured:
        try:
            return self._parse_json_agent_content(content)
        except TruncatedJsonResponseError as error:
            logger.warning(
                "JSON-agent response looks truncated, retrying with compact output instructions: %s",
                error,
            )
            return await self._retry_compact_generation(original_question)
        except Exception as error:
            logger.warning("Failed to parse JSON-agent response, trying repair: %s", error)

        repair_prompt = ChatPromptTemplate.from_messages([
            self.system_message,
            (
                "human",
                "Исправь только формат и структурные ошибки JSON. Не меняй смысл, порядок сценариев, method/path и данные.\n"
                "Верни только валидный JSON, соответствующий format_instructions.\n\n"
                "Исходный сценарий:\n{question}\n\n"
                "Невалидный ответ JSON-агента:\n{invalid_response}\n\n"
                "Ошибка парсинга/валидации:\n{parse_error}\n\n"
                "{format_instructions}"
            )
        ])
        chain = repair_prompt | self.model
        try:
            repaired_response = await chain.ainvoke(
                {
                    "question": original_question,
                    "invalid_response": content[:12000],
                    "parse_error": "Первый ответ не прошел JSON parsing или Pydantic validation",
                    "format_instructions": str(self.parser.get_format_instructions()),
                }
            )
            logger.debug("json_agent_repair_response_received length=%s", len(repaired_response.content))
            return self._parse_json_agent_content(repaired_response.content)
        except Exception as repair_error:
            logger.error("Failed to repair JSON-agent response: %s", repair_error)
            return JSONAgentStructured(scenarios=[])

    async def _retry_compact_generation(self, original_question: str) -> JSONAgentStructured:
        compact_prompt = ChatPromptTemplate.from_messages([
            self.system_message,
            (
                "human",
                "Предыдущий ответ был обрезан до завершения JSON. Сгенерируй ответ заново, но компактнее.\n"
                "Сохрани все сценарии, step_order, method, path, request, expected_status_code и extract_to_shared_data.\n"
                "Сократи только длинные текстовые описания purpose/input_data_description/expected_result_description.\n"
                "Верни только полный валидный JSON без markdown.\n\n"
                "Исходный сценарий:\n{question}\n\n"
                "{format_instructions}"
            )
        ])
        chain = compact_prompt | self.model
        try:
            compact_response = await chain.ainvoke(
                {
                    "question": original_question,
                    "format_instructions": str(self.parser.get_format_instructions()),
                }
            )
            logger.debug("json_agent_compact_response_received length=%s", len(compact_response.content))
            return self._parse_json_agent_content(compact_response.content)
        except Exception as retry_error:
            logger.error("Failed to regenerate compact JSON-agent response: %s", retry_error)
            return JSONAgentStructured(scenarios=[])
