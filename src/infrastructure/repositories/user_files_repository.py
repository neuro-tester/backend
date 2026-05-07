from src.application.dto.files import StoredFile
from src.application.interfaces.repositories import IUserFilesRepository
from src.infrastructure.repositories.files_repository import FilesRepository
from src.infrastructure.repositories.s3_repository import S3Repository


class UserFilesRepository(IUserFilesRepository):
    """Репозиторий файлов пользователя с доступом к метаданным и содержимому."""

    def __init__(self, files_repository: FilesRepository, storage: S3Repository):
        self.files_repository = files_repository
        self.storage = storage

    async def get_by_user_id(self, user_id: int) -> list[StoredFile]:
        return await self.files_repository.get_by_user_id(user_id)

    async def get_raws_by_user_id(self, user_id: int) -> list[bytes]:
        files = await self.get_by_user_id(user_id)
        return [await self.storage.download(file.filename) for file in files]

    async def save(self, user_id: int, filename: str, file_url: str, giga_file_id: str) -> StoredFile | None:
        return await self.files_repository.save(user_id, filename, file_url, giga_file_id)

    async def delete(self, file_key: str) -> StoredFile | None:
        return await self.files_repository.delete(file_key)
