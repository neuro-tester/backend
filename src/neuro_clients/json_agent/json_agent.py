import json
import pathlib
import logging

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_gigachat.chat_models import GigaChat

from src.config import config
from src.schemas.neuro_schemas.json_agent_structed import JSONAgentStructured


logger = logging.getLogger(__name__)

class JsonAgentClient:
    def __init__(self):
        self.model = GigaChat(
            model="GigaChat-2-MAX",
            credentials=config.EMB_TOKEN,
            timeout=120.0,  
            max_retries=2 
        )
        self.__build_system_message()

        self.parser = JsonOutputParser(pydantic_object=JSONAgentStructured)

    def __build_system_message(self):
        _path = pathlib.Path(__file__).parent.absolute()
        with open(str(_path.as_posix()) + "/system_message.txt", "r") as file:
            read_system_message = file.read()

        self.system_message = SystemMessage(read_system_message) 

    async def send_prompt(self, message: HumanMessage):

        prompt = ChatPromptTemplate.from_messages([
            self.system_message,
            ("human", "{question}\n\n{format_instructions}")
        ])

        chain = prompt | self.model
        response = await chain.ainvoke(
            {
                "question": message.content,
                "format_instructions": str(self.parser.get_format_instructions())
            }
        )
        try:
            parsed = self.parser.parse(response.content)
            if isinstance(parsed, list):
                return JSONAgentStructured(scenarios=parsed)
            elif isinstance(parsed, dict):
                return JSONAgentStructured.model_validate(parsed)
            else:
                raise ValueError(f"Unexpected parsed type: {type(parsed)}")
        except Exception as e:
            logger.error(f"Failed to parse JSON or validate schema: {e}")
            try:
                data = json.loads(response.content)
                if isinstance(data, list):
                    return JSONAgentStructured(scenarios=data)
                else:
                    return JSONAgentStructured.model_validate(data)
            except:
                return JSONAgentStructured(scenarios=[])