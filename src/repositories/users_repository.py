from sqlalchemy import insert, select, update, delete
from src.database.pg_connection import async_session_maker
from src.database.orm_models.models import Users
from src.schemas.api_schemas.users_schemas import InsertUserSchema, FullUserSchema


class UsersRepository:

    @staticmethod
    async def get_all():
        async with async_session_maker() as session:
            user_res = await session.execute(
                select(
                    Users.id.label('id'),
                    Users.email.label('email'),
                    Users.username.label('username'),
                    Users.created_at.label('created_at'),
                    Users.updated_at.label('updated_at'),
                )
                .select_from(Users)
            )
            return user_res.mappings().all()

    @staticmethod
    async def get(user_id: int):
        async with async_session_maker() as session:
            user_res = await session.execute(
                select(
                    Users.id.label('id'),
                    Users.email.label('email'),
                    Users.username.label('username'),
                    Users.created_at.label('created_at'),
                    Users.updated_at.label('updated_at'),
                )
                .select_from(Users)
                .where(Users.id == user_id)
            )
            if user := user_res.mappings().first():
                return FullUserSchema(
                    id=user.id,
                    email=user.email,
                    username=user.username,
                    created_at=user.created_at,
                    updated_at=user.updated_at,
                )
            return None

    @staticmethod
    async def get_by_email(email: str):
        async with async_session_maker() as session:
            result = await session.execute(
                select(Users)
                .where(Users.email == email)
            )
            return result.scalar_one_or_none()

    @staticmethod
    async def create(user: InsertUserSchema):
        async with async_session_maker() as session:
            result = await session.execute(
                insert(Users)
                .values(**user.model_dump())
                .returning(Users.id)
            )
            await session.commit()
            return result.scalar_one_or_none()

    @staticmethod
    async def update(user_id: int, user: InsertUserSchema):
        async with async_session_maker() as session:
            result = await session.execute(
                update(Users)
                .values(**user.model_dump(exclude_none=True))
                .where(Users.id == user_id)
                .returning(Users)
            )
            await session.commit()
            return result.scalar_one_or_none()

    @staticmethod
    async def delete(user_id: int):
        async with async_session_maker() as session:
            result = await session.execute(
                delete(Users)
                .where(Users.id == user_id)
                .returning(Users)
            )
            await session.commit()
            return result.scalar_one_or_none()