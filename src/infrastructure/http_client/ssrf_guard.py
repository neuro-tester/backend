"""Проверка, что executor обращается только к публичному адресу пользователя.

Вынесено из `ExecuteTestUseCase`, чтобы правила можно было проверить тестами и
переиспользовать на двух рубежах: перед запуском теста и перед каждым запросом.

Второй рубеж существует ради DNS-rebinding: между разовой проверкой в начале
прогона и фактическим соединением на шаге 20 DNS-запись может смениться на
внутренний адрес. Полную гарантию даёт только egress-прокси на уровне инфраструктуры;
повторная проверка перед каждым запросом сокращает окно с длительности всего
прогона до времени одного соединения.
"""

import asyncio
import ipaddress
import logging
import socket
from urllib.parse import urlparse

from src.config import config

logger = logging.getLogger(__name__)

BLOCKED_HOSTNAMES = frozenset({"localhost", "host.docker.internal"})


class UnsafeTargetError(ValueError):
    """Целевой адрес запрещен политикой executor'а."""


def allowed_hosts() -> frozenset[str]:
    """Явный allowlist хостов. Пустой набор означает «ограничения нет»."""
    return frozenset(
        host.strip().lower()
        for host in config.EXECUTOR_ALLOWED_HOSTS.split(",")
        if host.strip()
    )


def _is_forbidden_address(address: str) -> bool:
    ip_address = ipaddress.ip_address(address)
    return (
        ip_address.is_private
        or ip_address.is_loopback
        or ip_address.is_link_local
        or ip_address.is_multicast
        or ip_address.is_reserved
        or ip_address.is_unspecified
    )


def parse_target(url: str) -> tuple[str, int]:
    """Разбирает URL в пару (hostname, port), проверяя схему."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        logger.warning("executor_target_rejected reason=invalid_url")
        raise UnsafeTargetError("Base URL must be an absolute http(s) URL")

    default_port = 443 if parsed.scheme == "https" else 80
    return parsed.hostname.lower(), parsed.port or default_port


async def validate_target_url(url: str) -> None:
    """Проверяет, что URL ведет на публичный адрес.

    Резолв делается через event loop, а не блокирующим `socket.getaddrinfo`,
    чтобы проверка не тормозила обработку остальных запросов приложения.
    """
    hostname, port = parse_target(url)

    explicit_allowlist = allowed_hosts()
    if explicit_allowlist and hostname not in explicit_allowlist:
        logger.warning("executor_target_rejected reason=not_in_allowlist host=%s", hostname)
        raise UnsafeTargetError("Target host is not in the allowed list")

    if config.EXECUTOR_ALLOW_PRIVATE_BASE_URLS:
        return

    if hostname in BLOCKED_HOSTNAMES:
        logger.warning("executor_target_rejected reason=blocked_hostname host=%s", hostname)
        raise UnsafeTargetError("Private executor base URL is not allowed")

    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(hostname, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        logger.warning("executor_target_rejected reason=resolve_failed host=%s", hostname)
        raise UnsafeTargetError("Base URL host cannot be resolved")

    addresses = {info[4][0] for info in infos}
    if not addresses:
        logger.warning("executor_target_rejected reason=no_addresses host=%s", hostname)
        raise UnsafeTargetError("Base URL host cannot be resolved")

    for address in addresses:
        if _is_forbidden_address(address):
            logger.warning(
                "executor_target_rejected reason=private_address host=%s address=%s",
                hostname,
                address,
            )
            raise UnsafeTargetError("Private executor base URL is not allowed")


__all__ = [
    "BLOCKED_HOSTNAMES",
    "UnsafeTargetError",
    "allowed_hosts",
    "parse_target",
    "validate_target_url",
]
