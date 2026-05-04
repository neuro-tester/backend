import pathlib
from pydoc import text
from langchain_gigachat import GigaChat
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from src.config import config


class CorrectCheckerAgent:
    def __init__(self):
        self.model = GigaChat(
            model="GigaChat-2-MAX",
            credentials=config.EMB_TOKEN,
            timeout=120.0,  
            max_retries=2 
        )
        self.__build_system_message()

    def __build_system_message(self):
        _path = pathlib.Path(__file__).parent.absolute()
        with open(str(_path.as_posix()) + "/system_message.txt", "r") as file:
            read_system_message = file.read()

        self.system_message = SystemMessage(read_system_message) 

    async def send_prompt(self, planned_message: str, generated_message: str):
        prompt = ChatPromptTemplate.from_messages(
            [
                self.system_message,
                ("human",
                    """
                    Проверь запланированные сценарии и сгенерированные тесты.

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
            "planned_message": planned_message,
            "generated_message": generated_message
        })

        return response
        