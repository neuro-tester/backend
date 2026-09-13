import asyncio
import json

import pytest
from pydantic import BaseModel
from src.application.common.exceptions import GenerationError
from src.application.dto.progress import report_progress, progress_sink
from src.presentation.generation_stream import generation_stream


class Result(BaseModel):
    test_id: str = "test"


async def collect(operation):
    response = generation_stream(operation)
    return [json.loads(frame.removeprefix("data: ")) async for frame in response.body_iterator]


@pytest.mark.asyncio
async def test_real_stage_order_and_result():
    async def operation():
        for stage in ("context", "planning", "scenarios", "assembly", "validation", "saving"):
            report_progress(stage)
            await asyncio.sleep(0)
        return Result()
    events = await collect(operation)
    assert [event["stage"] for event in events[:-1]] == ["context", "planning", "scenarios", "assembly", "validation", "saving"]
    assert events[-1] == {"event": "result", "data": {"test_id": "test"}}
    assert progress_sink.get() is None


@pytest.mark.asyncio
async def test_parallel_requests_keep_their_progress():
    async def operation(stage):
        report_progress(stage)
        await asyncio.sleep(0)
        return Result()
    left, right = await asyncio.gather(collect(lambda: operation("left")), collect(lambda: operation("right")))
    assert left[0]["stage"] == "left"
    assert right[0]["stage"] == "right"


@pytest.mark.asyncio
async def test_application_error_has_no_success_event():
    async def operation():
        raise GenerationError("Проверка не пройдена")
    assert await collect(operation) == [{"event": "error", "detail": "Проверка не пройдена"}]


@pytest.mark.asyncio
async def test_unexpected_error_hides_internal_details():
    async def operation():
        raise RuntimeError("private-provider-data")
    events = await collect(operation)
    assert events[0]["event"] == "error"
    assert "private-provider-data" not in events[0]["detail"]


@pytest.mark.asyncio
async def test_disconnect_cancels_generation():
    cancelled = asyncio.Event()
    async def operation():
        report_progress("context")
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.set()
    iterator = generation_stream(operation).body_iterator
    await anext(iterator)
    await iterator.aclose()
    assert cancelled.is_set()
