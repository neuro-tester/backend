from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from pydantic import EmailStr

from src.repositories.auth_repository import AuthRepository
from src.repositories.users_repository import UsersRepository
from src.schemas.api_schemas.auth_schemas import TokensResponseSchema, TokensSchema
from src.schemas.api_schemas.users_schemas import InsertUserSchema, CreateUserSchema


class AuthService:
    def __init__(
            self,
            auth_repository: AuthRepository,
            users_repository: UsersRepository,
    ):
        self.auth_repository = auth_repository
        self.users_repository = users_repository

    async def register(self, user: CreateUserSchema):
        if not await self.users_repository.get_by_email(str(user.email)):
            hashed_password = await self.auth_repository.get_password_hash(user.password)
            user_insert = InsertUserSchema(
                email=user.email,
                username=user.username,
                hashed_password=hashed_password
            )
            return await self.users_repository.create(user_insert)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Пользователь с таким email уже существует")

    async def login(self, email: EmailStr, password: str):
        if user := await self.users_repository.get_by_email(str(email)):
            if await self.auth_repository.verify_password(password, user.hashed_password):
                data: dict = {"sub": str(user.id)}

                access_token = await self.auth_repository.create_access_token(data)
                refresh_token = await self.auth_repository.create_refresh_token(data)

                tokens = TokensSchema(access_token=access_token, refresh_token=refresh_token)
                return TokensResponseSchema(tokens=tokens)
        raise HTTPException(status_code=401, detail="Not authenticated")

    async def get_current_user(self, token: str):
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

    async def refresh_token(self, token: str):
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
            return TokensResponseSchema(refresh_expired=True)

        if user := await self.users_repository.get(int(user_id)):
            access_token = await self.auth_repository.create_access_token({"sub": str(user.id)})
            tokens = TokensSchema(access_token=access_token, refresh_token=token)
            return TokensResponseSchema(tokens=tokens)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Пользователь не найден')