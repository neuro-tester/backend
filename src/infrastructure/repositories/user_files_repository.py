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
        """
        Возвращает метаданные файлов пользователя.

        Args:
            user_id: Идентификатор владельца файлов.

        Returns:
            Список DTO с метаданными файлов пользователя.
        """
        return await self.files_repository.get_by_user_id(user_id)

    async def get_by_file_key(self, file_key: str) -> StoredFile | None:
        """
        Возвращает метаданные файла по уникальному ключу.

        Args:
            file_key: Уникальный ключ файла.

        Returns:
            Метаданные файла или None, если запись не найдена.
        """
        return await self.files_repository.get_by_file_key(file_key)

    async def get_by_filename(self, filename: str) -> StoredFile | None:
        """Оставлено для обратной совместимости: ищет по уникальному ключу файла."""
        return await self.get_by_file_key(filename)

    async def get_raws_by_user_id(self, user_id: int) -> list[bytes]:
        """
        Загружает бинарное содержимое всех файлов пользователя из S3.

        Args:
            user_id: Идентификатор владельца файлов.

        Returns:
            Список байтовых представлений файлов пользователя.
        """
        files = await self.get_by_user_id(user_id)
        return [await self.storage.download(file.file_key) for file in files]

    async def save(self, user_id: int, filename: str, file_key: str, file_url: str, giga_file_id: str) -> StoredFile | None:
        """
        Сохраняет метаданные файла пользователя.

        Args:
            user_id: Идентификатор владельца файла.
            filename: Исходное имя загруженного файла.
            file_key: Уникальный ключ файла.
            file_url: URL файла в объектном хранилище.
            giga_file_id: Идентификатор файла в LLM-хранилище.

        Returns:
            Метаданные сохраненного файла или None, если запись не создана.
        """
        return await self.files_repository.save(user_id, filename, file_key, file_url, giga_file_id)

    async def delete(self, file_key: str) -> StoredFile | None:
        """
        Удаляет метаданные файла пользователя.

        Args:
            file_key: Ключ или имя файла.

        Returns:
            Метаданные удаленного файла или None, если запись не найдена.
        """
        return await self.files_repository.delete(file_key)
