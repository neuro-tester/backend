from fastapi import Depends, HTTPException

from src.api.dependencies import get_users_service
from src.api.middlewares.routing_middleware import Router
from src.schemas.api_schemas.users_schemas import UpdateUserSchema, FullUserSchema
from src.services.users_service import UsersService

router = Router(
    prefix="/users",
    tags=["Пользователи"]
)


@router.get("", response_model=list[FullUserSchema])
async def get_users_list(users_service: UsersService = Depends(get_users_service)):
    return await users_service.get_all()


@router.get("/{user_id}", response_model=FullUserSchema)
async def get_concrete_user(
        user_id: int,
        users_service: UsersService = Depends(get_users_service)
):
    if result := await users_service.get(user_id):
        return result
    raise HTTPException(status_code=404, detail="User not found")


@router.patch("/{user_id}", response_model=FullUserSchema)
async def update_user_info(
        user_id: int,
        user: UpdateUserSchema,
        users_service: UsersService = Depends(get_users_service)
):
    if result := await users_service.update(user_id, user):
        return result
    raise HTTPException(status_code=404, detail="User not found")


@router.delete("/{user_id}", response_model=FullUserSchema)
async def delete_user(
        user_id: int,
        users_service: UsersService = Depends(get_users_service)
):
    if result := await users_service.delete(user_id):
        return result
    raise HTTPException(status_code=404, detail="User not found")