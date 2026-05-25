from datetime import datetime, timedelta, timezone

from src.application.common.exceptions import ApplicationError, PermissionDeniedError
from src.application.dto.auth import LoginCommand, LoginResult, RegisterUserCommand, TokenPair
from src.application.dto.users import UserCreateData
from src.application.dto.workspaces import WorkspaceCreateData
from src.application.interfaces.repositories import IUsersRepository, IWorkspacesRepository
from src.application.interfaces.security import IAuthRepository


class RegisterUserUseCase:
    def __init__(self, users: IUsersRepository, auth_repository: IAuthRepository, workspaces: IWorkspacesRepository):
        self.users = users
        self.auth_repository = auth_repository
        self.workspaces = workspaces

    async def execute(self, command: RegisterUserCommand) -> int:
        """
        Регистрирует нового пользователя, если email еще не занят.

        Args:
            command: Команда с email, username и открытым паролем пользователя.

        Returns:
            Идентификатор созданного пользователя.
        """
        if await self.users.get_by_email(command.email):
            raise ApplicationError("Пользователь с таким email уже существует")

        hashed_password = await self.auth_repository.hash(command.password)
        user_id = await self.users.create(
            UserCreateData(
                username=command.username,
                email=command.email,
                hashed_password=hashed_password,
            )
        )
        await self.workspaces.create(WorkspaceCreateData(user_id=user_id))
        return user_id


class LoginUserUseCase:
    def __init__(self, users: IUsersRepository, auth_repository: IAuthRepository):
        self.users = users
        self.auth_repository = auth_repository

    async def execute(self, command: LoginCommand) -> LoginResult:
        """
        Проверяет учетные данные пользователя и выпускает пару токенов.

        Args:
            command: Команда с email и открытым паролем пользователя.

        Returns:
            Результат входа с access- и refresh-токенами.
        """
        user = await self.users.get_by_email(command.email)
        if not user:
            raise PermissionDeniedError("Not authenticated")

        if not await self.auth_repository.verify(command.password, user.hashed_password):
            raise PermissionDeniedError("Not authenticated")

        payload = {"sub": str(user.id), "role": user.role}
        access_token = await self.auth_repository.create_access_token(payload)
        refresh_token = await self.auth_repository.create_refresh_token(payload)
        return LoginResult(tokens=TokenPair(access_token=access_token, refresh_token=refresh_token))


class RefreshTokenUseCase:
    def __init__(self, users: IUsersRepository, auth_repository: IAuthRepository):
        self.users = users
        self.auth_repository = auth_repository

    async def execute(self, refresh_token: str) -> LoginResult:
        """
        Проверяет refresh-токен и выпускает новый access-токен.

        Args:
            refresh_token: JWT refresh-токен пользователя.

        Returns:
            Результат входа с новой парой токенов или признаком истекшего refresh-токена.
        """
        payload = await self.auth_repository.decode_token(refresh_token)

        user_id = payload.get("sub")
        if not user_id:
            raise PermissionDeniedError("Не найден ID пользователя")

        jti = payload.get("jti")
        expire = payload.get("exp")
        if not expire or not jti:
            raise PermissionDeniedError("Не валидный refresh-токен")

        expire_time = datetime.fromtimestamp(int(expire), timezone.utc)
        current_time = datetime.now(timezone.utc) + timedelta(hours=3)
        if expire_time < current_time:
            return LoginResult(refresh_expired=True)

        user = await self.users.get_by_id(int(user_id))
        if not user:
            raise PermissionDeniedError("Пользователь не найден")

        access_token = await self.auth_repository.create_access_token({"sub": str(user.id), "role": user.role})
        return LoginResult(tokens=TokenPair(access_token=access_token, refresh_token=refresh_token))
