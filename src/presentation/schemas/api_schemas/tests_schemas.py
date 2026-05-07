from pydantic import BaseModel

from src.application.dto.tests import SavedTest


class TestSchema(BaseModel):
    test_id: str
    test_name: str
    test: dict

    @classmethod
    def from_dto(cls, test: SavedTest) -> "TestSchema":
        return cls(
            test_id=test.test_id,
            test_name=test.test_name,
            test=test.test,
        )
