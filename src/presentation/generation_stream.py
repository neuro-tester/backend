"""Поток этапов и результата без повторного запуска при потере соединения."""

import asyncio
import json
import logging
from contextlib import suppress

from openai import APIError
from starlette.responses import StreamingResponse
from src.application.common.exceptions import ApplicationError
from src.application.dto.progress import progress_sink
from src.presentation.lifespan.app_exceptions import MODEL_PROVIDER_ERROR_MESSAGE

logger = logging.getLogger(__name__)


def generation_stream(operation):
    async def events():
        queue = asyncio.Queue()

        async def run():
            token = progress_sink.set(queue.put_nowait)
            try:
                result = await operation()
                queue.put_nowait({"event": "result", "data": result.model_dump(mode="json")})
            except ApplicationError as error:
                queue.put_nowait({"event": "error", "detail": str(error)})
            except APIError as error:
                logger.warning(
                    "generation_stream_provider_failed error=%s provider_status=%s",
                    type(error).__name__,
                    getattr(error, "status_code", None),
                )
                queue.put_nowait({"event": "error", "detail": MODEL_PROVIDER_ERROR_MESSAGE})
            except Exception:
                logger.exception("generation_stream_failed")
                queue.put_nowait({"event": "error", "detail": "Не удалось завершить генерацию. Попробуйте ещё раз."})
            finally:
                progress_sink.reset(token)

        task = asyncio.create_task(run())
        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                except TimeoutError:
                    yield ": keep-alive\n\n"
                    continue
                yield "data: " + json.dumps(event, ensure_ascii=False) + "\n\n"
                if event["event"] in {"result", "error"}:
                    break
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    return StreamingResponse(events(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no",
    })
