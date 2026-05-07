from src.repositories.tests_repository import TestsRepository


class TestsService:
    def __init__(self, repository: TestsRepository):
        self.repository = repository

    async def create_test(self, user_id: int, test_name: str, test):
        return await self.repository.create(user_id, test_name, test)

    async def get_by_user(self, user_id: int):
        return await self.repository.get_by_user(user_id)

    async def get_by_id(self, test_id: str):
        return await self.repository.get(test_id)

    async def update_by_id(self, test_id: str, test: dict):
        return await self.repository.update(test_id, test)

    async def delete_by_id(self, test_id: str):
        return await self.repository.delete(test_id)