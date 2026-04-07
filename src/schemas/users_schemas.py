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