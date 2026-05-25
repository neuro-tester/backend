from fastapi import Depends
from fastapi_cache import FastAPICache
from fastapi_cache.decorator import cache

from src.application.common.exceptions import PermissionDeniedError
from src.application.use_cases.manage_workspaces import GetWorkspaceUseCase, UpdateWorkspaceUseCase
from src.presentation.api.dependencies import (
    get_current_user,
    get_update_workspace_use_case,
    get_workspace_use_case,
)
from src.presentation.api.middlewares.routing_middleware import Router
from src.presentation.schemas.api_schemas.workspaces_schemas import UpdateWorkspaceSchema, WorkspaceSchema

router = Router(
    prefix="/users",
    tags=["Рабочие пространства"]
)


@router.get("/{user_id}/workspace", response_model=WorkspaceSchema)
@cache(expire=60, namespace="workspaces")
async def get_workspace(
        user_id: int,
        current_user=Depends(get_current_user),
        use_case: GetWorkspaceUseCase = Depends(get_workspace_use_case),
):
    if not current_user.can_access_own_resource(user_id):
        raise PermissionDeniedError("Нет доступа к рабочему пространству")
    workspace = await use_case.execute(user_id)
    return WorkspaceSchema.from_dto(workspace)


@router.patch("/{user_id}/workspace", response_model=WorkspaceSchema)
async def update_workspace(
        user_id: int,
        workspace: UpdateWorkspaceSchema,
        current_user=Depends(get_current_user),
        use_case: UpdateWorkspaceUseCase = Depends(get_update_workspace_use_case),
):
    if not current_user.can_access_own_resource(user_id):
        raise PermissionDeniedError("Нет доступа к рабочему пространству")
    updated_workspace = await use_case.execute(workspace.to_command(user_id))
    await FastAPICache.clear(namespace="workspaces")
    return WorkspaceSchema.from_dto(updated_workspace)
