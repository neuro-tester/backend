import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from jose import JWTError, jwt

from src.config import config
from src.application.interfaces.security import IAuthRepository
from src.infrastructure.utils.passwords import get_password_hash, verify_password

logger = logging.getLogger(__name__)


class AuthRepository(IAuthRepository):
    @staticmethod
    async def verify_password(plain_password: str, hashed_password: str) -> bool:
        """
        Проверяет открытый пароль по сохраненному хэшу.

        Args:
            plain_password: Пароль, полученный от пользователя.
            hashed_password: Хэш пароля из хранилища.

        Returns:
            True, если пароль соответствует хэшу.
        """
        verified = verify_password(plain_password, hashed_password)
        logger.debug("auth_password_verify result=%s", verified)
        return verified

    @staticmethod
    async def verify(password: str, hashed_password: str) -> bool:
        """
        Проверяет пароль через интерфейс адаптера безопасности.

        Args:
            password: Пароль, полученный от пользователя.
            hashed_password: Хэш пароля из хранилища.

        Returns:
            True, если пароль соответствует хэшу.
        """
        return await AuthRepository.verify_password(password, hashed_password)

    @staticmethod
    async def get_password_hash(password: str) -> str:
        """
        Создает хэш пароля.

        Args:
            password: Открытый пароль пользователя.

        Returns:
            Строка с хэшем пароля.
        """
        hashed = get_password_hash(password)
        logger.debug("auth_password_hash_created")
        return hashed

    @staticmethod
    async def hash(password: str) -> str:
        """
        Хэширует пароль через интерфейс адаптера безопасности.

        Args:
            password: Открытый пароль пользователя.

        Returns:
            Строка с хэшем пароля.
        """
        return await AuthRepository.get_password_hash(password)

    @staticmethod
    async def create_access_token(data: dict, expires_delta: timedelta = timedelta(minutes=60)):
        """
        Создает access-токен для переданной полезной нагрузки.

        Args:
            data: Полезная нагрузка JWT.
            expires_delta: Время жизни токена.

        Returns:
            Закодированный JWT access-токен.
        """
        to_encode = data.copy()
        expire = datetime.now(timezone.utc) + timedelta(hours=3) + expires_delta
        to_encode.update({"exp": expire})
        logger.debug("auth_access_token_created subject=%s expires_at=%s", data.get("sub"), expire.isoformat())
        return jwt.encode(to_encode, config.SECRET_KEY, algorithm=config.ALGORITHM)

    @staticmethod
    async def create_refresh_token(data: dict, jti: str = None, expires_delta: timedelta = timedelta(days=30)):
        """
        Создает refresh-токен для переданной полезной нагрузки.

        Args:
            data: Полезная нагрузка JWT.
            jti: Идентификатор refresh-токена; если не передан, создается новый.
            expires_delta: Время жизни токена.

        Returns:
            Закодированный JWT refresh-токен.
        """
        to_encode = data.copy()
        expire = datetime.now() + timedelta(hours=3) + expires_delta
        if not jti:
            jti = str(uuid.uuid4())
        to_encode.update({"exp": expire, "jti": jti})
        logger.debug("auth_refresh_token_created subject=%s expires_at=%s jti=%s", data.get("sub"), expire.isoformat(), jti)
        return jwt.encode(to_encode, config.SECRET_KEY, algorithm=config.ALGORITHM)

    @staticmethod
    async def decode_token(token: str):
        """
        Декодирует JWT-токен и проверяет подпись.

        Args:
            token: Закодированный JWT-токен.

        Returns:
            Полезная нагрузка токена.
        """
        try:
            payload = jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITHM])
            logger.debug("auth_token_decoded subject=%s has_jti=%s", payload.get("sub"), "jti" in payload)
            return payload
        except JWTError:
            logger.debug("auth_token_decode_failed")
            raise HTTPException(status_code=401, detail="Не валидный токен")
