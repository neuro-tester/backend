from pydantic import BaseModel, EmailStr


class LoginUserSchema(BaseModel):
    email: EmailStr
    password: str


class RefreshTokenSchema(BaseModel):
    token: str


class TokensSchema(BaseModel):
    access_token: str
    refresh_token: str


class LoginSchema(BaseModel):
    refresh_expired: bool = False
    tokens: TokensSchema = None


class LoginResponse(BaseModel):
    success: bool
    data: LoginSchema


class RegisterSchema(BaseModel):
    user_id: int


class RegisterResponse(BaseModel):
    success: bool
    data: RegisterSchema
