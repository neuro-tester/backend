from typing import Any, Dict, List

from pydantic import BaseModel, Field, field_validator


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
    path: str = Field(default="")
    query_params: Dict[str, Any] = Field(default_factory=dict)
    headers: Dict[str, Any] = Field(default_factory=dict)
    body: Dict[str, Any] = Field(default_factory=dict)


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
    status_code: str
    extract_to_shared_data: Dict[str, str] = Field(default_factory=dict)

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
