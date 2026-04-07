from src.repositories.auth_repository import AuthRepository
from src.repositories.users_repository import UsersRepository
from src.schemas.users_schemas import UpdateUserSchema, InsertUserSchema


class UsersService:
    def __init__(
            self,
            auth_repository: AuthRepository,
            users_repository: UsersRepository,
    ):
        self.auth_repository = auth_repository
        self.users_repository = users_repository

    async def get_all(self):
        return await self.users_repository.get_all()

    async def get(self, user_id: int):
        return await self.users_repository.get(user_id)

    async def get_files(self):
        ...

    async def upload_file(self):
        ...

    async def delete_file(self, user_id: int):
        ...

    async def update(self, user_id: int, user: UpdateUserSchema):
        user_insert = InsertUserSchema(
            email=user.email or None,
            username=user.username or None,
            hashed_password=None,
        )
        if hashed_password := await self.auth_repository.get_password_hash(user.password):
            user_insert.hashed_password = hashed_password
        return await self.users_repository.update(user_id, user_insert)

    async def delete(self, user_id: int):
        return await self.users_repository.delete(user_id)