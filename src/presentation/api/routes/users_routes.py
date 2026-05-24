from fastapi import Depends

from src.application.common.exceptions import PermissionDeniedError
from src.application.use_cases.manage_users import DeleteUserUseCase, GetUserUseCase, GetUsersUseCase, UpdateUserUseCase
from src.presentation.api.dependencies import (
    get_delete_user_use_case,
    get_current_admin,
    get_current_user,
    get_update_user_use_case,
    get_user_use_case,
    get_users_use_case,
)
from src.presentation.api.middlewares.routing_middleware import Router
from src.presentation.schemas.api_schemas.users_schemas import UpdateUserSchema, FullUserSchema

router = Router(
    prefix="/users",
    tags=["Пользователи"]
)


@router.get("", response_model=list[FullUserSchema])
async def get_users_list(
        current_user=Depends(get_current_admin),
        use_case: GetUsersUseCase = Depends(get_users_use_case),
):
    users = await use_case.execute()
    return [FullUserSchema.from_dto(user) for user in users]


@router.get("/{user_id}", response_model=FullUserSchema)
async def get_concrete_user(
        user_id: int,
        current_user=Depends(get_current_user),
        use_case: GetUserUseCase = Depends(get_user_use_case)
):
    if not current_user.can_access_own_resource(user_id):
        raise PermissionDeniedError("Нет доступа к пользователю")
    result = await use_case.execute(user_id)
    return FullUserSchema.from_dto(result)


@router.patch("/{user_id}", response_model=FullUserSchema)
async def update_user_info(
        user_id: int,
        user: UpdateUserSchema,
        current_user=Depends(get_current_user),
        use_case: UpdateUserUseCase = Depends(get_update_user_use_case)
):
    if not current_user.can_access_own_resource(user_id):
        raise PermissionDeniedError("Нет доступа к пользователю")
    if user.role and not current_user.is_admin():
        raise PermissionDeniedError("Только администратор может менять роль пользователя")
    result = await use_case.execute(user.to_command(user_id))
    return FullUserSchema.from_dto(result)


@router.delete("/{user_id}", response_model=FullUserSchema)
async def delete_user(
        user_id: int,
        current_user=Depends(get_current_user),
        use_case: DeleteUserUseCase = Depends(get_delete_user_use_case)
):
    if not current_user.can_access_own_resource(user_id):
        raise PermissionDeniedError("Нет доступа к пользователю")
    result = await use_case.execute(user_id)
    return FullUserSchema.from_dto(result)
