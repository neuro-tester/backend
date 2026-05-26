from typing import Any

from pydantic import BaseModel

from src.application.dto.tests import SavedTest


class TestSchema(BaseModel):
    test_id: str
    test_name: str
    test: dict
    execution_results: dict | None = None

    @classmethod
    def from_dto(cls, test: SavedTest) -> "TestSchema":
        """Преобразует DTO прикладного слоя в API-схему."""
        return cls(
            test_id=test.test_id,
            test_name=test.test_name,
            test=test.test,
            execution_results=test.execution_results,
        )


class RenameTestSchema(BaseModel):
    test_name: str


class UpdateTestSchema(BaseModel):
    test: dict[str, Any]
