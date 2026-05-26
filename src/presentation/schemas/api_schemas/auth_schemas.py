from pydantic import BaseModel, EmailStr

from src.application.dto.auth import LoginCommand, LoginResult, TokenPair


class LoginUserSchema(BaseModel):
    email: EmailStr
    password: str

    def to_command(self) -> LoginCommand:
        """Преобразует входную схему в команду прикладного слоя."""
        return LoginCommand(email=str(self.email), password=self.password)


class RefreshTokenSchema(BaseModel):
    token: str | None = None


class TokensSchema(BaseModel):
    access_token: str
    refresh_token: str

    @classmethod
    def from_dto(cls, tokens: TokenPair) -> "TokensSchema":
        """Преобразует DTO прикладного слоя в API-схему."""
        return cls(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


class LoginSchema(BaseModel):
    refresh_expired: bool = False
    tokens: TokensSchema | None = None

    @classmethod
    def from_dto(cls, result: LoginResult, *, include_tokens: bool = False) -> "LoginSchema":
        """Преобразует DTO прикладного слоя в API-схему."""
        return cls(
            refresh_expired=result.refresh_expired,
            tokens=TokensSchema.from_dto(result.tokens) if include_tokens and result.tokens else None,
        )


class RegisterSchema(BaseModel):
    user_id: int
