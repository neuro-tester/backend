from dataclasses import asdict

from sqlalchemy import insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dto.access_requests import AccessRequestCreateData, AccessRequestData, AccessRequestUpdateData
from src.application.interfaces.repositories import IAccessRequestsRepository
from src.infrastructure.database import AccessRequests
from src.infrastructure.database.session_manager import database_manager


class AccessRequestsRepository(IAccessRequestsRepository):
    @staticmethod
    def _to_access_request_data(request) -> AccessRequestData:
        """Преобразует ORM-модель или mapping заявки в DTO."""
        return AccessRequestData(
            id=request.id,
            name=request.name,
            company=request.company,
            email=request.email,
            phone=request.phone,
            format=request.format,
            comment=request.comment,
            status=request.status,
            admin_comment=request.admin_comment,
            created_at=request.created_at,
            updated_at=request.updated_at,
        )

    @staticmethod
    @database_manager
    async def create(request: AccessRequestCreateData, session: AsyncSession = None) -> AccessRequestData:
        """
        Создает заявку на доступ и возвращает ее актуальные данные.

        Args:
            request: Данные формы обратной связи.
            session: Асинхронная сессия PostgreSQL.

        Returns:
            Созданная заявка.
        """
        result = await session.execute(
            insert(AccessRequests)
            .values(**asdict(request))
            .returning(AccessRequests)
        )
        await session.commit()
        return AccessRequestsRepository._to_access_request_data(result.scalar_one())

    @staticmethod
    @database_manager
    async def get_all(session: AsyncSession = None) -> list[AccessRequestData]:
        """
        Возвращает все заявки на доступ.

        Args:
            session: Асинхронная сессия PostgreSQL.

        Returns:
            Список заявок.
        """
        result = await session.execute(
            select(AccessRequests)
            .order_by(AccessRequests.created_at.desc())
        )
        return [AccessRequestsRepository._to_access_request_data(request) for request in result.scalars().all()]

    @staticmethod
    @database_manager
    async def get_by_id(request_id: int, session: AsyncSession = None) -> AccessRequestData | None:
        """
        Возвращает заявку по идентификатору.

        Args:
            request_id: Идентификатор заявки.
            session: Асинхронная сессия PostgreSQL.

        Returns:
            Заявка или None, если запись не найдена.
        """
        result = await session.execute(
            select(AccessRequests)
            .where(AccessRequests.id == request_id)
        )
        if request := result.scalar_one_or_none():
            return AccessRequestsRepository._to_access_request_data(request)
        return None

    @staticmethod
    @database_manager
    async def update(
            request_id: int,
            request: AccessRequestUpdateData,
            session: AsyncSession = None,
    ) -> AccessRequestData | None:
        """
        Обновляет заявку и возвращает ее актуальные данные.

        Args:
            request_id: Идентификатор заявки.
            request: Набор обновляемых полей; значения None игнорируются.
            session: Асинхронная сессия PostgreSQL.

        Returns:
            Актуальная заявка или None, если запись не найдена.
        """
        values = {key: value for key, value in asdict(request).items() if value is not None}
        if not values:
            return await AccessRequestsRepository.get_by_id(request_id)

        result = await session.execute(
            update(AccessRequests)
            .values(**values)
            .where(AccessRequests.id == request_id)
            .returning(AccessRequests)
        )
        await session.commit()
        if updated_request := result.scalar_one_or_none():
            return AccessRequestsRepository._to_access_request_data(updated_request)
        return None
