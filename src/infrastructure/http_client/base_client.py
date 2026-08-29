import logging
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel
from starlette.datastructures import Headers

from src.config import config
from src.infrastructure.http_client.ssrf_guard import UnsafeTargetError, validate_target_url

logger = logging.getLogger(__name__)


# Метод шага приходит из сгенерированного JSON, поэтому ограничен списком.
ALLOWED_HTTP_METHODS = frozenset({"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"})


class UnsafeEndpointError(UnsafeTargetError):
    """Запрос шага уводит executor за пределы проверенного base_url.

    Наследуется от UnsafeTargetError, чтобы вызывающий код ловил обе причины
    отказа - и подмену хоста в пути шага, и приватный адрес - одним except.
    """


def ensure_allowed_method(method: object) -> str:
    """Ограничивает HTTP-метод шага известным списком."""
    normalized = str(method).strip().upper()
    if normalized not in ALLOWED_HTTP_METHODS:
        raise UnsafeEndpointError(f"Недопустимый HTTP-метод шага: {method!r}")
    return normalized


def ensure_relative_endpoint(endpoint: object) -> str:
    """Запрещает абсолютный URL в пути шага.

    Путь шага целиком сочиняет LLM, а httpx игнорирует base_url, если получает
    абсолютный URL. Без этой проверки любая проверка base_url в use case
    обходится одной строкой в сгенерированном тесте, и заголовки воркспейса
    (включая Authorization) уезжают на произвольный хост.
    """
    if not isinstance(endpoint, str):
        raise UnsafeEndpointError(f"Путь шага должен быть строкой, получено {type(endpoint).__name__}")

    # Обратные слэши нормализуются браузерами и частью HTTP-стеков как прямые,
    # поэтому "\\evil.com" тоже должен считаться попыткой сменить хост.
    candidate = endpoint.strip().replace("\\", "/")
    if not candidate:
        raise UnsafeEndpointError("Пустой путь шага")

    parsed = urlparse(candidate)
    if parsed.scheme or parsed.netloc or candidate.startswith("//"):
        raise UnsafeEndpointError(f"Абсолютный URL в пути шага запрещен: {endpoint!r}")

    return candidate if candidate.startswith("/") else f"/{candidate}"


class HTTPClient:
    def __init__(self, base_url: str, headers: dict | None = None):
        self.headers = headers or {}
        self.base_url = base_url
        self.client = httpx.AsyncClient(
            base_url=base_url,
            headers=self.headers,
            # Редиректы выключены по умолчанию: целевой сервер иначе может увести
            # запрос вместе с заголовками воркспейса на внутренний адрес, минуя
            # проверку base_url в ExecuteTestUseCase.
            follow_redirects=config.EXECUTOR_FOLLOW_REDIRECTS,
            timeout=httpx.Timeout(connect=10.0, read=120.0, write=120.0, pool=30.0)
        )

    async def request(
            self,
            method: str,
            endpoint: str,
            *,
            params: dict = None,
            json_payload: dict | BaseModel = None,
            files=None,
            headers: dict | Headers = None,
            cookies: dict = None
    ):
        """Выполняет HTTP-запрос к целевому API."""
        # Второй рубеж: даже если вызывающий код забыл проверить путь, запрос
        # не должен уметь сменить хост.
        endpoint = ensure_relative_endpoint(endpoint)
        # Третий рубеж: DNS мог смениться с момента проверки base_url в use case.
        if config.EXECUTOR_REVALIDATE_EACH_REQUEST:
            await validate_target_url(self.base_url)
        try:
            proxy_headers = {str(k).lower(): v for k, v in dict(self.headers).items()}
            proxy_headers.update({str(k).lower(): v for k, v in dict(headers or {}).items()})
            proxy_headers.pop("content-length", None)
            proxy_headers.pop("host", None)
            if files is not None:
                proxy_headers.pop("content-type", None)

            json_data = None
            if json_payload:
                if hasattr(json_payload, "model_dump"):
                    json_data = json_payload.model_dump()
                elif isinstance(json_payload, dict):
                    json_data = json_payload
                else:
                    raise ValueError("json_payload должен быть dict или Pydantic-моделью")

            request_args = {
                "method": method,
                "url": endpoint,
                "params": params,
                "headers": proxy_headers,
                "cookies": cookies,
            }
            if json_data is not None:
                request_args["json"] = json_data
            if files is not None:
                request_args["files"] = files

            response = await self.client.request(**request_args)
            return response
        except httpx.RequestError as exc:
            logger.warning(
                "target_request_error method=%s url=%s error=%s",
                exc.request.method,
                exc.request.url,
                exc.__class__.__name__,
            )
            raise exc
        except httpx.HTTPStatusError as exc:
            logger.debug(
                "target_http_status method=%s url=%s status=%s",
                exc.request.method,
                exc.request.url,
                exc.response.status_code,
            )
            return exc.response
