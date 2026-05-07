from sqlalchemy import insert, select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dto.files import StoredFile
from src.infrastructure.database import Files
from src.infrastructure.database.session_manager import database_manager


class FilesRepository:
    @staticmethod
    def _to_stored_file(file: Files) -> StoredFile:
        return StoredFile(
            id=file.id,
            user_id=file.user_id,
            filename=file.filename,
            file_url=file.file_url,
            giga_file_id=file.giga_file_id,
            created_at=file.created_at,
        )

    @staticmethod
    @database_manager
    async def save_file(
            user_id: int,
            file_key: str,
            file_url: str,
            giga_file_id: str,
            session: AsyncSession,
    ) -> StoredFile | None:
        result = await session.execute(
            insert(Files)
            .values(
                user_id=user_id,
                filename=file_key,
                file_url=file_url,
                giga_file_id=giga_file_id
            )
            .returning(Files)
        )
        await session.commit()
        if file := result.scalar_one_or_none():
            return FilesRepository._to_stored_file(file)
        return None

    @staticmethod
    @database_manager
    async def get_files_by_user(user_id: int, session: AsyncSession) -> list[StoredFile]:
        result = await session.execute(
            select(Files)
            .where(Files.user_id == user_id)
        )
        return [FilesRepository._to_stored_file(file) for file in result.scalars().all()]

    @staticmethod
    async def get_by_user_id(user_id: int) -> list[StoredFile]:
        return await FilesRepository.get_files_by_user(user_id)

    @staticmethod
    async def save(user_id: int, filename: str, file_url: str, giga_file_id: str) -> StoredFile | None:
        return await FilesRepository.save_file(user_id, filename, file_url, giga_file_id)

    @staticmethod
    @database_manager
    async def delete_file(file_key: str, session: AsyncSession) -> StoredFile | None:
        result = await session.execute(
            delete(Files)
            .where(Files.filename == file_key)
            .returning(Files)
        )
        await session.commit()
        if file := result.scalar_one_or_none():
            return FilesRepository._to_stored_file(file)
        return None

    @staticmethod
    async def delete(file_key: str) -> StoredFile | None:
        return await FilesRepository.delete_file(file_key)
