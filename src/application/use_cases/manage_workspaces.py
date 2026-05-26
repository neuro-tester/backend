import logging

from src.application.common.exceptions import NotFoundError
from src.application.dto.workspaces import WorkspaceData, WorkspaceUpdateCommand, WorkspaceUpdateData
from src.application.interfaces.repositories import IWorkspacesRepository

logger = logging.getLogger(__name__)


class GetWorkspaceUseCase:
    def __init__(self, workspaces: IWorkspacesRepository):
        self.workspaces = workspaces

    async def execute(self, user_id: int) -> WorkspaceData:
        workspace = await self.workspaces.get_by_user_id(user_id)
        if not workspace:
            logger.info("workspace_get_not_found user_id=%s", user_id)
            raise NotFoundError("Workspace not found")
        logger.info("workspace_get_completed user_id=%s workspace_id=%s", user_id, workspace.id)
        return workspace


class UpdateWorkspaceUseCase:
    def __init__(self, workspaces: IWorkspacesRepository):
        self.workspaces = workspaces

    async def execute(self, command: WorkspaceUpdateCommand) -> WorkspaceData:
        logger.info(
            "workspace_update_started user_id=%s has_base_url=%s headers_count=%s",
            command.user_id,
            command.base_url is not None,
            len(command.headers or {}),
        )
        workspace = await self.workspaces.update(
            command.user_id,
            WorkspaceUpdateData(
                base_url=command.base_url,
                headers=command.headers,
            ),
        )
        if not workspace:
            logger.info("workspace_update_not_found user_id=%s", command.user_id)
            raise NotFoundError("Workspace not found")
        logger.info("workspace_update_completed user_id=%s workspace_id=%s", command.user_id, workspace.id)
        return workspace
