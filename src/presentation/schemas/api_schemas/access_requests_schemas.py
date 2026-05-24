from enum import Enum

from pydantic import BaseModel, EmailStr

from src.application.dto.access_requests import (
    AccessRequestData,
    CreateAccessRequestCommand,
    UpdateAccessRequestAdminCommentCommand,
    UpdateAccessRequestCommand,
    UpdateAccessRequestStatusCommand,
)


class AccessRequestFormat(str, Enum):
    CLOSED_CONTOUR = "Закрытый контур"
    SUBSCRIPTION_WEB_SERVICE = "Веб-сервис по подписке"
    PILOT_IMPLEMENTATION = "Пилотное внедрение"


class AccessRequestStatus(str, Enum):
    NEW = "Новая"
    IN_PROGRESS = "В работе"
    CLOSED = "Закрыта"
    REJECTED = "Отклонена"


class CreateAccessRequestSchema(BaseModel):
    name: str
    company: str | None = None
    email: EmailStr
    phone: str
    format: AccessRequestFormat
    comment: str | None = None

    def to_command(self) -> CreateAccessRequestCommand:
        """Преобразует входную схему в команду прикладного слоя."""
        return CreateAccessRequestCommand(
            name=self.name,
            company=self.company,
            email=str(self.email),
            phone=self.phone,
            format=self.format.value,
            comment=self.comment,
        )


class UpdateAccessRequestSchema(BaseModel):
    name: str | None = None
    company: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    format: AccessRequestFormat | None = None
    comment: str | None = None
    status: AccessRequestStatus | None = None
    admin_comment: str | None = None

    def to_command(self, request_id: int) -> UpdateAccessRequestCommand:
        """Преобразует входную схему в команду прикладного слоя."""
        return UpdateAccessRequestCommand(
            request_id=request_id,
            name=self.name,
            company=self.company,
            email=str(self.email) if self.email else None,
            phone=self.phone,
            format=self.format.value if self.format else None,
            comment=self.comment,
            status=self.status.value if self.status else None,
            admin_comment=self.admin_comment,
        )


class UpdateAccessRequestStatusSchema(BaseModel):
    status: AccessRequestStatus

    def to_command(self, request_id: int) -> UpdateAccessRequestStatusCommand:
        """Преобразует входную схему в команду прикладного слоя."""
        return UpdateAccessRequestStatusCommand(
            request_id=request_id,
            status=self.status.value,
        )


class UpdateAccessRequestAdminCommentSchema(BaseModel):
    admin_comment: str | None = None

    def to_command(self, request_id: int) -> UpdateAccessRequestAdminCommentCommand:
        """Преобразует входную схему в команду прикладного слоя."""
        return UpdateAccessRequestAdminCommentCommand(
            request_id=request_id,
            admin_comment=self.admin_comment,
        )


class AccessRequestSchema(BaseModel):
    id: int
    name: str
    company: str | None
    email: EmailStr
    phone: str
    format: AccessRequestFormat
    comment: str | None
    status: AccessRequestStatus
    admin_comment: str | None
    created_at: int
    updated_at: int

    @classmethod
    def from_dto(cls, request: AccessRequestData) -> "AccessRequestSchema":
        """Преобразует DTO прикладного слоя в API-схему."""
        return cls(
            id=request.id,
            name=request.name,
            company=request.company,
            email=request.email,
            phone=request.phone,
            format=AccessRequestFormat(request.format),
            comment=request.comment,
            status=AccessRequestStatus(request.status),
            admin_comment=request.admin_comment,
            created_at=request.created_at,
            updated_at=request.updated_at,
        )
