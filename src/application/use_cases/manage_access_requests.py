import logging

from src.application.common.exceptions import NotFoundError
from src.application.dto.access_requests import (
    AccessRequestCreateData,
    AccessRequestData,
    AccessRequestUpdateData,
    CreateAccessRequestCommand,
    UpdateAccessRequestAdminCommentCommand,
    UpdateAccessRequestCommand,
    UpdateAccessRequestStatusCommand,
)
from src.application.interfaces.notifications import INotificationService
from src.application.interfaces.repositories import IAccessRequestsRepository

logger = logging.getLogger(__name__)


class CreateAccessRequestUseCase:
    def __init__(
            self,
            access_requests: IAccessRequestsRepository,
            notifications: INotificationService | None = None,
    ):
        self.access_requests = access_requests
        self.notifications = notifications

    async def execute(self, command: CreateAccessRequestCommand) -> AccessRequestData:
        """
        Создает заявку на покупку доступа к системе.

        Args:
            command: Данные публичной формы обратной связи.

        Returns:
            Созданная заявка.
        """
        created = await self.access_requests.create(
            AccessRequestCreateData(
                name=command.name,
                company=command.company,
                email=command.email,
                phone=command.phone,
                format=command.format,
                comment=command.comment,
            )
        )
        if self.notifications is not None:
            try:
                await self.notifications.send_access_request_created(created)
            except Exception:
                logger.exception("Failed to send Telegram notification for access request %s", created.id)
        return created


class GetAccessRequestsUseCase:
    def __init__(self, access_requests: IAccessRequestsRepository):
        self.access_requests = access_requests

    async def execute(self) -> list[AccessRequestData]:
        """
        Возвращает список всех заявок на доступ.

        Returns:
            Список заявок.
        """
        return await self.access_requests.get_all()


class GetAccessRequestUseCase:
    def __init__(self, access_requests: IAccessRequestsRepository):
        self.access_requests = access_requests

    async def execute(self, request_id: int) -> AccessRequestData:
        """
        Возвращает заявку по идентификатору.

        Args:
            request_id: Идентификатор заявки.

        Returns:
            Найденная заявка.
        """
        request = await self.access_requests.get_by_id(request_id)
        if not request:
            raise NotFoundError("Access request not found")
        return request


class UpdateAccessRequestUseCase:
    def __init__(self, access_requests: IAccessRequestsRepository):
        self.access_requests = access_requests

    async def execute(self, command: UpdateAccessRequestCommand) -> AccessRequestData:
        """
        Редактирует заявку на доступ.

        Args:
            command: Идентификатор заявки и обновляемые поля.

        Returns:
            Актуальная заявка.
        """
        request = await self.access_requests.update(
            command.request_id,
            AccessRequestUpdateData(
                name=command.name,
                company=command.company,
                email=command.email,
                phone=command.phone,
                format=command.format,
                comment=command.comment,
                status=command.status,
                admin_comment=command.admin_comment,
            ),
        )
        if not request:
            raise NotFoundError("Access request not found")
        return request


class UpdateAccessRequestStatusUseCase:
    def __init__(self, access_requests: IAccessRequestsRepository):
        self.access_requests = access_requests

    async def execute(self, command: UpdateAccessRequestStatusCommand) -> AccessRequestData:
        """
        Меняет статус заявки.

        Args:
            command: Идентификатор заявки и новый статус.

        Returns:
            Актуальная заявка.
        """
        request = await self.access_requests.update(
            command.request_id,
            AccessRequestUpdateData(status=command.status),
        )
        if not request:
            raise NotFoundError("Access request not found")
        return request


class UpdateAccessRequestAdminCommentUseCase:
    def __init__(self, access_requests: IAccessRequestsRepository):
        self.access_requests = access_requests

    async def execute(self, command: UpdateAccessRequestAdminCommentCommand) -> AccessRequestData:
        """
        Обновляет внутренний комментарий администратора.

        Args:
            command: Идентификатор заявки и комментарий администратора.

        Returns:
            Актуальная заявка.
        """
        request = await self.access_requests.update(
            command.request_id,
            AccessRequestUpdateData(admin_comment=command.admin_comment),
        )
        if not request:
            raise NotFoundError("Access request not found")
        return request
