from enum import Enum
from typing import List
from pydantic import BaseModel, ConfigDict, Field, ValidationError

class PromptAgentFirstVar(BaseModel):
    """Структура ответа агента для формирования сценариев тестирования."""
    goal: str 
    scenarios:  List[str] = Field(default_factory=list)
    context: str 
    data: str 
    