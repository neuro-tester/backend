class ApplicationError(Exception):
    """Базовая ошибка прикладного слоя."""


class NotFoundError(ApplicationError):
    """Возникает, когда запрошенный прикладной ресурс не найден."""


class PermissionDeniedError(ApplicationError):
    """Возникает, когда пользователь не может выполнить операцию над ресурсом."""


class GenerationError(ApplicationError):
    """Возникает, когда генерация завершилась технической ошибкой."""


class ModelProviderUnavailable(GenerationError):
    """Провайдер модели нельзя использовать с текущими настройками."""


class EmptyGenerationError(NotFoundError):
    """Возникает, когда агент не нашел релевантных маршрутов для генерации."""
