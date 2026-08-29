"""Единое правило «разрешен ли origin».

Вынесено из `app_exceptions`, потому что тем же правилом теперь пользуется
проверка Origin на состояние-меняющих запросах: политика должна быть одна,
иначе CSRF-проверка и CORS-ответы разъедутся.
"""

import re

from src.config import config


def allowed_origins() -> frozenset[str]:
    """Явный список разрешенных origin."""
    return frozenset(
        item.strip()
        for item in config.CORS_ALLOW_ORIGINS.split(",")
        if item.strip()
    )


def is_allowed_cors_origin(origin: str) -> bool:
    """Проверяет, можно ли доверять origin запроса."""
    if origin in allowed_origins():
        return True
    if not config.CORS_ALLOW_ORIGIN_REGEX:
        return False
    return bool(re.fullmatch(config.CORS_ALLOW_ORIGIN_REGEX, origin))


__all__ = ["allowed_origins", "is_allowed_cors_origin"]
