from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CreateUserCommand:
    username: str
    email: str
    password: str


@dataclass(frozen=True, slots=True)
class UpdateUserCommand:
    user_id: int
    username: str | None = None
    email: str | None = None
    password: str | None = None
    role: str | None = None


@dataclass(frozen=True, slots=True)
class UserCreateData:
    username: str
    email: str
    hashed_password: str
    role: str = "user"


@dataclass(frozen=True, slots=True)
class UserUpdateData:
    username: str | None = None
    email: str | None = None
    hashed_password: str | None = None
    role: str | None = None


@dataclass(frozen=True, slots=True)
class UserData:
    id: int
    username: str
    email: str
    role: str
    created_at: int
    updated_at: int


@dataclass(frozen=True, slots=True)
class UserCredentials:
    id: int
    username: str
    email: str
    hashed_password: str
    role: str
    created_at: int
    updated_at: int
