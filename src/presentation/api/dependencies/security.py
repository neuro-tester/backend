from datetime import datetime, timezone

from fastapi import Cookie, Security

from src.application.common.exceptions import PermissionDeniedError
from src.config import config
from src.domain.entities.users import User
from src.infrastructure.repositories.auth_repository import AuthRepository
from src.infrastructure.repositories.users_repository import UsersRepository


async def get_current_user(
        access_token: str | None = Cookie(default=None, alias=config.AUTH_ACCESS_COOKIE_NAME),
):
    """Возвращает текущего пользователя по access-токену."""
    if not access_token:
        raise PermissionDeniedError("Не найден access-токен")

    payload = await AuthRepository().decode_token(access_token)

    if payload.get("jti"):
        raise PermissionDeniedError("Использован refresh-токен")

    expire = payload.get("exp")
    expire_time = datetime.fromtimestamp(int(expire), timezone.utc) if expire else None
    current_time = datetime.now(timezone.utc)
    if not expire_time or expire_time < current_time:
        raise PermissionDeniedError("Токен истек")

    user_id = payload.get("sub")
    if not user_id:
        raise PermissionDeniedError("Не найден ID пользователя")

    user = await UsersRepository().get_by_id(int(user_id))
    if not user:
        raise PermissionDeniedError("Пользователь не найден")
    return User(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


async def get_current_admin(current_user: User = Security(get_current_user)):
    """Возвращает текущего пользователя, если он администратор."""
    if not current_user.is_admin():
        raise PermissionDeniedError("Требуется роль администратора")
    return current_user
