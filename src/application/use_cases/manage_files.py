from src.application.common.exceptions import NotFoundError, PermissionDeniedError
from src.application.dto.files import StoredFile, UploadFileCommand, UserFiles
from src.application.interfaces.repositories import IUserFilesRepository
from src.application.interfaces.storage import IGigaChatFileStorage, IS3Repository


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
        file_url = await self.file_storage.upload(
            command.filename,
            command.content,
            content_type=command.content_type,
            size=command.size,
        )
        giga_file_id = await self.llm_file_storage.upload_for_context(command.filename, command.content)
        stored_file = await self.files.save(command.user_id, command.filename, file_url, giga_file_id)
        if not stored_file:
            raise NotFoundError("File was not saved")
        return stored_file


class DeleteUserFileUseCase:
    def __init__(self, files: IUserFilesRepository, file_storage: IS3Repository):
        self.files = files
        self.file_storage = file_storage

    async def execute(self, user_id: int, file_key: str, is_admin: bool = False) -> StoredFile | None:
        """
        Удаляет файл из объектного хранилища и очищает его метаданные.

        Args:
            user_id: Идентификатор пользователя, выполняющего операцию.
            file_key: Ключ файла в хранилище.
            is_admin: Признак административного доступа.

        Returns:
            Метаданные удаленного файла.
        """
        file = await self.files.get_by_filename(file_key)
        if not file:
            raise NotFoundError("File not found")
        if not is_admin and file.user_id != user_id:
            raise PermissionDeniedError("Нет доступа к файлу")

        await self.file_storage.delete(file_key)
        deleted_file = await self.files.delete(file_key)
        if not deleted_file:
            raise NotFoundError("File not found")
        return deleted_file
