from enum import Enum
from typing import List

from pydantic import BaseModel, EmailStr

from src.application.dto.auth import RegisterUserCommand
from src.application.dto.files import StoredFile, UserFiles
from src.application.dto.users import UpdateUserCommand, UserData


class UserRole(str, Enum):
    USER = "user"
    ADMIN = "admin"


class CreateUserSchema(BaseModel):
    username: str
    email: EmailStr
    password: str

    def to_command(self) -> RegisterUserCommand:
        """Преобразует входную схему в команду прикладного слоя."""
        return RegisterUserCommand(
            username=self.username,
            email=str(self.email),
            password=self.password,
        )


class UpdateUserSchema(BaseModel):
    username: str | None = None
    email: EmailStr | None = None
    password: str | None = None
    role: UserRole | None = None

    def to_command(self, user_id: int) -> UpdateUserCommand:
        """Преобразует входную схему в команду прикладного слоя."""
        return UpdateUserCommand(
            user_id=user_id,
            username=self.username,
            email=str(self.email) if self.email else None,
            password=self.password,
            role=self.role.value if self.role else None,
        )


class FullUserSchema(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: UserRole
    created_at: int
    updated_at: int

    @classmethod
    def from_dto(cls, user: UserData) -> "FullUserSchema":
        """Преобразует DTO прикладного слоя в API-схему."""
        return cls(
            id=user.id,
            username=user.username,
            email=user.email,
            role=UserRole(user.role),
            created_at=user.created_at,
            updated_at=user.updated_at,
        )


class FileSchema(BaseModel):
    id: int
    user_id: int
    filename: str
    file_key: str
    file_url: str
    giga_file_id: str
    created_at: int

    @classmethod
    def from_dto(cls, file: StoredFile) -> "FileSchema":
        """Преобразует DTO прикладного слоя в API-схему."""
        return cls(
            id=file.id,
            user_id=file.user_id,
            filename=file.filename,
            file_key=file.file_key,
            file_url=file.file_url,
            giga_file_id=file.giga_file_id,
            created_at=file.created_at,
        )


class UserFilesSchema(BaseModel):
    user_id: int
    files: List[FileSchema]

    @classmethod
    def from_dto(cls, user_files: UserFiles) -> "UserFilesSchema":
        """Преобразует DTO прикладного слоя в API-схему."""
        return cls(
            user_id=user_files.user_id,
            files=[FileSchema.from_dto(file) for file in user_files.files],
        )
