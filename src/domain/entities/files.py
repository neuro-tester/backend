from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class UserFile:
    """Файл пользователя, доступный для генерации тестов."""

    id: int
    user_id: int
    filename: str
    file_url: str
    giga_file_id: str
    created_at: int

    def belongs_to(self, user_id: int) -> bool:
        """Проверяет принадлежность файла пользователю."""
        return self.user_id == user_id
