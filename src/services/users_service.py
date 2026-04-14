import logging

from langchain_gigachat import GigaChat

from src.repositories.auth_repository import AuthRepository
from src.repositories.files_repository import FilesRepository
from src.repositories.s3_repository import S3Repository
from src.repositories.users_repository import UsersRepository
from src.schemas.api_schemas.users_schemas import UpdateUserSchema, InsertUserSchema, UserFilesSchema
from src.config import config

logger = logging.getLogger(__name__)


class UsersService:
    def __init__(
            self,
            auth_repository: AuthRepository,
            users_repository: UsersRepository,
            files_repository: FilesRepository,
            s3_repository: S3Repository,
    ):
        self.auth_repository = auth_repository
        self.users_repository = users_repository
        self.files_repository = files_repository
        self.s3_repository = s3_repository

    async def get_all(self):
        return await self.users_repository.get_all()

    async def get(self, user_id: int):
        return await self.users_repository.get(user_id)

    async def get_files(self, user_id: int):
        files_list = await self.files_repository.get_files_by_user(user_id)
        return {"user_id": user_id, "files": files_list}

    async def get_files_raws(self, user_id: int):
        raws_list = []
        files_list = await self.files_repository.get_files_by_user(user_id)
        for file in files_list:
            file_key = file.filename
            logger.info(f"FOUND FILE_KEY: {file_key}")
            raws_list.append(await self.s3_repository.get_file(file_key))
        logger.info(f"FOUND RAWS: {raws_list}")
        return raws_list


    async def upload_file(self, user_id: int, file, file_name):
        file_info = await self.s3_repository.upload_file(file, file_name)
        model = GigaChat(
            model="GigaChat-2-MAX",
            credentials=config.EMB_TOKEN,
            allow_any_tool_choice_fallback=True
        )
        uploaded_file = model.upload_file(("spec.json", file.file))
        giga_file_id = uploaded_file.id_
        return await self.files_repository.save_file(user_id, file_name, file_info.get("strict_url"), giga_file_id)

    async def delete_file(self, file_key: str):
        await self.s3_repository.delete_file_from_s3(file_key)
        return await self.files_repository.delete_file(file_key)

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