from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from src.config import config


class Base(DeclarativeBase):
    pass


engine = create_async_engine(config.POSTGRES_DSN)
async_session_maker = async_sessionmaker(engine, expire_on_commit=False)


async def create_tables():
    """Создает таблицы PostgreSQL по ORM-метаданным."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def delete_tables():
    """Удаляет таблицы PostgreSQL по ORM-метаданным."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
