# from typing import Any, Dict, List
# from pydantic import BaseModel, Field, field_validator, model_validator


# class QueryParamsDict(BaseModel):
#     parameter_name: str
#     parameter_value: str 


# class RequestBlock(BaseModel):
#     """Схема для описания блока с данными для вызова эндпоинта на шаге. Блок состоит из пути эндпоинта, словаря с query параметрами, словаря с заголовками, словаря с данными для тела запроса и словаря с данными для payload."""

#     path: str
#     query_params: List[QueryParamsDict]
#     headers: Dict[str, str] 
#     body: Dict[str, Any] 
# class Step(BaseModel):
#     """Схема для описания шага в тестовом сценарии. Шаг состоит из порядкового номера, цели, названия эндпоинта, HTTP метода, пути, описания входных данных, описания ожидаемого результата, блока с данными для вызова эндпоинта на этом шаге и словаря для извлечения данных из ответа эндпоинта в shared_data."""

#     step_order: int = Field(..., description="Порядковый номер шага в сценарии")
#     purpose: str = Field(..., description="Цель шага")
#     endpoint_name: str = Field(..., description="Название эндпоинта, который должен быть вызван на этом шаге")
#     method: str = Field(..., description="HTTP метод для вызова эндпоинта")
#     path: str = Field(..., description="Путь эндпоинта")
#     input_data_description: str = Field(..., description="Описание данных, которые должны быть переданы в эндпоинт на этом шаге")
#     expected_result_description: str = Field(..., description="Описание ожидаемого результата от вызова эндпоинта на этом шаге")
#     request: RequestBlock = Field(..., description="Блок с данными для вызова эндпоинта на этом шаге")
#     extract_to_shared_data: Dict[str, str] = Field(default_factory=dict, description="Словарь, где ключ - название переменной для shared_data, а значение - путь в ответе эндпоинта, откуда брать данные для этой переменной")

#     @model_validator(mode='before')
#     def build_request_from_fields(cls, values: dict) -> dict:
#         """Если нет поля request, создаём его из path и других доступных данных."""
#         if 'request' not in values or not values['request']:
#             request_data = {}
#             if 'path' in values:
#                 request_data['path'] = values['path']
#             values['request'] = request_data
#         return values

#     @field_validator('extract_to_shared_data', mode='before')
#     def convert_list_to_dict(cls, v):
#         """Если пришёл список строк, преобразуем в словарь {значение: значение}."""
#         if isinstance(v, list):
#             return {item: item for item in v}
#         return v

# class Scenario(BaseModel):
#     """Схема для описания тестового сценария. Сценарий состоит из названия, цели, описания, списка зависимостей от других сценариев, предусловий для выполнения и шагов. Каждый шаг - это словарь с ключами 'step_order', 'purpose', 'endpoint_name', 'method', 'path', 'input_data_description', 'expected_result_description', 'request' и 'extract_to_shared_data'. 'request' - это словарь с данными для вызова эндпоинта на этом шаге, а 'extract_to_shared_data' - это словарь, где ключ - название переменной для shared_data, а значение - путь в ответе эндпоинта, откуда брать данные для этой переменной."""

#     scenario_name: str = Field(..., description="Название сценария")
#     goal: str = Field(..., description="Цель сценария")
#     description: str = Field(..., description="Описание сценария")
#     depends_on: List[str] = Field(..., description="Список названий сценариев, от которых зависит данный сценарий")
#     preconditions: List[str] = Field(..., description="Список предусловий для выполнения сценария")
#     shared_data: Dict[str, Any] = Field(..., description="Словарь для хранения данных, которые могут быть использованы другими сценариями")
#     steps: List[Step]

# class TextReviewSchema(BaseModel):
#     """Схема для структурированного ответа от агента, который на вход получает текстовое описание тестового сценария, а на выходе должен возвращать список сценариев в формате JSON. Каждый сценарий - это словарь с ключами 'name' и 'steps'. 'steps' - это список шагов, каждый шаг - словарь с ключами 'action' и 'expected_result'."""

#     scenarios: List[Scenario] = Field(..., description="Список сценариев, каждый сценарий - словарь с ключами 'name' и 'steps'. 'steps' - список шагов, каждый шаг - словарь с ключами 'action' и 'expected_result'")

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator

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

    @field_validator('extract_to_shared_data', mode='before')
    def convert_list_to_dict(cls, v):
        if isinstance(v, list):
            return {item: item for item in v}
        return v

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