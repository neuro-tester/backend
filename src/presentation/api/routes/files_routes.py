import mimetypes
from io import BytesIO
from urllib.parse import quote

from fastapi import Depends, UploadFile
from fastapi.responses import StreamingResponse
from fastapi_cache import FastAPICache
from fastapi_cache.decorator import cache

from src.application.common.exceptions import PermissionDeniedError
from src.application.common.exceptions import ApplicationError
from src.application.dto.files import UploadFileCommand
from src.config import config
from src.application.use_cases.manage_files import (
    DeleteUserFileUseCase,
    DownloadUserFileUseCase,
    GetUserFileUseCase,
    GetUserFilesUseCase,
    UploadUserFileUseCase,
)
from src.presentation.api.dependencies import (
    get_current_user,
    get_delete_user_file_use_case,
    get_download_user_file_use_case,
    get_upload_user_file_use_case,
    get_user_file_use_case,
    get_user_files_use_case,
)
from src.presentation.api.middlewares.routing_middleware import Router
from src.presentation.schemas.api_schemas.users_schemas import FileSchema, UserFilesSchema

router = Router(
    prefix="/users",
    tags=["Файлы пользователей"]
)


@router.get("/{user_id}/files", response_model=UserFilesSchema)
@cache(expire=60, namespace="files")
async def get_files(
        user_id: int,
        current_user=Depends(get_current_user),
        use_case: GetUserFilesUseCase = Depends(get_user_files_use_case)
):
    if not current_user.can_access_own_resource(user_id):
        raise PermissionDeniedError("Нет доступа к файлам пользователя")
    files = await use_case.execute(user_id)
    return UserFilesSchema.from_dto(files)


@router.get("/{user_id}/files/{file_key}", response_model=FileSchema)
async def get_file(
        user_id: int,
        file_key: str,
        current_user=Depends(get_current_user),
        use_case: GetUserFileUseCase = Depends(get_user_file_use_case)
):
    if not current_user.can_access_own_resource(user_id):
        raise PermissionDeniedError("Нет доступа к файлам пользователя")
    file = await use_case.execute(user_id, file_key, current_user.id, current_user.is_admin())
    return FileSchema.from_dto(file)


@router.get("/{user_id}/files/{file_key}/download")
async def download_file(
        user_id: int,
        file_key: str,
        current_user=Depends(get_current_user),
        use_case: DownloadUserFileUseCase = Depends(get_download_user_file_use_case)
):
    if not current_user.can_access_own_resource(user_id):
        raise PermissionDeniedError("Нет доступа к файлам пользователя")
    downloaded_file = await use_case.execute(user_id, file_key, current_user.id, current_user.is_admin())
    filename = downloaded_file.file.filename
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    quoted_filename = quote(filename)
    headers = {
        "Content-Disposition": f"attachment; filename*=UTF-8''{quoted_filename}",
    }
    return StreamingResponse(BytesIO(downloaded_file.content), media_type=content_type, headers=headers)


@router.post("/{user_id}/files", response_model=FileSchema)
async def upload_file(
        user_id: int,
        file: UploadFile,
        current_user=Depends(get_current_user),
        use_case: UploadUserFileUseCase = Depends(get_upload_user_file_use_case)
):
    if not current_user.can_access_own_resource(user_id):
        raise PermissionDeniedError("Нет доступа к файлам пользователя")
    file_size = getattr(file, "size", None)
    if file_size is not None and file_size > config.UPLOAD_MAX_FILE_SIZE_BYTES:
        raise ApplicationError("Файл слишком большой")
    command = UploadFileCommand(
        user_id=user_id,
        filename=file.filename,
        content=file.file,
        content_type=file.content_type,
        size=file_size,
    )
    uploaded_file = await use_case.execute(command)
    await FastAPICache.clear(namespace="files")
    return FileSchema.from_dto(uploaded_file)


@router.delete("/{user_id}/files/{file_key}", response_model=FileSchema)
async def delete_file(
        user_id: int,
        file_key: str,
        current_user=Depends(get_current_user),
        use_case: DeleteUserFileUseCase = Depends(get_delete_user_file_use_case)
):
    if not current_user.can_access_own_resource(user_id):
        raise PermissionDeniedError("Нет доступа к файлам пользователя")
    deleted_file = await use_case.execute(user_id, file_key, current_user.id, current_user.is_admin())
    await FastAPICache.clear(namespace="files")
    return FileSchema.from_dto(deleted_file)
