from sqlalchemy import insert, select, delete

from src.database.orm_models.models import Files
from src.database.pg_connection import async_session_maker


class FilesRepository:

    @staticmethod
    async def save_file(user_id: int, file_key: str, file_url: str, giga_file_id: str):
        async with async_session_maker() as session:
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
            return result.scalar_one_or_none()

    @staticmethod
    async def get_files_by_user(user_id: int):
        async with async_session_maker() as session:
            result = await session.execute(
                select(Files)
                .where(Files.user_id == user_id)
            )
            return result.scalars().all()

    @staticmethod
    async def delete_file(file_key: str):
        async with async_session_maker() as session:
            result = await session.execute(
                delete(Files)
                .where(Files.filename == file_key)
                .returning(Files)
            )
            await session.commit()
            return result.scalar_one_or_none()