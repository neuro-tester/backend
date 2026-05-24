from fastapi import Depends, UploadFile

from src.application.common.exceptions import PermissionDeniedError
from src.application.dto.files import UploadFileCommand
from src.application.use_cases.manage_files import DeleteUserFileUseCase, GetUserFilesUseCase, UploadUserFileUseCase
from src.presentation.api.dependencies import (
    get_current_user,
    get_delete_user_file_use_case,
    get_upload_user_file_use_case,
    get_user_files_use_case,
)
from src.presentation.api.middlewares.routing_middleware import Router
from src.presentation.schemas.api_schemas.users_schemas import FileSchema, UserFilesSchema

router = Router(
    prefix="/users",
    tags=["Файлы пользователей"]
)


@router.get("/{user_id}/files", response_model=UserFilesSchema)
async def get_files(
        user_id: int,
        current_user=Depends(get_current_user),
        use_case: GetUserFilesUseCase = Depends(get_user_files_use_case)
):
    if not current_user.can_access_own_resource(user_id):
        raise PermissionDeniedError("Нет доступа к файлам пользователя")
    files = await use_case.execute(user_id)
    return UserFilesSchema.from_dto(files)


@router.post("/{user_id}/files", response_model=FileSchema)
async def upload_file(
        user_id: int,
        file: UploadFile,
        current_user=Depends(get_current_user),
        use_case: UploadUserFileUseCase = Depends(get_upload_user_file_use_case)
):
    if not current_user.can_access_own_resource(user_id):
        raise PermissionDeniedError("Нет доступа к файлам пользователя")
    command = UploadFileCommand(
        user_id=user_id,
        filename=file.filename,
        content=file.file,
        content_type=file.content_type,
        size=getattr(file, "size", None),
    )
    uploaded_file = await use_case.execute(command)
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
    deleted_file = await use_case.execute(current_user.id, file_key, current_user.is_admin())
    return FileSchema.from_dto(deleted_file)
