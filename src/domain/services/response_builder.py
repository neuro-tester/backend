from src.application.dto.generation import GeneratedTest
from src.application.dto.tests import SavedTest


def build_test_response(created_test: SavedTest, test_content: dict, test_name: str) -> GeneratedTest:
    """
    Собирает DTO с данными созданного теста.

    Args:
        created_test: Сохраненный тест с идентификатором из хранилища.
        test_content: Структура сгенерированного e2e-теста.
        test_name: Название теста, которое нужно вернуть клиенту.

    Returns:
        DTO созданного теста для прикладного слоя.
    """
    return GeneratedTest(
        test_id=created_test.test_id,
        test_name=test_name,
        test=test_content,
    )
