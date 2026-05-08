import pathlib

from langchain_core.messages import HumanMessage, SystemMessage

from src.application.dto.neuro import PromptAgentFirstVar
from src.config import config
from src.infrastructure.neuro_clients.gigachat_factory import create_gigachat


class PromptAgentClient:
    def __init__(self):
        self.model = create_gigachat(
            model="GigaChat-2-MAX",
            credentials=config.EMB_TOKEN,
            temperature=0.7,
            timeout=120.0,
            max_retries=2
        )
        self.__build_system_message()
        self.variations = {
            "flow_selection": "это режим работы, когда ты получаешь запрос от пользователя и придумываешь подходящие сценарии.",
            "flow_expansion": "это режим работы, когда ты получаешь запрос с одним сценарием и расширяешь его, добавляя ему полноту и описывая все возможные шаги"
        }

    def __build_system_message(self):
        """Формирует системное сообщение для LLM-агента."""
        _path = pathlib.Path(__file__).parent.absolute()
        with open(str(_path.as_posix()) + "/system_message.txt", "r") as file:
            read_system_message = file.read()
        self.system_message = SystemMessage(read_system_message)

    async def send_prompt(self, message: HumanMessage):
        """Отправляет prompt в LLM-клиент и возвращает структурированный ответ в виде сгенерированных сценариев"""
        messages = [self.system_message, message]
        structed_model = self.model.with_structured_output(PromptAgentFirstVar)
        result = await structed_model.ainvoke(messages)
        return result
