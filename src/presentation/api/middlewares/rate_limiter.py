import hashlib
import time
import logging

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from src.config import config

logger = logging.getLogger(__name__)


def normalized_path(request: Request) -> str:
    """Возвращает path без root_path, если reverse proxy передал префикс /api."""
    path = request.url.path
    root_path = request.scope.get("root_path") or ""
    if root_path and path.startswith(root_path):
        stripped = path[len(root_path):]
        return stripped or "/"
    return path


def peer_ip(request: Request) -> str:
    """Адрес непосредственного соединения, без учета forwarded-заголовков."""
    return request.client.host if request.client else "unknown"


def _forwarded_headers_are_trusted(request: Request) -> bool:
    """Можно ли верить X-Forwarded-For именно этому соединению.

    Пустой TRUSTED_PROXY_IPS сохраняет прежнее поведение «верим любому»:
    иначе выкат сломал бы работающие развертывания, где список еще не заполнен.
    Заполненный список закрывает подмену IP при обходе reverse proxy.
    """
    if not config.TRUST_PROXY_HEADERS:
        return False

    trusted = config.trusted_proxy_ips()
    if not trusted:
        return True

    return peer_ip(request) in trusted


def get_client_ip(request: Request) -> str:
    """Возвращает IP клиента с учетом доверенного reverse proxy."""
    if _forwarded_headers_are_trusted(request):
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",", 1)[0].strip() or "unknown"
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
    return peer_ip(request)


def rate_limit_subject(request: Request) -> str:
    """Ключ, по которому считается лимит.

    Для авторизованных запросов это идентичность сессии, а не IP: иначе один
    пользователь обходит лимит генерации сменой адреса, а пользователи за общим
    NAT мешают друг другу. Токен не кладется в ключ в открытом виде.
    """
    access_token = request.cookies.get(config.AUTH_ACCESS_COOKIE_NAME)
    if access_token:
        digest = hashlib.sha256(access_token.encode("utf-8")).hexdigest()[:32]
        return f"session:{digest}"
    return f"ip:{get_client_ip(request)}"


def rate_limit_policy(path: str) -> tuple[int, int, str]:
    """Возвращает лимит, окно и имя политики для маршрута."""
    if path.startswith("/auth"):
        return config.RATE_LIMIT_AUTH_REQUESTS, config.RATE_LIMIT_AUTH_WINDOW_SECONDS, "auth"
    if path.startswith("/generation-sequences"):
        return config.RATE_LIMIT_GENERATION_REQUESTS, config.RATE_LIMIT_GENERATION_WINDOW_SECONDS, "generation"
    if path.startswith("/executor"):
        return config.RATE_LIMIT_EXECUTOR_REQUESTS, config.RATE_LIMIT_EXECUTOR_WINDOW_SECONDS, "executor"
    return config.RATE_LIMIT_REQUESTS, config.RATE_LIMIT_WINDOW_SECONDS, "default"


def _too_many_requests(window: int, details: str) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={
            "success": False,
            "error_code": 429,
            "data": {"retry_after_seconds": window},
            "details": details,
        },
        headers={"Retry-After": str(window)},
    )


class RedisRateLimitMiddleware(BaseHTTPMiddleware):
    """Ограничивает частоту запросов через Redis.

    Считает по сессии для авторизованных запросов и по IP для остальных.
    При недоступности Redis дешевые маршруты пропускаются, а дорогие
    (генерация, executor) отклоняются: без счетчика их пускать нельзя.
    """

    @staticmethod
    async def _handle_unavailable_backend(request: Request, path: str, policy: str, window: int, call_next) -> Response:
        if policy in config.fail_open_rate_limit_policies():
            logger.warning("rate_limit_unavailable_fail_open policy=%s path=%s", policy, path)
            return await call_next(request)

        logger.error("rate_limit_unavailable_fail_closed policy=%s path=%s", policy, path)
        return _too_many_requests(window, "Сервис ограничения запросов недоступен, попробуйте позже")

    async def dispatch(self, request: Request, call_next) -> Response:
        path = normalized_path(request)
        if request.method == "OPTIONS" or path == "/metrics":
            return await call_next(request)

        limit, window, policy = rate_limit_policy(path)
        client_ip = get_client_ip(request)

        redis = getattr(request.app.state, "redis", None)
        if redis is None:
            return await self._handle_unavailable_backend(request, path, policy, window, call_next)

        subject = rate_limit_subject(request)
        bucket = int(time.time() // window)
        key = f"rate-limit:{policy}:{subject}:{bucket}"

        try:
            count = await redis.incr(key)
            if count == 1:
                await redis.expire(key, window)
        except Exception as error:
            # Сбой Redis обрабатывается той же политикой, что и его отсутствие:
            # без счетчика дорогие маршруты не пропускаем.
            logger.warning("rate_limit_backend_error policy=%s path=%s error=%s", policy, path, error)
            return await self._handle_unavailable_backend(request, path, policy, window, call_next)

        if count > limit:
            logger.warning(
                "rate_limit_exceeded policy=%s ip=%s path=%s count=%s limit=%s window=%s",
                policy,
                client_ip,
                path,
                count,
                limit,
                window,
            )
            return _too_many_requests(window, "Слишком много запросов")

        return await call_next(request)
