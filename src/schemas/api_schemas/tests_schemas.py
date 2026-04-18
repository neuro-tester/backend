from pydantic import BaseModel


class TestSchema(BaseModel):
    test_id: str
    test_name: str
    test: dict