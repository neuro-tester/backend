from src.application.common.exceptions import NotFoundError
from src.application.dto.files import StoredFile, UploadFileCommand, UserFiles
from src.application.interfaces.repositories import IUserFilesRepository
from src.application.interfaces.storage import IGigaChatFileStorage, IS3Repository


class GetUserFilesUseCase:
    def __init__(self, files: IUserFilesRepository):
        self.files = files

    async def execute(self, user_id: int) -> UserFiles:
        return UserFiles(user_id=user_id, files=await self.files.get_by_user_id(user_id))


class UploadUserFileUseCase:
    def __init__(self, files: IUserFilesRepository, file_storage: IS3Repository, llm_file_storage: IGigaChatFileStorage):
        self.files = files
        self.file_storage = file_storage
        self.llm_file_storage = llm_file_storage

    async def execute(self, command: UploadFileCommand) -> StoredFile:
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

    async def execute(self, file_key: str) -> StoredFile | None:
        await self.file_storage.delete(file_key)
        deleted_file = await self.files.delete(file_key)
        if not deleted_file:
            raise NotFoundError("File not found")
        return deleted_file
