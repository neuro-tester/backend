import logging

from sqlalchemy import delete, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dto.files import StoredFile
from src.infrastructure.database import Files
from src.infrastructure.database.session_manager import database_manager

logger = logging.getLogger(__name__)


class FilesRepository:
    @staticmethod
    def _to_stored_file(file: Files) -> StoredFile:
        """
        Преобразует ORM-модель файла в DTO сохраненного файла.

        Args:
            file: ORM-модель файла из PostgreSQL.

        Returns:
            DTO с метаданными сохраненного файла.
        """
        return StoredFile(
            id=file.id,
            user_id=file.user_id,
            filename=file.filename,
            file_key=file.file_key,
            file_url=file.file_url,
            giga_file_id=file.giga_file_id,
            created_at=file.created_at,
        )

    @staticmethod
    @database_manager
    async def save_file(
            user_id: int,
            filename: str,
            file_key: str,
            file_url: str,
            giga_file_id: str,
            session: AsyncSession,
    ) -> StoredFile | None:
        """
        Сохраняет метаданные файла пользователя в базе данных.

        Args:
            user_id: Идентификатор владельца файла.
            filename: Исходное имя загруженного файла.
            file_key: Уникальный ключ файла в объектном хранилище.
            file_url: URL файла в объектном хранилище.
            giga_file_id: Идентификатор файла в LLM-хранилище.
            session: Асинхронная сессия PostgreSQL.

        Returns:
            Метаданные сохраненного файла или None, если запись не создана.
        """
        result = await session.execute(
            insert(Files)
            .values(
                user_id=user_id,
                filename=filename,
                file_key=file_key,
                file_url=file_url,
                giga_file_id=giga_file_id
            )
            .returning(Files)
        )
        await session.commit()
        if file := result.scalar_one_or_none():
            logger.debug("postgres_file_save user_id=%s file_id=%s file_key=%s", user_id, file.id, file_key)
            return FilesRepository._to_stored_file(file)
        logger.debug("postgres_file_save_missing_return user_id=%s file_key=%s", user_id, file_key)
        return None

    @staticmethod
    @database_manager
    async def get_files_by_user(user_id: int, session: AsyncSession) -> list[StoredFile]:
        """
        Возвращает метаданные файлов пользователя из базы данных.

        Args:
            user_id: Идентификатор владельца файлов.
            session: Асинхронная сессия PostgreSQL.

        Returns:
            Список DTO с метаданными файлов пользователя.
        """
        result = await session.execute(
            select(Files)
            .where(Files.user_id == user_id)
        )
        rows = result.scalars().all()
        logger.debug("postgres_files_get_by_user user_id=%s count=%s", user_id, len(rows))
        return [FilesRepository._to_stored_file(file) for file in rows]

    @staticmethod
    async def get_by_user_id(user_id: int) -> list[StoredFile]:
        """
        Возвращает метаданные файлов пользователя по его идентификатору.

        Args:
            user_id: Идентификатор владельца файлов.

        Returns:
            Список DTO с метаданными файлов пользователя.
        """
        return await FilesRepository.get_files_by_user(user_id)

    @staticmethod
    @database_manager
    async def get_file_by_file_key(file_key: str, session: AsyncSession) -> StoredFile | None:
        """
        Возвращает метаданные файла по уникальному ключу.

        Args:
            file_key: Уникальный ключ файла.
            session: Асинхронная сессия PostgreSQL.

        Returns:
            Метаданные файла или None, если запись не найдена.
        """
        result = await session.execute(
            select(Files)
            .where(Files.file_key == file_key)
        )
        if file := result.scalar_one_or_none():
            logger.debug("postgres_file_get_found file_key=%s file_id=%s", file_key, file.id)
            return FilesRepository._to_stored_file(file)
        logger.debug("postgres_file_get_missing file_key=%s", file_key)
        return None

    @staticmethod
    async def get_by_file_key(file_key: str) -> StoredFile | None:
        """
        Возвращает метаданные файла по уникальному ключу.

        Args:
            file_key: Уникальный ключ файла.

        Returns:
            Метаданные файла или None, если запись не найдена.
        """
        return await FilesRepository.get_file_by_file_key(file_key)

    @staticmethod
    async def get_by_filename(filename: str) -> StoredFile | None:
        """Оставлено для обратной совместимости: ищет по уникальному ключу файла."""
        return await FilesRepository.get_by_file_key(filename)

    @staticmethod
    async def save(user_id: int, filename: str, file_key: str, file_url: str, giga_file_id: str) -> StoredFile | None:
        """
        Сохраняет метаданные файла через интерфейс репозитория.

        Args:
            user_id: Идентификатор владельца файла.
            filename: Исходное имя загруженного файла.
            file_key: Уникальный ключ файла в объектном хранилище.
            file_url: URL файла в объектном хранилище.
            giga_file_id: Идентификатор файла в LLM-хранилище.

        Returns:
            Метаданные сохраненного файла или None, если запись не создана.
        """
        return await FilesRepository.save_file(user_id, filename, file_key, file_url, giga_file_id)

    @staticmethod
    @database_manager
    async def delete_file(file_key: str, session: AsyncSession) -> StoredFile | None:
        """
        Удаляет метаданные файла пользователя из базы данных.

        Args:
            file_key: Ключ или имя файла.
            session: Асинхронная сессия PostgreSQL.

        Returns:
            Метаданные удаленного файла или None, если запись не найдена.
        """
        result = await session.execute(
            delete(Files)
            .where(Files.file_key == file_key)
            .returning(Files)
        )
        await session.commit()
        if file := result.scalar_one_or_none():
            logger.debug("postgres_file_delete_found file_key=%s file_id=%s", file_key, file.id)
            return FilesRepository._to_stored_file(file)
        logger.debug("postgres_file_delete_missing file_key=%s", file_key)
        return None

    @staticmethod
    async def delete(file_key: str) -> StoredFile | None:
        """
        Удаляет метаданные файла через интерфейс репозитория.

        Args:
            file_key: Ключ или имя файла.

        Returns:
            Метаданные удаленного файла или None, если запись не найдена.
        """
        return await FilesRepository.delete_file(file_key)
