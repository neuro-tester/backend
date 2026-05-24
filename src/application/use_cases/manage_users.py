from src.application.common.exceptions import NotFoundError
from src.application.dto.users import UpdateUserCommand, UserData, UserUpdateData
from src.application.interfaces.repositories import IUsersRepository
from src.application.interfaces.security import IAuthRepository


class GetUsersUseCase:
    def __init__(self, users: IUsersRepository):
        self.users = users

    async def execute(self) -> list[UserData]:
        """
        Возвращает список всех пользователей.

        Returns:
            Список публичных DTO пользователей.
        """
        return await self.users.get_all()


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
            raise NotFoundError("User not found")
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
            raise NotFoundError("User not found")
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
            raise NotFoundError("User not found")
        return user
