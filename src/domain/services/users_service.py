import logging
import uuid
from pathlib import PurePath

from src.application.dto.files import UploadFileCommand, UserFiles
from src.application.dto.users import UpdateUserCommand, UserUpdateData
from src.config import config
from src.infrastructure.neuro_clients.gigachat_factory import create_gigachat
from src.infrastructure.repositories.auth_repository import AuthRepository
from src.infrastructure.repositories.files_repository import FilesRepository
from src.infrastructure.repositories.s3_repository import S3Repository
from src.infrastructure.repositories.users_repository import UsersRepository

logger = logging.getLogger(__name__)


class UsersService:
    """Сервис управления пользователями и их файлами."""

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
        """
        Возвращает всех пользователей.

        Returns:
            Список публичных DTO пользователей.
        """
        return await self.users_repository.get_all()

    async def get(self, user_id: int):
        """
        Возвращает пользователя по идентификатору.

        Args:
            user_id: Идентификатор пользователя.

        Returns:
            Публичные данные пользователя или None, если он не найден.
        """
        return await self.users_repository.get(user_id)

    async def get_files(self, user_id: int):
        """
        Возвращает метаданные файлов пользователя.

        Args:
            user_id: Идентификатор пользователя.

        Returns:
            DTO со списком файлов пользователя.
        """
        files_list = await self.files_repository.get_files_by_user(user_id)
        return UserFiles(user_id=user_id, files=files_list)

    async def get_files_raws(self, user_id: int):
        """
        Возвращает бинарное содержимое файлов пользователя из S3.

        Args:
            user_id: Идентификатор пользователя.

        Returns:
            Список байтовых представлений файлов пользователя.
        """
        raws_list = []
        files_list = await self.files_repository.get_files_by_user(user_id)
        for file in files_list:
            file_key = file.file_key
            logger.debug("user_file_raw_fetch file_key=%s", file_key)
            raws_list.append(await self.s3_repository.get_file(file_key))
        logger.info("user_file_raws_loaded user_id=%s files_count=%s", user_id, len(raws_list))
        return raws_list

    async def upload_file(self, command: UploadFileCommand):
        """
        Загружает файл пользователя в S3 и регистрирует его для LLM-контекста.

        Args:
            command: Команда с пользователем, именем файла, содержимым и MIME-типом.

        Returns:
            Метаданные сохраненного файла.
        """
        file_key = self._create_file_key(command.filename)
        file_info = await self.s3_repository.upload_file(
            command.content,
            file_key,
            content_type=command.content_type,
            size=command.size,
        )
        model = create_gigachat(
            model="GigaChat-2-MAX",
            credentials=config.EMB_TOKEN,
            allow_any_tool_choice_fallback=True
        )
        command.content.seek(0)
        uploaded_file = model.upload_file((command.filename, command.content))
        giga_file_id = uploaded_file.id_
        return await self.files_repository.save_file(
            command.user_id,
            command.filename,
            file_key,
            file_info.get("strict_url"),
            giga_file_id,
        )

    async def delete_file(self, file_key: str):
        """
        Удаляет файл из S3 и очищает его метаданные.

        Args:
            file_key: Ключ файла в объектном хранилище.

        Returns:
            Метаданные удаленного файла или None, если запись не найдена.
        """
        await self.s3_repository.delete_file_from_s3(file_key)
        return await self.files_repository.delete_file(file_key)

    @staticmethod
    def _create_file_key(filename: str) -> str:
        suffix = PurePath(filename).suffix
        return f"{uuid.uuid4().hex}{suffix}"

    async def update(self, command: UpdateUserCommand):
        """
        Обновляет данные пользователя и хэширует новый пароль при его наличии.

        Args:
            command: Команда с идентификатором пользователя и обновляемыми полями.

        Returns:
            Актуальные публичные данные пользователя или None, если он не найден.
        """
        user_update = UserUpdateData(
            email=command.email or None,
            username=command.username or None,
            hashed_password=None,
        )
        if command.password:
            hashed_password = await self.auth_repository.get_password_hash(command.password)
            user_update = UserUpdateData(
                email=user_update.email,
                username=user_update.username,
                hashed_password=hashed_password,
            )
        return await self.users_repository.update(command.user_id, user_update)

    async def delete(self, user_id: int):
        """
        Удаляет пользователя по идентификатору.

        Args:
            user_id: Идентификатор пользователя.

        Returns:
            Публичные данные удаленного пользователя или None, если он не найден.
        """
        return await self.users_repository.delete(user_id)
