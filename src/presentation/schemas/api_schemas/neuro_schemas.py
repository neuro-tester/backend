from pydantic import BaseModel, Field, field_validator

from src.application.dto.neuro import JSONAgentStructured


class PromptSchema(BaseModel):
    text: str = Field(min_length=1, max_length=20000)

    @field_validator("text", mode="before")
    @classmethod
    def strip_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class JSONAgentData(BaseModel):
    test_id: str
    test_name: str
    test: JSONAgentStructured


class JSONAgentResponse(BaseModel):
    success: bool
    data: JSONAgentData
