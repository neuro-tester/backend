import logging
from dataclasses import asdict

from sqlalchemy import insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dto.access_requests import AccessRequestCreateData, AccessRequestData, AccessRequestUpdateData
from src.application.interfaces.repositories import IAccessRequestsRepository
from src.infrastructure.database import AccessRequests
from src.infrastructure.database.session_manager import database_manager

logger = logging.getLogger(__name__)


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
        created = result.scalar_one()
        logger.debug("postgres_access_request_create request_id=%s email=%s", created.id, created.email)
        return AccessRequestsRepository._to_access_request_data(created)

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
        rows = result.scalars().all()
        logger.debug("postgres_access_requests_get_all count=%s", len(rows))
        return [AccessRequestsRepository._to_access_request_data(request) for request in rows]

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
            logger.debug("postgres_access_request_get_found request_id=%s", request_id)
            return AccessRequestsRepository._to_access_request_data(request)
        logger.debug("postgres_access_request_get_missing request_id=%s", request_id)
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
            logger.debug("postgres_access_request_update_noop request_id=%s", request_id)
            return await AccessRequestsRepository.get_by_id(request_id)

        logger.debug("postgres_access_request_update request_id=%s fields=%s", request_id, sorted(values.keys()))
        result = await session.execute(
            update(AccessRequests)
            .values(**values)
            .where(AccessRequests.id == request_id)
            .returning(AccessRequests)
        )
        await session.commit()
        if updated_request := result.scalar_one_or_none():
            logger.debug("postgres_access_request_update_found request_id=%s", request_id)
            return AccessRequestsRepository._to_access_request_data(updated_request)
        logger.debug("postgres_access_request_update_missing request_id=%s", request_id)
        return None
