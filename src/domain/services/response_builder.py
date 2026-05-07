from src.application.dto.generation import GeneratedTest
from src.application.dto.tests import SavedTest


def build_test_response(created_test: SavedTest, test_content: dict, test_name: str) -> GeneratedTest:
    """Собирает DTO с данными созданного теста."""
    return GeneratedTest(
        test_id=created_test.test_id,
        test_name=test_name,
        test=test_content,
    )
