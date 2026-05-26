import logging
from datetime import datetime, timezone

from src.application.common.exceptions import ApplicationError, PermissionDeniedError
from src.application.dto.auth import LoginCommand, LoginResult, RegisterUserCommand, TokenPair
from src.application.dto.users import UserCreateData
from src.application.dto.workspaces import WorkspaceCreateData
from src.application.interfaces.repositories import IUsersRepository, IWorkspacesRepository
from src.application.interfaces.security import IAuthRepository

logger = logging.getLogger(__name__)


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
        logger.info("user_registration_started email=%s username=%s", command.email, command.username)
        if await self.users.get_by_email(command.email):
            logger.warning("user_registration_duplicate email=%s", command.email)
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
        logger.info("user_registration_completed user_id=%s email=%s", user_id, command.email)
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
        logger.info("user_login_started email=%s", command.email)
        user = await self.users.get_by_email(command.email)
        if not user:
            logger.warning("user_login_failed reason=user_not_found email=%s", command.email)
            raise PermissionDeniedError("Not authenticated")

        if not await self.auth_repository.verify(command.password, user.hashed_password):
            logger.warning("user_login_failed reason=bad_password user_id=%s email=%s", user.id, command.email)
            raise PermissionDeniedError("Not authenticated")

        payload = {"sub": str(user.id), "role": user.role}
        access_token = await self.auth_repository.create_access_token(payload)
        refresh_token = await self.auth_repository.create_refresh_token(payload)
        logger.info("user_login_completed user_id=%s role=%s", user.id, user.role)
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
        logger.info("refresh_token_started")
        payload = await self.auth_repository.decode_token(refresh_token)

        user_id = payload.get("sub")
        if not user_id:
            logger.warning("refresh_token_failed reason=missing_sub")
            raise PermissionDeniedError("Не найден ID пользователя")

        jti = payload.get("jti")
        expire = payload.get("exp")
        if not expire or not jti:
            logger.warning("refresh_token_failed reason=invalid_claims user_id=%s", user_id)
            raise PermissionDeniedError("Не валидный refresh-токен")

        expire_time = datetime.fromtimestamp(int(expire), timezone.utc)
        current_time = datetime.now(timezone.utc)
        if expire_time < current_time:
            logger.info("refresh_token_expired user_id=%s", user_id)
            return LoginResult(refresh_expired=True)

        user = await self.users.get_by_id(int(user_id))
        if not user:
            logger.warning("refresh_token_failed reason=user_not_found user_id=%s", user_id)
            raise PermissionDeniedError("Пользователь не найден")

        access_token = await self.auth_repository.create_access_token({"sub": str(user.id), "role": user.role})
        logger.info("refresh_token_completed user_id=%s", user.id)
        return LoginResult(tokens=TokenPair(access_token=access_token, refresh_token=refresh_token))
