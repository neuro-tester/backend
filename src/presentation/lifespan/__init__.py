from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.presentation.lifespan.app_creator import AppCreator

__all__ = [
    "AppCreator",
]


def __getattr__(name: str):
    """Не загружает все роуты при импорте отдельного lifespan-модуля."""
    if name == "AppCreator":
        from src.presentation.lifespan.app_creator import AppCreator

        return AppCreator
    raise AttributeError(name)
