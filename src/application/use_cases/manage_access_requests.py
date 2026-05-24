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
from src.application.interfaces.repositories import IAccessRequestsRepository


class CreateAccessRequestUseCase:
    def __init__(self, access_requests: IAccessRequestsRepository):
        self.access_requests = access_requests

    async def execute(self, command: CreateAccessRequestCommand) -> AccessRequestData:
        """
        Создает заявку на покупку доступа к системе.

        Args:
            command: Данные публичной формы обратной связи.

        Returns:
            Созданная заявка.
        """
        return await self.access_requests.create(
            AccessRequestCreateData(
                name=command.name,
                company=command.company,
                email=command.email,
                phone=command.phone,
                format=command.format,
                comment=command.comment,
            )
        )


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
