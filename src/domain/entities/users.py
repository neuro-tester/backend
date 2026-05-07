from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class User:
    """Пользователь системы."""

    id: int
    username: str
    email: str
    created_at: int
    updated_at: int

    def can_access_own_resource(self, resource_user_id: int) -> bool:
        """Проверяет доступ пользователя к собственному ресурсу."""
        return self.id == resource_user_id
