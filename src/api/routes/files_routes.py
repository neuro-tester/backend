from fastapi import APIRouter, Depends, UploadFile

from src.api.dependencies import get_users_service
from src.schemas.api_schemas.users_schemas import FileResponse, UserFilesResponse
from src.services.users_service import UsersService

router = APIRouter(
    prefix="/users",
    tags=["Файлы пользователей"]
)


@router.get("/{user_id}/files", response_model=UserFilesResponse)
async def get_files(
        user_id: int,
        users_service: UsersService = Depends(get_users_service)
):
    files = await users_service.get_files(user_id)
    return {"success": True, "data": files}


@router.post("/{user_id}/files", response_model=FileResponse)
async def upload_file(
        user_id: int,
        file: UploadFile,
        users_service: UsersService = Depends(get_users_service)
):
    uploaded_file = await users_service.upload_file(user_id, file, file.filename)
    return {"success": True, "data": uploaded_file}


@router.delete("/{user_id}/files/{file_key}", response_model=FileResponse)
async def delete_file(
        file_key: str,
        users_service: UsersService = Depends(get_users_service)
):
    deleted_file = await users_service.delete_file(file_key)
    return {"success": True, "data": deleted_file}