"""Загрузка системных сообщений агентов с кэшем на процесс.

Каждый клиент агента читал свой system_message.txt в конструкторе, а клиенты
создаются на каждый HTTP-запрос генерации через DI. На запрос это давало
5+ обращений к диску ради файлов, которые не меняются без перезапуска.
"""

import logging
from functools import lru_cache
from pathlib import Path

from langchain_core.messages import SystemMessage

logger = logging.getLogger(__name__)

SYSTEM_MESSAGE_FILENAME = "system_message.txt"


@lru_cache(maxsize=None)
def _read_system_message(path: str) -> str:
    text = Path(path).read_text(encoding="utf-8")
    logger.debug("system_message_loaded path=%s length=%s", path, len(text))
    return text


def load_system_message(module_file: str) -> SystemMessage:
    """Возвращает системное сообщение, лежащее рядом с модулем агента.

    Args:
        module_file: `__file__` модуля клиента агента.
    """
    path = Path(module_file).parent.resolve() / SYSTEM_MESSAGE_FILENAME
    return SystemMessage(_read_system_message(str(path)))


__all__ = ["SYSTEM_MESSAGE_FILENAME", "load_system_message"]
