import functools
import logging

from src.infrastructure.database.pg_connection import async_session_maker

logger = logging.getLogger(__name__)


def database_manager(func):
    """Передает асинхронную сессию БД в репозиторий."""

    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        """Оборачивает исходную функцию дополнительной инфраструктурной логикой."""
        f_name = func.__name__
        logger.debug(f"[{f_name}] Инициализация сессии БД")

        async with async_session_maker() as session:
            kwargs["session"] = session
            logger.debug(f"[{f_name}] Сессия создана и передана в функцию")

            try:
                result = await func(*args, **kwargs)
                logger.debug(f"[{f_name}] Функция успешно выполнена")
                return result

            except Exception as e:
                logger.exception(f"[{f_name}] Ошибка при выполнении: {e}")
                raise

            finally:
                logger.debug(f"[{f_name}] Завершение работы с сессией")

    return wrapper
