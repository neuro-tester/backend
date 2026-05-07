from typing import Any
from bson import ObjectId

from src.database.mg_connection import collection


class TestsRepository:
    @staticmethod
    async def get_by_user(user_id: int) -> list[dict[str, Any]]:
        cursor = collection.find({"user_id": user_id})
        documents = await cursor.to_list(length=None)

        for doc in documents:
            doc["_id"] = str(doc["_id"])
            doc["test_id"] = str(doc["_id"])
        return documents

    @staticmethod
    async def get(test_id: str) -> dict[str, Any] | None:
        if not ObjectId.is_valid(test_id):
            return None
        document = await collection.find_one({"_id": ObjectId(test_id)})

        if document is not None:
            document["test_id"] = str(document["_id"])
        return document

    @staticmethod
    async def create(user_id: int, test_name: str, test: dict[str, Any]) -> dict[str, Any]:
        document = {
            "user_id": user_id,
            "test_name": test_name,
            "test": test,
        }
        result = await collection.insert_one(document)
        created_document = await collection.find_one({"_id": result.inserted_id})

        if created_document is not None:
            created_document["_id"] = str(created_document["_id"])
            created_document["test_id"] = str(created_document["_id"])
        return created_document

    @staticmethod
    async def update(test_id: str, test: dict[str, Any]) -> dict[str, Any] | None:
        if not ObjectId.is_valid(test_id):
            return None

        await collection.update_one(
            {"_id": ObjectId(test_id)},
            {"$set": {"test": test}},
        )

        updated_document = await collection.find_one({"_id": ObjectId(test_id)})

        if updated_document is not None:
            updated_document["_id"] = str(updated_document["_id"])
            updated_document["test_id"] = str(updated_document["_id"])

        return updated_document

    @staticmethod
    async def delete(test_id: str) -> bool:
        if not ObjectId.is_valid(test_id):
            return False

        deleted_document = await collection.find_one({"_id": ObjectId(test_id)})
        await collection.delete_one({"_id": ObjectId(test_id)})
        return deleted_document