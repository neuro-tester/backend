from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from src.schemas.api_schemas.users_schemas import UpdateUserSchema
from src.services.users_service import UsersService

from src.api.dependencies import get_users_service

router = APIRouter(
    prefix="/users",
    tags=["Пользователи"]
)


@router.get("")
async def get_users_list(users_service: UsersService = Depends(get_users_service)):
    return await users_service.get_all()


@router.get("/{user_id}")
async def get_concrete_user(
        user_id: int,
        users_service: UsersService = Depends(get_users_service)
):
    if result := await users_service.get(user_id):
        return result
    raise HTTPException(status_code=404, detail="User not found")


@router.get("/{user_id}/files")
async def upload_file(
        user_id: int,
        users_service: UsersService = Depends(get_users_service)
):
    return await users_service.get_files(user_id)


@router.post("/{user_id}/files")
async def upload_file(
        user_id: int,
        file: UploadFile,
        users_service: UsersService = Depends(get_users_service)
):
    return await users_service.upload_file(user_id, file, file.filename)


@router.delete("/{user_id}/files/{file_key}")
async def upload_file(
        file_key: str,
        users_service: UsersService = Depends(get_users_service)
):
    return await users_service.delete_file(file_key)


@router.patch("/{user_id}")
async def update_user_info(
        user_id: int,
        user: UpdateUserSchema,
        users_service: UsersService = Depends(get_users_service)
):
    if result := await users_service.update(user_id, user):
        return result
    raise HTTPException(status_code=404, detail="User not found")


@router.delete("/{user_id}")
async def delete_user(
        user_id: int,
        users_service: UsersService = Depends(get_users_service)
):
    if result := await users_service.delete(user_id):
        return result
    raise HTTPException(status_code=404, detail="User not found")