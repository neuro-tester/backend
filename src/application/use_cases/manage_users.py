import logging

from src.application.common.exceptions import NotFoundError
from src.application.dto.users import UpdateUserCommand, UserData, UserUpdateData
from src.application.interfaces.repositories import IUsersRepository
from src.application.interfaces.security import IAuthRepository

logger = logging.getLogger(__name__)


class GetUsersUseCase:
    def __init__(self, users: IUsersRepository):
        self.users = users

    async def execute(self) -> list[UserData]:
        """
        Возвращает список всех пользователей.

        Returns:
            Список публичных DTO пользователей.
        """
        users = await self.users.get_all()
        logger.info("users_list_completed count=%s", len(users))
        return users


class GetUserUseCase:
    def __init__(self, users: IUsersRepository):
        self.users = users

    async def execute(self, user_id: int) -> UserData:
        """
        Возвращает пользователя по идентификатору.

        Args:
            user_id: Идентификатор пользователя.

        Returns:
            Публичные данные найденного пользователя.
        """
        user = await self.users.get_by_id(user_id)
        if not user:
            logger.info("user_get_not_found user_id=%s", user_id)
            raise NotFoundError("User not found")
        logger.info("user_get_completed user_id=%s", user_id)
        return user


class UpdateUserUseCase:
    def __init__(self, users: IUsersRepository, auth_repository: IAuthRepository):
        self.users = users
        self.auth_repository = auth_repository

    async def execute(self, command: UpdateUserCommand) -> UserData:
        """
        Обновляет профиль пользователя и при необходимости хэширует новый пароль.

        Args:
            command: Команда с идентификатором пользователя и обновляемыми полями.

        Returns:
            Актуальные публичные данные пользователя.
        """
        hashed_password = None
        if command.password:
            hashed_password = await self.auth_repository.hash(command.password)

        logger.info(
            "user_update_started user_id=%s has_username=%s has_email=%s has_password=%s has_role=%s",
            command.user_id,
            command.username is not None,
            command.email is not None,
            command.password is not None,
            command.role is not None,
        )
        user = await self.users.update(
            command.user_id,
            UserUpdateData(
                username=command.username,
                email=command.email,
                hashed_password=hashed_password,
                role=command.role,
            ),
        )
        if not user:
            logger.info("user_update_not_found user_id=%s", command.user_id)
            raise NotFoundError("User not found")
        logger.info("user_update_completed user_id=%s", command.user_id)
        return user


class DeleteUserUseCase:
    def __init__(self, users: IUsersRepository):
        self.users = users

    async def execute(self, user_id: int) -> UserData:
        """
        Удаляет пользователя по идентификатору.

        Args:
            user_id: Идентификатор пользователя.

        Returns:
            Публичные данные удаленного пользователя.
        """
        user = await self.users.delete(user_id)
        if not user:
            logger.info("user_delete_not_found user_id=%s", user_id)
            raise NotFoundError("User not found")
        logger.info("user_delete_completed user_id=%s", user_id)
        return user
