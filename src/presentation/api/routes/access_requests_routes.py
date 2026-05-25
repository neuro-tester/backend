from fastapi import Depends
from fastapi_cache import FastAPICache
from fastapi_cache.decorator import cache

from src.application.use_cases.manage_access_requests import (
    CreateAccessRequestUseCase,
    GetAccessRequestUseCase,
    GetAccessRequestsUseCase,
    UpdateAccessRequestAdminCommentUseCase,
    UpdateAccessRequestStatusUseCase,
    UpdateAccessRequestUseCase,
)
from src.presentation.api.dependencies import (
    get_access_request_use_case,
    get_access_requests_use_case,
    get_create_access_request_use_case,
    get_current_admin,
    get_update_access_request_admin_comment_use_case,
    get_update_access_request_status_use_case,
    get_update_access_request_use_case,
)
from src.presentation.api.middlewares.routing_middleware import Router
from src.presentation.schemas.api_schemas.access_requests_schemas import (
    AccessRequestSchema,
    CreateAccessRequestSchema,
    UpdateAccessRequestAdminCommentSchema,
    UpdateAccessRequestSchema,
    UpdateAccessRequestStatusSchema,
)

router = Router(
    prefix="/access-requests",
    tags=["Заявки на доступ"],
)


@router.post("", response_model=AccessRequestSchema)
async def create_access_request(
        request: CreateAccessRequestSchema,
        use_case: CreateAccessRequestUseCase = Depends(get_create_access_request_use_case),
):
    result = await use_case.execute(request.to_command())
    await FastAPICache.clear(namespace="access_requests")
    return AccessRequestSchema.from_dto(result)


@router.get("", response_model=list[AccessRequestSchema])
@cache(expire=60, namespace="access_requests")
async def get_access_requests_list(
        current_user=Depends(get_current_admin),
        use_case: GetAccessRequestsUseCase = Depends(get_access_requests_use_case),
):
    requests = await use_case.execute()
    return [AccessRequestSchema.from_dto(request) for request in requests]


@router.get("/{request_id}", response_model=AccessRequestSchema)
@cache(expire=60, namespace="access_requests")
async def get_concrete_access_request(
        request_id: int,
        current_user=Depends(get_current_admin),
        use_case: GetAccessRequestUseCase = Depends(get_access_request_use_case),
):
    result = await use_case.execute(request_id)
    return AccessRequestSchema.from_dto(result)


@router.patch("/{request_id}", response_model=AccessRequestSchema)
async def update_access_request(
        request_id: int,
        request: UpdateAccessRequestSchema,
        current_user=Depends(get_current_admin),
        use_case: UpdateAccessRequestUseCase = Depends(get_update_access_request_use_case),
):
    result = await use_case.execute(request.to_command(request_id))
    await FastAPICache.clear(namespace="access_requests")
    return AccessRequestSchema.from_dto(result)


@router.patch("/{request_id}/status", response_model=AccessRequestSchema)
async def update_access_request_status(
        request_id: int,
        request: UpdateAccessRequestStatusSchema,
        current_user=Depends(get_current_admin),
        use_case: UpdateAccessRequestStatusUseCase = Depends(get_update_access_request_status_use_case),
):
    result = await use_case.execute(request.to_command(request_id))
    await FastAPICache.clear(namespace="access_requests")
    return AccessRequestSchema.from_dto(result)


@router.patch("/{request_id}/admin-comment", response_model=AccessRequestSchema)
async def update_access_request_admin_comment(
        request_id: int,
        request: UpdateAccessRequestAdminCommentSchema,
        current_user=Depends(get_current_admin),
        use_case: UpdateAccessRequestAdminCommentUseCase = Depends(get_update_access_request_admin_comment_use_case),
):
    result = await use_case.execute(request.to_command(request_id))
    await FastAPICache.clear(namespace="access_requests")
    return AccessRequestSchema.from_dto(result)
