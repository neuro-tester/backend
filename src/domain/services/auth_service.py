from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status

from src.application.dto.auth import LoginCommand, LoginResult, RegisterUserCommand, TokenPair
from src.application.dto.users import UserCreateData
from src.application.dto.workspaces import WorkspaceCreateData
from src.infrastructure.repositories.auth_repository import AuthRepository
from src.infrastructure.repositories.users_repository import UsersRepository
from src.infrastructure.repositories.workspaces_repository import WorkspacesRepository


class AuthService:
    """Сервис регистрации, входа и проверки текущего пользователя."""

    def __init__(
            self,
            auth_repository: AuthRepository,
            users_repository: UsersRepository,
            workspaces_repository: WorkspacesRepository,
    ):
        self.auth_repository = auth_repository
        self.users_repository = users_repository
        self.workspaces_repository = workspaces_repository

    async def register(self, command: RegisterUserCommand) -> int:
        """
        Регистрирует нового пользователя, если email еще не занят.

        Args:
            command: Команда регистрации с email, username и открытым паролем.

        Returns:
            Идентификатор созданного пользователя.
        """
        if not await self.users_repository.get_by_email(command.email):
            hashed_password = await self.auth_repository.get_password_hash(command.password)
            user_insert = UserCreateData(
                email=command.email,
                username=command.username,
                hashed_password=hashed_password
            )
            user_id = await self.users_repository.create(user_insert)
            await self.workspaces_repository.create(WorkspaceCreateData(user_id=user_id))
            return user_id
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Пользователь с таким email уже существует")

    async def login(self, command: LoginCommand) -> LoginResult:
        """
        Проверяет учетные данные пользователя и выпускает пару токенов.

        Args:
            command: Команда входа с email и открытым паролем.

        Returns:
            Результат входа с access- и refresh-токенами.
        """
        if user := await self.users_repository.get_by_email(command.email):
            if await self.auth_repository.verify_password(command.password, user.hashed_password):
                data: dict = {"sub": str(user.id)}

                access_token = await self.auth_repository.create_access_token(data)
                refresh_token = await self.auth_repository.create_refresh_token(data)

                tokens = TokenPair(access_token=access_token, refresh_token=refresh_token)
                return LoginResult(tokens=tokens)
        raise HTTPException(status_code=401, detail="Not authenticated")

    async def get_current_user(self, token: str):
        """
        Возвращает текущего пользователя по access-токену.

        Args:
            token: JWT access-токен пользователя.

        Returns:
            Публичные данные пользователя, найденного по токену.
        """
        payload = await self.auth_repository.decode_token(token)

        jti = payload.get('jti')
        if jti:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Использован refresh-токен')

        expire = payload.get('exp')
        expire_time = datetime.fromtimestamp(int(expire), timezone.utc)
        current_time = datetime.now(timezone.utc) + timedelta(hours=3)

        if (not expire) or (expire_time < current_time):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Токен истек')

        user_id = payload.get('sub')
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Не найден ID пользователя')

        if user := await self.users_repository.get(int(user_id)):
            return user
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Пользователь не найден')

    async def refresh_token(self, token: str) -> LoginResult:
        """
        Обновляет access-токен по валидному refresh-токену.

        Args:
            token: JWT refresh-токен пользователя.

        Returns:
            Результат входа с новой парой токенов или признаком истекшего refresh-токена.
        """
        payload = await self.auth_repository.decode_token(token)

        user_id = payload.get('sub')
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Не найден ID пользователя')

        jti = payload.get('jti')
        expire = payload.get('exp')
        if not expire or not jti:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Не валидный refresh-токен')

        expire_time = datetime.fromtimestamp(int(expire), timezone.utc)
        current_time = datetime.now(timezone.utc) + timedelta(hours=3)
        if expire_time < current_time:
            return LoginResult(refresh_expired=True)

        if user := await self.users_repository.get(int(user_id)):
            access_token = await self.auth_repository.create_access_token({"sub": str(user.id)})
            tokens = TokenPair(access_token=access_token, refresh_token=token)
            return LoginResult(tokens=tokens)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Пользователь не найден')
