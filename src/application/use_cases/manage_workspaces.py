from src.application.common.exceptions import NotFoundError
from src.application.dto.workspaces import WorkspaceData, WorkspaceUpdateCommand, WorkspaceUpdateData
from src.application.interfaces.repositories import IWorkspacesRepository


class GetWorkspaceUseCase:
    def __init__(self, workspaces: IWorkspacesRepository):
        self.workspaces = workspaces

    async def execute(self, user_id: int) -> WorkspaceData:
        workspace = await self.workspaces.get_by_user_id(user_id)
        if not workspace:
            raise NotFoundError("Workspace not found")
        return workspace


class UpdateWorkspaceUseCase:
    def __init__(self, workspaces: IWorkspacesRepository):
        self.workspaces = workspaces

    async def execute(self, command: WorkspaceUpdateCommand) -> WorkspaceData:
        workspace = await self.workspaces.update(
            command.user_id,
            WorkspaceUpdateData(
                base_url=command.base_url,
                headers=command.headers,
            ),
        )
        if not workspace:
            raise NotFoundError("Workspace not found")
        return workspace
