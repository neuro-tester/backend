from fastapi import Depends, UploadFile

from src.api.dependencies import get_users_service
from src.api.middlewares.routing_middleware import Router
from src.schemas.api_schemas.users_schemas import FileSchema, UserFilesSchema
from src.services.users_service import UsersService

router = Router(
    prefix="/users",
    tags=["Файлы пользователей"]
)


@router.get("/{user_id}/files", response_model=UserFilesSchema)
async def get_files(
        user_id: int,
        users_service: UsersService = Depends(get_users_service)
):
    files = await users_service.get_files(user_id)
    return files


@router.post("/{user_id}/files", response_model=FileSchema)
async def upload_file(
        user_id: int,
        file: UploadFile,
        users_service: UsersService = Depends(get_users_service)
):
    uploaded_file = await users_service.upload_file(user_id, file, file.filename)
    return uploaded_file


@router.delete("/{user_id}/files/{file_key}", response_model=FileSchema)
async def delete_file(
        file_key: str,
        users_service: UsersService = Depends(get_users_service)
):
    deleted_file = await users_service.delete_file(file_key)
    return deleted_file