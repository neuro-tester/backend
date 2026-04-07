from pydantic import BaseModel, EmailStr


class LoginUserSchema(BaseModel):
    email: EmailStr
    password: str


class TokensSchema(BaseModel):
    access_token: str
    refresh_token: str


class TokensResponseSchema(BaseModel):
    refresh_expired: bool = False
    tokens: TokensSchema = None


class RefreshTokenSchema(BaseModel):
    token: str