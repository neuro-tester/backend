import logging

import httpx
from pydantic import BaseModel
from starlette.datastructures import Headers

logger = logging.getLogger(__name__)


class HTTPClient:
    def __init__(self, base_url: str, headers: dict | None = None):
        self.headers = headers or {}
        self.client = httpx.AsyncClient(
            base_url=base_url,
            headers=self.headers,
            follow_redirects=True,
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

    async def get(self, endpoint: str, *, params=None, json_payload: dict | BaseModel = None, files=None,
                  headers: dict | Headers = None, cookies: dict = None):
        """Выполняет GET-запрос к целевому API."""
        response = await self.request("GET", endpoint, params=params, json_payload=json_payload, files=files,
                                      headers=headers, cookies=cookies)
        return response

    async def post(self, endpoint: str, *, params=None, json_payload: dict | BaseModel = None, files=None,
                   headers: dict | Headers = None, cookies: dict = None):
        """Выполняет POST-запрос к целевому API."""
        response = await self.request("POST", endpoint, params=params, json_payload=json_payload, files=files,
                                      headers=headers, cookies=cookies)
        return response

    async def put(self, endpoint: str, *, params=None, json_payload: dict | BaseModel = None, files=None,
                  headers: dict | Headers = None, cookies: dict = None):
        """Выполняет PUT-запрос к целевому API."""
        response = await self.request("PUT", endpoint, params=params, json_payload=json_payload, files=files,
                                      headers=headers, cookies=cookies)
        return response

    async def patch(self, endpoint: str, *, params=None, json_payload: dict | BaseModel = None, files=None,
                    headers: dict | Headers = None, cookies: dict = None):
        """Выполняет PATCH-запрос к целевому API."""
        response = await self.request("PATCH", endpoint, params=params, json_payload=json_payload, files=files,
                                      headers=headers, cookies=cookies)
        return response

    async def delete(self, endpoint: str, *, params=None, json_payload: dict | BaseModel = None, files=None,
                     headers: dict | Headers = None, cookies: dict = None):
        """Удаляет ресурс и возвращает удаленные данные."""
        response = await self.request("DELETE", endpoint, params=params, json_payload=json_payload, files=files,
                                      headers=headers, cookies=cookies)
        return response
