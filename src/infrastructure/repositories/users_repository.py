from dataclasses import asdict

from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dto.users import UserCreateData, UserCredentials, UserData, UserUpdateData
from src.application.interfaces.repositories import IUsersRepository
from src.infrastructure.database import Users
from src.infrastructure.database.session_manager import database_manager


class UsersRepository(IUsersRepository):
    @staticmethod
    def _to_user_data(user) -> UserData:
        return UserData(
            id=user.id,
            email=user.email,
            username=user.username,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    @staticmethod
    def _to_user_credentials(user: Users) -> UserCredentials:
        return UserCredentials(
            id=user.id,
            email=user.email,
            username=user.username,
            hashed_password=user.hashed_password,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    @staticmethod
    @database_manager
    async def get_all(session: AsyncSession = None) -> list[UserData]:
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
        return [UsersRepository._to_user_data(user) for user in user_res.mappings().all()]

    @staticmethod
    @database_manager
    async def get(user_id: int, session: AsyncSession = None) -> UserData | None:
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
            return UsersRepository._to_user_data(user)
        return None

    @staticmethod
    async def get_by_id(user_id: int) -> UserData | None:
        return await UsersRepository.get(user_id)

    @staticmethod
    @database_manager
    async def get_by_email(email: str, session: AsyncSession = None) -> UserCredentials | None:
        result = await session.execute(
            select(Users)
            .where(Users.email == email)
        )
        if user := result.scalar_one_or_none():
            return UsersRepository._to_user_credentials(user)
        return None

    @staticmethod
    @database_manager
    async def create(user: UserCreateData, session: AsyncSession = None) -> int | None:
        result = await session.execute(
            insert(Users)
            .values(**asdict(user))
            .returning(Users.id)
        )
        await session.commit()
        return result.scalar_one_or_none()

    @staticmethod
    @database_manager
    async def update(user_id: int, user: UserUpdateData, session: AsyncSession = None) -> UserData | None:
        values = {key: value for key, value in asdict(user).items() if value is not None}
        if not values:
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
            if current_user := user_res.mappings().first():
                return UsersRepository._to_user_data(current_user)
            return None

        result = await session.execute(
            update(Users)
            .values(**values)
            .where(Users.id == user_id)
            .returning(Users)
        )
        await session.commit()
        if updated_user := result.scalar_one_or_none():
            return UsersRepository._to_user_data(updated_user)
        return None

    @staticmethod
    @database_manager
    async def delete(user_id: int, session: AsyncSession = None) -> UserData | None:
        result = await session.execute(
            delete(Users)
            .where(Users.id == user_id)
            .returning(Users)
        )
        await session.commit()
        if deleted_user := result.scalar_one_or_none():
            return UsersRepository._to_user_data(deleted_user)
        return None
