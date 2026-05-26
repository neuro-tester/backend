import logging
from dataclasses import asdict

from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dto.users import UserCreateData, UserCredentials, UserData, UserUpdateData
from src.application.interfaces.repositories import IUsersRepository
from src.infrastructure.database import Users
from src.infrastructure.database.session_manager import database_manager

logger = logging.getLogger(__name__)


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
        rows = user_res.mappings().all()
        logger.debug("postgres_users_get_all count=%s", len(rows))
        return [UsersRepository._to_user_data(user) for user in rows]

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
            logger.debug("postgres_user_get_found user_id=%s", user_id)
            return UsersRepository._to_user_data(user)
        logger.debug("postgres_user_get_missing user_id=%s", user_id)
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
            logger.debug("postgres_user_get_by_email_found email=%s user_id=%s", email, user.id)
            return UsersRepository._to_user_credentials(user)
        logger.debug("postgres_user_get_by_email_missing email=%s", email)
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
        user_id = result.scalar_one_or_none()
        logger.debug("postgres_user_create user_id=%s email=%s", user_id, user.email)
        return user_id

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
            logger.debug("postgres_user_update_noop user_id=%s", user_id)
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
                logger.debug("postgres_user_update_noop_found user_id=%s", user_id)
                return UsersRepository._to_user_data(current_user)
            logger.debug("postgres_user_update_noop_missing user_id=%s", user_id)
            return None

        logger.debug("postgres_user_update user_id=%s fields=%s", user_id, sorted(values.keys()))
        result = await session.execute(
            update(Users)
            .values(**values)
            .where(Users.id == user_id)
            .returning(Users)
        )
        await session.commit()
        if updated_user := result.scalar_one_or_none():
            logger.debug("postgres_user_update_found user_id=%s", user_id)
            return UsersRepository._to_user_data(updated_user)
        logger.debug("postgres_user_update_missing user_id=%s", user_id)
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
            logger.debug("postgres_user_delete_found user_id=%s", user_id)
            return UsersRepository._to_user_data(deleted_user)
        logger.debug("postgres_user_delete_missing user_id=%s", user_id)
        return None
