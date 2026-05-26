from fastapi import Body, Cookie, Depends, Response

from src.application.use_cases.auth import LoginUserUseCase, RefreshTokenUseCase
from src.application.common.exceptions import PermissionDeniedError
from src.application.dto.auth import TokenPair
from src.config import config
from src.presentation.api.dependencies import (
    get_current_user,
    get_login_user_use_case,
    get_refresh_token_use_case,
)
from src.presentation.api.middlewares.routing_middleware import Router
from src.presentation.schemas.api_schemas.auth_schemas import RefreshTokenSchema, LoginUserSchema, LoginSchema
from src.presentation.schemas.api_schemas.users_schemas import FullUserSchema

router = Router(
    prefix="/auth",
    tags=["Аутентификация"]
)


def set_auth_cookies(response: Response, tokens: TokenPair) -> None:
    cookie_options = {
        "httponly": True,
        "secure": config.AUTH_COOKIE_SECURE,
        "samesite": config.AUTH_COOKIE_SAMESITE,
        "domain": config.AUTH_COOKIE_DOMAIN or None,
        "path": "/",
    }
    response.set_cookie(
        key=config.AUTH_ACCESS_COOKIE_NAME,
        value=tokens.access_token,
        max_age=config.AUTH_ACCESS_COOKIE_MAX_AGE_SECONDS,
        **cookie_options,
    )
    response.set_cookie(
        key=config.AUTH_REFRESH_COOKIE_NAME,
        value=tokens.refresh_token,
        max_age=config.AUTH_REFRESH_COOKIE_MAX_AGE_SECONDS,
        **cookie_options,
    )


def clear_auth_cookies(response: Response) -> None:
    cookie_options = {
        "secure": config.AUTH_COOKIE_SECURE,
        "samesite": config.AUTH_COOKIE_SAMESITE,
        "domain": config.AUTH_COOKIE_DOMAIN or None,
        "path": "/",
    }
    response.delete_cookie(config.AUTH_ACCESS_COOKIE_NAME, **cookie_options)
    response.delete_cookie(config.AUTH_REFRESH_COOKIE_NAME, **cookie_options)


@router.post("/login-user", response_model=LoginSchema)
async def login_user(
        user: LoginUserSchema,
        response: Response,
        use_case: LoginUserUseCase = Depends(get_login_user_use_case)
):
    result = await use_case.execute(user.to_command())
    if result.tokens:
        set_auth_cookies(response, result.tokens)
    return LoginSchema.from_dto(result)


@router.post("/refresh-token", response_model=LoginSchema)
async def refresh_token(
        response: Response,
        token: RefreshTokenSchema | None = Body(default=None),
        refresh_token_cookie: str | None = Cookie(default=None, alias=config.AUTH_REFRESH_COOKIE_NAME),
        use_case: RefreshTokenUseCase = Depends(get_refresh_token_use_case)
):
    token_value = refresh_token_cookie or (token.token if token else None)
    if not token_value:
        raise PermissionDeniedError("Не найден refresh-токен")

    result = await use_case.execute(token_value)
    if result.refresh_expired:
        clear_auth_cookies(response)
        return LoginSchema.from_dto(result)

    if result.tokens:
        set_auth_cookies(response, result.tokens)
    return LoginSchema.from_dto(result)


@router.post("/logout")
async def logout(response: Response):
    clear_auth_cookies(response)


@router.get("/current-user", response_model=FullUserSchema)
async def get_current_user_route(user=Depends(get_current_user)):
    return FullUserSchema.from_dto(user)
