from typing import Any, Dict, List

from pydantic import AliasChoices, BaseModel, Field, field_validator


class PromptAgentFirstVar(BaseModel):
    """Структура ответа агента для формирования сценариев тестирования."""

    goal: str
    scenarios: List[str] = Field(default_factory=list)
    context: str
    data: str


class QueryParamsDict(BaseModel):
    parameter_name: str = Field(default="")
    parameter_value: str = Field(default="")


class RequestBlock(BaseModel):
    query_params: Dict[str, Any] = Field(default_factory=dict)
    headers: Dict[str, Any] = Field(default_factory=dict)
    body: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("query_params", "headers", "body", mode="before")
    def normalize_empty_request_mapping(cls, value):
        """Принимает пустые list/null от LLM как пустой объект запроса."""
        if value is None or value == []:
            return {}
        return value


class Step(BaseModel):
    step_order: int
    purpose: str
    endpoint_name: str
    method: str
    path: str
    input_data_description: str
    expected_result_description: str
    response: Any
    request: RequestBlock = Field(default_factory=RequestBlock)
    expected_status_code: str = Field(validation_alias=AliasChoices("expected_status_code", "status_code"))
    response_status_code: int | None = None
    extract_to_shared_data: Dict[str, str] = Field(default_factory=dict)

    @field_validator("expected_status_code", mode="before")
    @classmethod
    def normalize_expected_status_code(cls, value):
        if type(value) is int and 100 <= value <= 599:
            return str(value)
        return value

    @field_validator("extract_to_shared_data", mode="before")
    def convert_list_to_dict(cls, value):
        """Нормализует список извлекаемых полей в словарь shared-data."""
        if isinstance(value, list):
            return {item: item for item in value}
        return value


class Scenario(BaseModel):
    scenario_name: str
    goal: str
    description: str
    depends_on: List[str] = Field(default_factory=list)
    preconditions: List[str] = Field(default_factory=list)
    shared_data: Dict[str, Any] = Field(default_factory=dict)
    steps: List[Step]


class JSONAgentStructured(BaseModel):
    scenarios: List[Scenario]
