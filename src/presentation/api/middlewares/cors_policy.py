"""Совместимый импорт политики CORS из presentation-слоя."""

from src.presentation.cors_policy import allowed_origins, is_allowed_cors_origin


__all__ = ["allowed_origins", "is_allowed_cors_origin"]
