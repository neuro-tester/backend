from abc import ABC, abstractmethod
from typing import Any

from src.application.dto.access_requests import AccessRequestCreateData, AccessRequestData, AccessRequestUpdateData
from src.application.dto.files import StoredFile
from src.application.dto.tests import CreateTestData, SavedTest
from src.application.dto.users import UserCreateData, UserCredentials, UserData, UserUpdateData
from src.application.dto.workspaces import WorkspaceCreateData, WorkspaceData, WorkspaceUpdateData


class IAccessRequestsRepository(ABC):
    @abstractmethod
    async def create(self, request: AccessRequestCreateData) -> AccessRequestData:
        """
        Создает заявку на покупку доступа к системе.

        Args:
            request: Данные формы обратной связи.

        Returns:
            Созданная заявка.
        """

    @abstractmethod
    async def get_all(self) -> list[AccessRequestData]:
        """
        Возвращает все заявки на доступ.

        Returns:
            Список заявок.
        """

    @abstractmethod
    async def get_by_id(self, request_id: int) -> AccessRequestData | None:
        """
        Возвращает заявку по идентификатору.

        Args:
            request_id: Идентификатор заявки.

        Returns:
            Данные заявки или None, если запись не найдена.
        """

    @abstractmethod
    async def update(self, request_id: int, request: AccessRequestUpdateData) -> AccessRequestData | None:
        """
        Обновляет заявку на доступ.

        Args:
            request_id: Идентификатор заявки.
            request: Набор обновляемых полей.

        Returns:
            Актуальная заявка или None, если запись не найдена.
        """


class IUsersRepository(ABC):
    @abstractmethod
    async def get_all(self) -> list[UserData]:
        """
        Возвращает всех пользователей.

        Returns:
            Список публичных DTO пользователей.
        """

    @abstractmethod
    async def get_by_id(self, user_id: int) -> UserData | None:
        """
        Возвращает пользователя по идентификатору.

        Args:
            user_id: Идентификатор пользователя.

        Returns:
            Публичные данные пользователя или None, если запись не найдена.
        """

    @abstractmethod
    async def get_by_email(self, email: str) -> UserCredentials | None:
        """
        Возвращает учетные данные пользователя по email.

        Args:
            email: Email пользователя.

        Returns:
            DTO учетных данных пользователя или None, если запись не найдена.
        """

    @abstractmethod
    async def create(self, user: UserCreateData) -> int:
        """
        Создает пользователя.

        Args:
            user: Данные для создания пользователя.

        Returns:
            Идентификатор созданного пользователя.
        """

    @abstractmethod
    async def update(self, user_id: int, user: UserUpdateData) -> UserData | None:
        """
        Обновляет данные пользователя.

        Args:
            user_id: Идентификатор пользователя.
            user: Набор обновляемых полей пользователя.

        Returns:
            Актуальные публичные данные пользователя или None, если запись не найдена.
        """

    @abstractmethod
    async def delete(self, user_id: int) -> UserData | None:
        """
        Удаляет пользователя.

        Args:
            user_id: Идентификатор пользователя.

        Returns:
            Публичные данные удаленного пользователя или None, если запись не найдена.
        """


