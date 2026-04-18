from fastapi import Depends

from src.api.dependencies import get_auth_service, get_current_user
from src.api.middlewares.routing_middleware import Router
from src.schemas.api_schemas.auth_schemas import RefreshTokenSchema, LoginUserSchema, LoginSchema, RegisterSchema
from src.schemas.api_schemas.users_schemas import CreateUserSchema, FullUserSchema
from src.services.auth_service import AuthService

router = Router(
    prefix="/auth",
    tags=["Аутентификация"]
)


@router.post("/register-user", response_model=RegisterSchema)
async def register_user(
        user: CreateUserSchema,
        auth_service: AuthService = Depends(get_auth_service),
):
    user_id = await auth_service.register(user)
    return {"user_id": user_id}


@router.post("/login-user", response_model=LoginSchema)
async def login_user(
        user: LoginUserSchema,
        auth_service: AuthService = Depends(get_auth_service)
):
    tokens = await auth_service.login(user.email, user.password)
    return tokens


@router.post("/refresh-token", response_model=LoginSchema)
async def refresh_token(
        token: RefreshTokenSchema,
        auth_service: AuthService = Depends(get_auth_service)
):
    tokens = await auth_service.refresh_token(token.token)
    return tokens


@router.get("/current-user", response_model=FullUserSchema)
async def get_current_user(user = Depends(get_current_user)):
    return user