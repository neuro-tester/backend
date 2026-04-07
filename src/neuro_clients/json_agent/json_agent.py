import pathlib
from typing import Any, Dict, List

from langchain_gigachat.chat_models import GigaChat
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy

from src.config import config

class RequestBlock(BaseModel):
    """Схема для описания блока с данными для вызова эндпоинта на шаге. Блок состоит из пути эндпоинта, словаря с query параметрами, словаря с заголовками, словаря с данными для тела запроса и словаря с данными для payload."""

    path: str = Field(..., description="Путь эндпоинта для вызова на этом шаге")
    query_params: Dict[str, Any] = Field(default_factory=dict, description="Словарь с query параметрами для вызова эндпоинта на этом шаге")
    headers: Dict[str, str] = Field(default_factory=dict, description="Словарь с заголовками для вызова эндпоинта на этом шаге")
    body: Dict[str, Any] = Field(default_factory=dict, description="Словарь с данными для тела запроса при вызове эндпоинта на этом шаге")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Словарь с данными для payload при вызове эндпоинта на этом шаге")

class Step(BaseModel):
    """Схема для описания шага в тестовом сценарии. Шаг состоит из порядкового номера, цели, названия эндпоинта, HTTP метода, пути, описания входных данных, описания ожидаемого результата, блока с данными для вызова эндпоинта на этом шаге и словаря для извлечения данных из ответа эндпоинта в shared_data."""

    step_order: int = Field(..., description="Порядковый номер шага в сценарии")
    purpose: str = Field(..., description="Цель шага")
    endpoint_name: str = Field(..., description="Название эндпоинта, который должен быть вызван на этом шаге")
    method: str = Field(..., description="HTTP метод для вызова эндпоинта")
    path: str = Field(..., description="Путь эндпоинта")
    input_data_description: str = Field(..., description="Описание данных, которые должны быть переданы в эндпоинт на этом шаге")
    expected_result_description: str = Field(..., description="Описание ожидаемого результата от вызова эндпоинта на этом шаге")
    request: RequestBlock = Field(..., description="Блок с данными для вызова эндпоинта на этом шаге")
    extract_to_shared_data: Dict[str, str] = Field(default_factory=dict, description="Словарь, где ключ - название переменной для shared_data, а значение - путь в ответе эндпоинта, откуда брать данные для этой переменной")

class Scenario(BaseModel):
    """Схема для описания тестового сценария. Сценарий состоит из названия, цели, описания, списка зависимостей от других сценариев, предусловий для выполнения и шагов. Каждый шаг - это словарь с ключами 'step_order', 'purpose', 'endpoint_name', 'method', 'path', 'input_data_description', 'expected_result_description', 'request' и 'extract_to_shared_data'. 'request' - это словарь с данными для вызова эндпоинта на этом шаге, а 'extract_to_shared_data' - это словарь, где ключ - название переменной для shared_data, а значение - путь в ответе эндпоинта, откуда брать данные для этой переменной."""

    scenario_name: str = Field(..., description="Название сценария")
    goal: str = Field(..., description="Цель сценария")
    description: str = Field(..., description="Описание сценария")
    depends_on: List[str] = Field(default_factory=list, description="Список названий сценариев, от которых зависит данный сценарий")
    preconditions: List[str] = Field(default_factory=list, description="Список предусловий для выполнения сценария")
    shared_data: Dict[str, Any] = Field(default_factory=dict, description="Словарь для хранения данных, которые могут быть использованы другими сценариями")
    steps: List[Step]

class Text_Review_Schema(BaseModel):
    """Схема для структурированного ответа от агента, который на вход получает текстовое описание тестового сценария, а на выходе должен возвращать список сценариев в формате JSON. Каждый сценарий - это словарь с ключами 'name' и 'steps'. 'steps' - это список шагов, каждый шаг - словарь с ключами 'action' и 'expected_result'."""

    scenatios: List[Scenario]= Field("Список сценариев, каждый сценарий - словарь с ключами 'name' и 'steps'. 'steps' - список шагов, каждый шаг - словарь с ключами 'action' и 'expected_result'")

class JsonAgentClient:
    def __init__(self):
        self.model = GigaChat(
            model="GigaChat-2",
            credentials=config.GIGA_TOKEN,
            allow_any_tool_choice_fallback=True
        )
        self.__build_system_message()
        self.init_agent()

    def __build_system_message(self):
        _path = pathlib.Path(__file__).parent.absolute()
        with open(str(_path.as_posix()) + "/system_message.txt", "r") as file:
            read_system_message = file.read()
        self.system_message = SystemMessage(read_system_message) 

    def init_agent(self):
        self.agent = create_agent(
            model=self.model,
            tools=[],
            response_format=ToolStrategy(Text_Review_Schema)
        )

    async def send_prompt(self, message: HumanMessage):
        result = await self.agent.ainvoke({
            "messages": [
                {"role": "system", "content": self.system_message.content},
                {"role": "user", "content": message.content}
            ]
        })
        return result["structured_response"]