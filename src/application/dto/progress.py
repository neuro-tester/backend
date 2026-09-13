"""События текущей генерации изолированы контекстом асинхронного запроса."""

from contextvars import ContextVar
from collections.abc import Callable

progress_sink: ContextVar[Callable[[dict], None] | None] = ContextVar("progress_sink", default=None)


def report_progress(stage: str, detail: str = "") -> None:
    sink = progress_sink.get()
    if sink is not None:
        sink({"event": "progress", "stage": stage, "detail": detail})
