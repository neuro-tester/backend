import uuid
from pathlib import PurePath

from src.application.common.exceptions import NotFoundError, PermissionDeniedError
from src.application.dto.files import DownloadedFile, StoredFile, UploadFileCommand, UserFiles
from src.application.interfaces.repositories import IUserFilesRepository
from src.application.interfaces.storage import IGigaChatFileStorage, IS3Repository


def _check_file_access(file: StoredFile | None, user_id: int, requester_id: int, is_admin: bool) -> StoredFile:
    if not file or file.user_id != user_id:
        raise NotFoundError("File not found")
    if not is_admin and file.user_id != requester_id:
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
        return UserFiles(user_id=user_id, files=await self.files.get_by_user_id(user_id))


class GetUserFileUseCase:
    def __init__(self, files: IUserFilesRepository):
        self.files = files

    async def execute(self, user_id: int, file_key: str, requester_id: int, is_admin: bool = False) -> StoredFile:
        """
        Возвращает метаданные одного файла пользователя по уникальному ключу.
        """
        file = await self.files.get_by_file_key(file_key)
        return _check_file_access(file, user_id, requester_id, is_admin)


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
        content = await self.file_storage.download(checked_file.file_key)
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
            raise NotFoundError("File was not saved")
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

        await self.file_storage.delete(file_key)
        deleted_file = await self.files.delete(file_key)
        if not deleted_file:
            raise NotFoundError("File not found")
        return deleted_file
