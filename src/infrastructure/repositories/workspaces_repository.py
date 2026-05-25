from dataclasses import asdict

from sqlalchemy import insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dto.workspaces import WorkspaceCreateData, WorkspaceData, WorkspaceUpdateData
from src.application.interfaces.repositories import IWorkspacesRepository
from src.infrastructure.database import Workspaces
from src.infrastructure.database.session_manager import database_manager


class WorkspacesRepository(IWorkspacesRepository):
    @staticmethod
    def _to_workspace_data(workspace: Workspaces) -> WorkspaceData:
        return WorkspaceData(
            id=workspace.id,
            user_id=workspace.user_id,
            base_url=workspace.base_url or "",
            headers=workspace.headers or {},
            created_at=workspace.created_at,
            updated_at=workspace.updated_at,
        )

    @staticmethod
    @database_manager
    async def create(workspace: WorkspaceCreateData, session: AsyncSession = None) -> WorkspaceData:
        result = await session.execute(
            insert(Workspaces)
            .values(**asdict(workspace))
            .returning(Workspaces)
        )
        await session.commit()
        return WorkspacesRepository._to_workspace_data(result.scalar_one())

    @staticmethod
    @database_manager
    async def get_by_user_id(user_id: int, session: AsyncSession = None) -> WorkspaceData | None:
        result = await session.execute(
            select(Workspaces)
            .where(Workspaces.user_id == user_id)
        )
        if workspace := result.scalar_one_or_none():
            return WorkspacesRepository._to_workspace_data(workspace)
        return None

    @staticmethod
    @database_manager
    async def update(user_id: int, workspace: WorkspaceUpdateData, session: AsyncSession = None) -> WorkspaceData | None:
        values = {key: value for key, value in asdict(workspace).items() if value is not None}
        if not values:
            return await WorkspacesRepository.get_by_user_id(user_id)

        result = await session.execute(
            update(Workspaces)
            .values(**values)
            .where(Workspaces.user_id == user_id)
            .returning(Workspaces)
        )
        await session.commit()
        if updated_workspace := result.scalar_one_or_none():
            return WorkspacesRepository._to_workspace_data(updated_workspace)
        return None
