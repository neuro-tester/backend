from abc import ABC, abstractmethod
from typing import Any

from src.application.dto.files import StoredFile
from src.application.dto.tests import CreateTestData, SavedTest
from src.application.dto.users import UserCreateData, UserCredentials, UserData, UserUpdateData


class IUsersRepository(ABC):
    @abstractmethod
    async def get_all(self) -> list[UserData]:
        """Возвращает всех пользователей."""

    @abstractmethod
    async def get_by_id(self, user_id: int) -> UserData | None:
        """Возвращает пользователя по идентификатору."""

    @abstractmethod
    async def get_by_email(self, email: str) -> UserCredentials | None:
        """Возвращает пользователя по email."""

    @abstractmethod
    async def create(self, user: UserCreateData) -> int:
        """Создает пользователя и возвращает его идентификатор."""

    @abstractmethod
    async def update(self, user_id: int, user: UserUpdateData) -> UserData | None:
        """Обновляет данные пользователя."""

    @abstractmethod
    async def delete(self, user_id: int) -> UserData | None:
        """Удаляет пользователя."""


class IUserFilesRepository(ABC):
    @abstractmethod
    async def get_by_user_id(self, user_id: int) -> list[StoredFile]:
        """Возвращает файлы, принадлежащие пользователю."""

    @abstractmethod
    async def save(self, user_id: int, filename: str, file_url: str, giga_file_id: str) -> StoredFile:
        """Сохраняет метаданные загруженного файла."""

    @abstractmethod
    async def delete(self, file_key: str) -> StoredFile | None:
        """Удаляет метаданные файла по ключу файла."""

    @abstractmethod
    async def get_raws_by_user_id(self, user_id: int) -> list[bytes]:
        """Возвращает содержимое файлов пользователя."""


class ITestsRepository(ABC):
    @abstractmethod
    async def create(self, test_data: CreateTestData) -> SavedTest:
        """Сохраняет сгенерированные тестовые данные."""

    @abstractmethod
    async def get(self, test_id: str) -> SavedTest | None:
        """Возвращает сохраненный тест по идентификатору."""

    @abstractmethod
    async def get_by_user_id(self, user_id: int) -> list[SavedTest]:
        """Возвращает тесты, принадлежащие пользователю."""

    @abstractmethod
    async def update(self, test_id: str, test: dict[str, Any]) -> SavedTest | None:
        """Обновляет тестовые данные."""

    @abstractmethod
    async def delete(self, test_id: str) -> SavedTest | None:
        """Удаляет сохраненный тест."""
