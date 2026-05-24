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
        """
        Преобразует ORM-модель или mapping пользователя в публичный DTO.

        Args:
            user: ORM-модель или строка результата SQLAlchemy с публичными полями пользователя.

        Returns:
            DTO публичных данных пользователя.
        """
        return UserData(
            id=user.id,
            email=user.email,
            username=user.username,
            role=user.role or "user",
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    @staticmethod
    def _to_user_credentials(user: Users) -> UserCredentials:
        """
        Преобразует ORM-модель пользователя в DTO учетных данных.

        Args:
            user: ORM-модель пользователя с хэшем пароля.

        Returns:
            DTO учетных данных пользователя.
        """
        return UserCredentials(
            id=user.id,
            email=user.email,
            username=user.username,
            hashed_password=user.hashed_password,
            role=user.role or "user",
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    @staticmethod
    @database_manager
    async def get_all(session: AsyncSession = None) -> list[UserData]:
        """
        Возвращает всех пользователей из базы данных.

        Args:
            session: Асинхронная сессия PostgreSQL.

        Returns:
            Список публичных DTO пользователей.
        """
        user_res = await session.execute(
            select(
                Users.id.label('id'),
                Users.email.label('email'),
                Users.username.label('username'),
                Users.role.label('role'),
                Users.created_at.label('created_at'),
                Users.updated_at.label('updated_at'),
            )
            .select_from(Users)
        )
        return [UsersRepository._to_user_data(user) for user in user_res.mappings().all()]

    @staticmethod
    @database_manager
    async def get(user_id: int, session: AsyncSession = None) -> UserData | None:
        """
        Возвращает пользователя по идентификатору.

        Args:
            user_id: Идентификатор пользователя.
            session: Асинхронная сессия PostgreSQL.

        Returns:
            Публичные данные пользователя или None, если запись не найдена.
        """
        user_res = await session.execute(
            select(
                Users.id.label('id'),
                Users.email.label('email'),
                Users.username.label('username'),
                Users.role.label('role'),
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
        """
        Возвращает пользователя по идентификатору через интерфейс репозитория.

        Args:
            user_id: Идентификатор пользователя.

        Returns:
            Публичные данные пользователя или None, если запись не найдена.
        """
        return await UsersRepository.get(user_id)

    @staticmethod
    @database_manager
    async def get_by_email(email: str, session: AsyncSession = None) -> UserCredentials | None:
        """
        Возвращает учетные данные пользователя по email.

        Args:
            email: Email пользователя.
            session: Асинхронная сессия PostgreSQL.

        Returns:
            DTO учетных данных пользователя или None, если запись не найдена.
        """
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
        """
        Создает пользователя и возвращает его идентификатор.

        Args:
            user: Данные для создания пользователя.
            session: Асинхронная сессия PostgreSQL.

        Returns:
            Идентификатор созданного пользователя или None, если вставка не вернула id.
        """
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
        """
        Обновляет пользователя и возвращает его актуальные данные.

        Args:
            user_id: Идентификатор пользователя.
            user: Набор обновляемых полей; значения None игнорируются.
            session: Асинхронная сессия PostgreSQL.

        Returns:
            Актуальные публичные данные пользователя или None, если запись не найдена.
        """
        values = {key: value for key, value in asdict(user).items() if value is not None}
        if not values:
            user_res = await session.execute(
                select(
                    Users.id.label('id'),
                    Users.email.label('email'),
                    Users.username.label('username'),
                    Users.role.label('role'),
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
        """
        Удаляет пользователя и возвращает удаленные данные.

        Args:
            user_id: Идентификатор пользователя.
            session: Асинхронная сессия PostgreSQL.

        Returns:
            Публичные данные удаленного пользователя или None, если запись не найдена.
        """
        result = await session.execute(
            delete(Users)
            .where(Users.id == user_id)
            .returning(Users)
        )
        await session.commit()
        if deleted_user := result.scalar_one_or_none():
            return UsersRepository._to_user_data(deleted_user)
        return None
