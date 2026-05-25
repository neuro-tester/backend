from fastapi import Depends

from src.application.use_cases.auth import LoginUserUseCase, RefreshTokenUseCase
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


@router.post("/login-user", response_model=LoginSchema)
async def login_user(
        user: LoginUserSchema,
        use_case: LoginUserUseCase = Depends(get_login_user_use_case)
):
    result = await use_case.execute(user.to_command())
    return LoginSchema.from_dto(result)


@router.post("/refresh-token", response_model=LoginSchema)
async def refresh_token(
        token: RefreshTokenSchema,
        use_case: RefreshTokenUseCase = Depends(get_refresh_token_use_case)
):
    result = await use_case.execute(token.token)
    return LoginSchema.from_dto(result)


@router.get("/current-user", response_model=FullUserSchema)
async def get_current_user_route(user=Depends(get_current_user)):
    return FullUserSchema.from_dto(user)
