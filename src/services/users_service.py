from src.repositories.auth_repository import AuthRepository
from src.repositories.s3_repository import S3Repository
from src.repositories.users_repository import UsersRepository
from src.schemas.api_schemas.users_schemas import UpdateUserSchema, InsertUserSchema


class UsersService:
    def __init__(
            self,
            auth_repository: AuthRepository,
            users_repository: UsersRepository,
            files_repository: S3Repository
    ):
        self.auth_repository = auth_repository
        self.users_repository = users_repository
        self.files_repository = files_repository

    async def get_all(self):
        return await self.users_repository.get_all()

    async def get(self, user_id: int):
        return await self.users_repository.get(user_id)

    async def get_files(self, file_key: str):
        return await self.files_repository.get_file(file_key)

    async def upload_file(self, file, file_name, file_ext):
        return await self.files_repository.upload_file(file, file_name, file_ext)

    async def delete_file(self, user_id: int, file_key: str):
        return await self.files_repository.delete_file_from_s3(file_key)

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