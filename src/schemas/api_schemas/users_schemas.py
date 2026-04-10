from typing import List

from pydantic import BaseModel, EmailStr


class CreateUserSchema(BaseModel):
    username: str
    email: EmailStr
    password: str


class InsertUserSchema(BaseModel):
    username: str | None
    email: EmailStr | None
    hashed_password: str | None


class UpdateUserSchema(BaseModel):
    username: str | None
    email: EmailStr | None
    password: str | None


class UserSchema(BaseModel):
    id: int
    username: str
    email: EmailStr
    hashed_password: str
    created_at: int
    updated_at: int


class FullUserSchema(BaseModel):
    id: int
    username: str
    email: EmailStr
    created_at: int
    updated_at: int


class UserResponse(BaseModel):
    success: bool = True
    data: FullUserSchema


class FileSchema(BaseModel):
    id: int
    user_id: int
    filename: str
    file_url: str
    giga_file_id: str
    created_at: int


class UserFilesSchema(BaseModel):
    user_id: int
    files: List[FileSchema]


class FileResponse(BaseModel):
    success: bool = True
    data: FileSchema


class UserFilesResponse(BaseModel):
    success: bool = True
    data: UserFilesSchema