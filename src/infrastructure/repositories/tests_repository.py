import logging
from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument

from src.application.dto.tests import CreateTestData, SavedTest
from src.application.interfaces.repositories import ITestsRepository
from src.domain.entities.tests import TestType
from src.infrastructure.database.mg_connection import collection

logger = logging.getLogger(__name__)


class TestsRepository(ITestsRepository):
    @staticmethod
    def _to_saved_test(document: dict[str, Any]) -> SavedTest:
        """
        Преобразует документ MongoDB в DTO сохраненного теста.

        Args:
            document: Документ MongoDB с полями теста.

        Returns:
            DTO сохраненного теста.
        """
        return SavedTest(
            test_id=str(document["_id"]),
            test_name=document["test_name"],
            test=document["test"],
            user_id=document.get("user_id"),
            execution_results=document.get("execution_results"),
            test_type=TestType(document.get("test_type", TestType.E2E)),
        )

    @staticmethod
    async def get_by_user(user_id: int) -> list[SavedTest]:
        """
        Возвращает тесты пользователя из MongoDB.

        Args:
            user_id: Идентификатор владельца тестов.

        Returns:
            Список сохраненных тестов пользователя.
        """
        cursor = collection.find({"user_id": user_id})
        documents = await cursor.to_list(length=None)
        logger.debug("mongo_tests_get_by_user user_id=%s count=%s", user_id, len(documents))
        return [TestsRepository._to_saved_test(document) for document in documents]

    @staticmethod
    async def get_by_user_id(user_id: int) -> list[SavedTest]:
        """
        Возвращает тесты пользователя через интерфейс репозитория.

        Args:
            user_id: Идентификатор владельца тестов.

        Returns:
            Список сохраненных тестов пользователя.
        """
        return await TestsRepository.get_by_user(user_id)

    @staticmethod
    async def get(test_id: str) -> SavedTest | None:
        """
        Возвращает сохраненный тест по идентификатору MongoDB.

        Args:
            test_id: Строковое представление ObjectId теста.

        Returns:
            Найденный сохраненный тест или None, если ObjectId некорректен либо документ отсутствует.
        """
        if not ObjectId.is_valid(test_id):
            logger.debug("mongo_test_get_invalid_id test_id=%s", test_id)
            return None
        document = await collection.find_one({"_id": ObjectId(test_id)})

        if document is not None:
            logger.debug("mongo_test_get_found test_id=%s", test_id)
            return TestsRepository._to_saved_test(document)
        logger.debug("mongo_test_get_missing test_id=%s", test_id)
        return None

    @staticmethod
    async def create(test_data: CreateTestData) -> SavedTest:
        """
        Создает сохраненный тест в MongoDB.

        Args:
            test_data: Данные пользователя, названия и тела теста.

        Returns:
            Созданный сохраненный тест.
        """
        document = {
            "user_id": test_data.user_id,
            "test_name": test_data.test_name,
            "test": test_data.test,
            "test_type": str(test_data.test_type),
        }
        result = await collection.insert_one(document)
        created_document = await collection.find_one({"_id": result.inserted_id})
        logger.debug("mongo_test_create inserted_id=%s user_id=%s", result.inserted_id, test_data.user_id)
        return TestsRepository._to_saved_test(created_document)

    # @staticmethod
    # async def update(test_id: str, test: dict[str, Any]) -> SavedTest | None:
    #     """
    #     Обновляет содержимое сохраненного теста.

    #     Args:
    #         test_id: Строковое представление ObjectId теста.
    #         test: Новая структура e2e-теста.

    #     Returns:
    #         Обновленный сохраненный тест или None, если ObjectId некорректен либо документ отсутствует.
    #     """
    #     if not ObjectId.is_valid(test_id):
    #         return None

    #     await collection.update_one(
    #         {"_id": ObjectId(test_id)},
    #         {"$set": {"test": test}},
    #     )

    #     updated_document = await collection.find_one({"_id": ObjectId(test_id)})

    #     if updated_document is not None:
    #         return TestsRepository._to_saved_test(updated_document)
    #     return None

    @staticmethod
    async def update(test_id: str, test: dict[str, Any]) -> SavedTest | None:
        """
        Обновляет содержимое сохраненного теста и удаляет устаревшие результаты выполнения.

        Args:
            test_id: Строковое представление ObjectId теста.
            test: Новая структура e2e-теста.

        Returns:
            Обновленный сохраненный тест или None, если ObjectId некорректен либо документ отсутствует.
        """
        if not ObjectId.is_valid(test_id):
            logger.debug("mongo_test_update_invalid_id test_id=%s", test_id)
            return None

        await collection.update_one(
            {"_id": ObjectId(test_id)},
            {
                "$set": {"test": test},
                "$unset": {"execution_results": ""} 
            }
        )

        updated_document = await collection.find_one({"_id": ObjectId(test_id)})
        if updated_document is not None:
            logger.debug("mongo_test_update_found test_id=%s", test_id)
            return TestsRepository._to_saved_test(updated_document)
        logger.debug("mongo_test_update_missing test_id=%s", test_id)
        return None

    @staticmethod
    async def rename(test_id: str, test_name: str) -> SavedTest | None:
        """
        Обновляет название сохраненного теста.

        Args:
            test_id: Строковое представление ObjectId теста.
            test_name: Новое название теста.

        Returns:
            Сохраненный тест с обновленным названием или None, если ObjectId некорректен либо документ отсутствует.
        """
        if not ObjectId.is_valid(test_id):
            logger.debug("mongo_test_rename_invalid_id test_id=%s", test_id)
            return None

        await collection.update_one(
            {"_id": ObjectId(test_id)},
            {"$set": {"test_name": test_name}},
        )

        updated_document = await collection.find_one({"_id": ObjectId(test_id)})

        if updated_document is not None:
            logger.debug("mongo_test_rename_found test_id=%s", test_id)
            return TestsRepository._to_saved_test(updated_document)
        logger.debug("mongo_test_rename_missing test_id=%s", test_id)
        return None

    @staticmethod
    async def delete(test_id: str) -> SavedTest | None:
        """
        Удаляет сохраненный тест и возвращает его прежнее состояние.

        Args:
            test_id: Строковое представление ObjectId теста.

        Returns:
            Удаленный сохраненный тест или None, если ObjectId некорректен либо документ отсутствует.
        """
        if not ObjectId.is_valid(test_id):
            logger.debug("mongo_test_delete_invalid_id test_id=%s", test_id)
            return None

        deleted_document = await collection.find_one({"_id": ObjectId(test_id)})
        await collection.delete_one({"_id": ObjectId(test_id)})
        if deleted_document is not None:
            logger.debug("mongo_test_delete_found test_id=%s", test_id)
            return TestsRepository._to_saved_test(deleted_document)
        logger.debug("mongo_test_delete_missing test_id=%s", test_id)
        return None
    
    @staticmethod
    async def update_execution_result(test_id: str, execution_result: dict) -> SavedTest | None:
        """Сохраняет результат выполнения теста."""
        if not ObjectId.is_valid(test_id):
            logger.debug("mongo_test_update_invalid_id test_id=%s", test_id)
            return None

        updated_document = await collection.find_one_and_update(
            {"_id": ObjectId(test_id)},
            {"$set": {"test": execution_result, "execution_results": execution_result}},
            return_document=ReturnDocument.AFTER,
        )
        if updated_document is not None:
            logger.debug("mongo_test_update_found test_id=%s", test_id)
            return TestsRepository._to_saved_test(updated_document)
        logger.debug("mongo_test_update_missing test_id=%s", test_id)
        return None
