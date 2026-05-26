import logging
import uuid
from pathlib import PurePath

from src.application.common.exceptions import NotFoundError, PermissionDeniedError
from src.application.dto.files import DownloadedFile, StoredFile, UploadFileCommand, UserFiles
from src.application.interfaces.repositories import IUserFilesRepository
from src.application.interfaces.storage import IGigaChatFileStorage, IS3Repository

logger = logging.getLogger(__name__)


def _check_file_access(file: StoredFile | None, user_id: int, requester_id: int, is_admin: bool) -> StoredFile:
    if not file or file.user_id != user_id:
        logger.info("file_access_not_found user_id=%s requester_id=%s", user_id, requester_id)
        raise NotFoundError("File not found")
    if not is_admin and file.user_id != requester_id:
        logger.warning("file_access_denied file_key=%s owner_id=%s requester_id=%s", file.file_key, file.user_id, requester_id)
        raise PermissionDeniedError("Нет доступа к файлу")
    return file


class GetUserFilesUseCase:
    def __init__(self, files: IUserFilesRepository):
        self.files = files

    async def execute(self, user_id: int) -> UserFiles:
        """
        Возвращает список файлов, принадлежащих пользователю.

        Args:
            user_id: Идентификатор пользователя.

        Returns:
            DTO со списком файлов пользователя.
        """
        files = await self.files.get_by_user_id(user_id)
        logger.info("files_list_completed user_id=%s count=%s", user_id, len(files))
        return UserFiles(user_id=user_id, files=files)


class GetUserFileUseCase:
    def __init__(self, files: IUserFilesRepository):
        self.files = files

    async def execute(self, user_id: int, file_key: str, requester_id: int, is_admin: bool = False) -> StoredFile:
        """
        Возвращает метаданные одного файла пользователя по уникальному ключу.
        """
        file = await self.files.get_by_file_key(file_key)
        checked = _check_file_access(file, user_id, requester_id, is_admin)
        logger.info("file_get_completed user_id=%s requester_id=%s file_key=%s", user_id, requester_id, file_key)
        return checked


class DownloadUserFileUseCase:
    def __init__(self, files: IUserFilesRepository, file_storage: IS3Repository):
        self.files = files
        self.file_storage = file_storage

    async def execute(self, user_id: int, file_key: str, requester_id: int, is_admin: bool = False) -> DownloadedFile:
        """
        Загружает содержимое приватного S3-объекта после проверки доступа.
        """
        file = await self.files.get_by_file_key(file_key)
        checked_file = _check_file_access(file, user_id, requester_id, is_admin)
        logger.info("file_download_started user_id=%s requester_id=%s file_key=%s", user_id, requester_id, file_key)
        content = await self.file_storage.download(checked_file.file_key)
        logger.info("file_download_completed user_id=%s file_key=%s size=%s", user_id, file_key, len(content))
        return DownloadedFile(file=checked_file, content=content)


class UploadUserFileUseCase:
    def __init__(self, files: IUserFilesRepository, file_storage: IS3Repository, llm_file_storage: IGigaChatFileStorage):
        self.files = files
        self.file_storage = file_storage
        self.llm_file_storage = llm_file_storage

    async def execute(self, command: UploadFileCommand) -> StoredFile:
        """
        Загружает файл в объектное и LLM-хранилище, затем сохраняет метаданные.

        Args:
            command: Команда с пользователем, именем файла, содержимым и MIME-типом.

        Returns:
            Метаданные сохраненного файла.
        """
        file_key = self._create_file_key(command.filename)
        logger.info(
            "file_upload_started user_id=%s filename=%s file_key=%s content_type=%s size=%s",
            command.user_id,
            command.filename,
            file_key,
            command.content_type,
            command.size,
        )
        file_url = await self.file_storage.upload(
            file_key,
            command.content,
            content_type=command.content_type,
            size=command.size,
        )
        command.content.seek(0)
        giga_file_id = await self.llm_file_storage.upload_for_context(command.filename, command.content)
        stored_file = await self.files.save(command.user_id, command.filename, file_key, file_url, giga_file_id)
        if not stored_file:
            logger.error("file_upload_metadata_not_saved user_id=%s file_key=%s", command.user_id, file_key)
            raise NotFoundError("File was not saved")
        logger.info("file_upload_completed user_id=%s file_id=%s file_key=%s", command.user_id, stored_file.id, file_key)
        return stored_file

    @staticmethod
    def _create_file_key(filename: str) -> str:
        suffix = PurePath(filename).suffix
        return f"{uuid.uuid4().hex}{suffix}"


class DeleteUserFileUseCase:
    def __init__(self, files: IUserFilesRepository, file_storage: IS3Repository):
        self.files = files
        self.file_storage = file_storage

    async def execute(
            self,
            user_id: int,
            file_key: str,
            requester_id: int | None = None,
            is_admin: bool = False,
    ) -> StoredFile | None:
        """
        Удаляет файл из объектного хранилища и очищает его метаданные.

        Args:
            user_id: Идентификатор владельца файла из маршрута.
            file_key: Ключ файла в хранилище.
            requester_id: Идентификатор пользователя, выполняющего операцию.
            is_admin: Признак административного доступа.

        Returns:
            Метаданные удаленного файла.
        """
        requester_id = requester_id or user_id
        file = await self.files.get_by_file_key(file_key)
        _check_file_access(file, user_id, requester_id, is_admin)

        logger.info("file_delete_started user_id=%s requester_id=%s file_key=%s", user_id, requester_id, file_key)
        await self.file_storage.delete(file_key)
        deleted_file = await self.files.delete(file_key)
        if not deleted_file:
            logger.info("file_delete_not_found_after_storage_delete user_id=%s file_key=%s", user_id, file_key)
            raise NotFoundError("File not found")
        logger.info("file_delete_completed user_id=%s file_key=%s", user_id, file_key)
        return deleted_file