class IUserFilesRepository(ABC):
    @abstractmethod
    async def get_by_user_id(self, user_id: int) -> list[StoredFile]:
        """
        Возвращает файлы, принадлежащие пользователю.

        Args:
            user_id: Идентификатор владельца файлов.

        Returns:
            Список DTO с метаданными файлов пользователя.
        """

    @abstractmethod
    async def get_by_file_key(self, file_key: str) -> StoredFile | None:
        """
        Возвращает файл по уникальному ключу.

        Args:
            file_key: Уникальный ключ файла.

        Returns:
            Метаданные файла или None, если запись не найдена.
        """

    @abstractmethod
    async def save(self, user_id: int, filename: str, file_key: str, file_url: str, giga_file_id: str) -> StoredFile:
        """
        Сохраняет метаданные загруженного файла.

        Args:
            user_id: Идентификатор владельца файла.
            filename: Исходное имя загруженного файла.
            file_key: Уникальный ключ файла.
            file_url: URL файла в объектном хранилище.
            giga_file_id: Идентификатор файла в LLM-хранилище.

        Returns:
            Метаданные сохраненного файла.
        """

    @abstractmethod
    async def delete(self, file_key: str) -> StoredFile | None:
        """
        Удаляет метаданные файла по ключу файла.

        Args:
            file_key: Ключ или имя файла.

        Returns:
            Метаданные удаленного файла или None, если запись не найдена.
        """

    @abstractmethod
    async def get_raws_by_user_id(self, user_id: int) -> list[bytes]:
        """
        Возвращает содержимое файлов пользователя.

        Args:
            user_id: Идентификатор владельца файлов.

        Returns:
            Список байтовых представлений файлов пользователя.
        """


class IWorkspacesRepository(ABC):
    @abstractmethod
    async def create(self, workspace: WorkspaceCreateData) -> WorkspaceData:
        """
        Создает рабочее пространство пользователя.

        Args:
            workspace: Данные рабочего пространства.

        Returns:
            Созданное рабочее пространство.
        """

    @abstractmethod
    async def get_by_user_id(self, user_id: int) -> WorkspaceData | None:
        """
        Возвращает рабочее пространство пользователя.

        Args:
            user_id: Идентификатор владельца.

        Returns:
            Рабочее пространство или None, если запись не найдена.
        """

    @abstractmethod
    async def update(self, user_id: int, workspace: WorkspaceUpdateData) -> WorkspaceData | None:
        """
        Обновляет настройки рабочего пространства.

        Args:
            user_id: Идентификатор владельца.
            workspace: Обновляемые поля.

        Returns:
            Актуальное рабочее пространство или None, если запись не найдена.
        """


class ITestsRepository(ABC):
    @abstractmethod
    async def create(self, test_data: CreateTestData) -> SavedTest:
        """
        Сохраняет сгенерированные тестовые данные.

        Args:
            test_data: Данные пользователя, названия и тела теста.

        Returns:
            Созданный сохраненный тест.
        """

    @abstractmethod
    async def get(self, test_id: str) -> SavedTest | None:
        """
        Возвращает сохраненный тест по идентификатору.

        Args:
            test_id: Строковый идентификатор теста.

        Returns:
            Найденный сохраненный тест или None, если запись не найдена.
        """

    @abstractmethod
    async def get_by_user_id(self, user_id: int) -> list[SavedTest]:
        """
        Возвращает тесты, принадлежащие пользователю.

        Args:
            user_id: Идентификатор владельца тестов.

        Returns:
            Список сохраненных тестов пользователя.
        """

    @abstractmethod
    async def update(self, test_id: str, test: dict[str, Any]) -> SavedTest | None:
        """
        Обновляет тестовые данные.

        Args:
            test_id: Строковый идентификатор теста.
            test: Новая структура e2e-теста.

        Returns:
            Обновленный сохраненный тест или None, если запись не найдена.
        """

    @abstractmethod
    async def rename(self, test_id: str, test_name: str) -> SavedTest | None:
        """
        Переименовывает сохраненный тест.

        Args:
            test_id: Строковый идентификатор теста.
            test_name: Новое название теста.

        Returns:
            Сохраненный тест с обновленным названием или None, если запись не найдена.
        """

    @abstractmethod
    async def delete(self, test_id: str) -> SavedTest | None:
        """
        Удаляет сохраненный тест.

        Args:
            test_id: Строковый идентификатор теста.

        Returns:
            Удаленный сохраненный тест или None, если запись не найдена.
        """

    @abstractmethod
    async def update_execution_result(self, test_id: str, execution_result: dict) -> SavedTest | None:
        """Сохраняет результат выполнения теста в test и execution_results."""
