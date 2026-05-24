from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CreateAccessRequestCommand:
    name: str
    company: str | None
    email: str
    phone: str
    format: str
    comment: str | None


@dataclass(frozen=True, slots=True)
class UpdateAccessRequestCommand:
    request_id: int
    name: str | None = None
    company: str | None = None
    email: str | None = None
    phone: str | None = None
    format: str | None = None
    comment: str | None = None
    status: str | None = None
    admin_comment: str | None = None


@dataclass(frozen=True, slots=True)
class UpdateAccessRequestStatusCommand:
    request_id: int
    status: str


@dataclass(frozen=True, slots=True)
class UpdateAccessRequestAdminCommentCommand:
    request_id: int
    admin_comment: str | None


@dataclass(frozen=True, slots=True)
class AccessRequestCreateData:
    name: str
    company: str | None
    email: str
    phone: str
    format: str
    comment: str | None


@dataclass(frozen=True, slots=True)
class AccessRequestUpdateData:
    name: str | None = None
    company: str | None = None
    email: str | None = None
    phone: str | None = None
    format: str | None = None
    comment: str | None = None
    status: str | None = None
    admin_comment: str | None = None


@dataclass(frozen=True, slots=True)
class AccessRequestData:
    id: int
    name: str
    company: str | None
    email: str
    phone: str
    format: str
    comment: str | None
    status: str
    admin_comment: str | None
    created_at: int
    updated_at: int
