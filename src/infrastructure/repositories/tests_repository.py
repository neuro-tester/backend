from typing import Any

from bson import ObjectId

from src.application.dto.tests import CreateTestData, SavedTest
from src.application.interfaces.repositories import ITestsRepository
from src.infrastructure.database.mg_connection import collection


class TestsRepository(ITestsRepository):
    @staticmethod
    def _to_saved_test(document: dict[str, Any]) -> SavedTest:
        return SavedTest(
            test_id=str(document["_id"]),
            test_name=document["test_name"],
            test=document["test"],
            user_id=document.get("user_id"),
        )

    @staticmethod
    async def get_by_user(user_id: int) -> list[SavedTest]:
        cursor = collection.find({"user_id": user_id})
        documents = await cursor.to_list(length=None)
        return [TestsRepository._to_saved_test(document) for document in documents]

    @staticmethod
    async def get_by_user_id(user_id: int) -> list[SavedTest]:
        return await TestsRepository.get_by_user(user_id)

    @staticmethod
    async def get(test_id: str) -> SavedTest | None:
        if not ObjectId.is_valid(test_id):
            return None
        document = await collection.find_one({"_id": ObjectId(test_id)})

        if document is not None:
            return TestsRepository._to_saved_test(document)
        return None

    @staticmethod
    async def create(test_data: CreateTestData) -> SavedTest:
        document = {
            "user_id": test_data.user_id,
            "test_name": test_data.test_name,
            "test": test_data.test,
        }
        result = await collection.insert_one(document)
        created_document = await collection.find_one({"_id": result.inserted_id})
        return TestsRepository._to_saved_test(created_document)

    @staticmethod
    async def update(test_id: str, test: dict[str, Any]) -> SavedTest | None:
        if not ObjectId.is_valid(test_id):
            return None

        await collection.update_one(
            {"_id": ObjectId(test_id)},
            {"$set": {"test": test}},
        )

        updated_document = await collection.find_one({"_id": ObjectId(test_id)})

        if updated_document is not None:
            return TestsRepository._to_saved_test(updated_document)
        return None

    @staticmethod
    async def delete(test_id: str) -> SavedTest | None:
        if not ObjectId.is_valid(test_id):
            return None

        deleted_document = await collection.find_one({"_id": ObjectId(test_id)})
        await collection.delete_one({"_id": ObjectId(test_id)})
        if deleted_document is not None:
            return TestsRepository._to_saved_test(deleted_document)
        return None
