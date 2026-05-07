from pydantic import BaseModel

from src.application.dto.neuro import JSONAgentStructured


class PromptSchema(BaseModel):
    text: str


class JSONAgentData(BaseModel):
    test_id: str
    test_name: str
    test: JSONAgentStructured


class JSONAgentResponse(BaseModel):
    success: bool
    data: JSONAgentData
