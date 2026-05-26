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
        logger.debug("db_session_init function=%s", f_name)

        async with async_session_maker() as session:
            kwargs["session"] = session
            logger.debug("db_session_created function=%s", f_name)

            try:
                result = await func(*args, **kwargs)
                logger.debug("db_session_function_completed function=%s", f_name)
                return result

            except Exception as e:
                logger.exception("db_session_function_failed function=%s error=%s", f_name, e)
                raise

            finally:
                logger.debug("db_session_closed function=%s", f_name)

    return wrapper
