from fastapi import APIRouter, Depends

from src.api.dependencies import get_auth_service, get_current_user
from src.schemas.api_schemas.auth_schemas import RefreshTokenSchema, LoginUserSchema, RegisterResponse, LoginResponse
from src.schemas.api_schemas.users_schemas import CreateUserSchema, UserResponse
from src.services.auth_service import AuthService

router = APIRouter(
    prefix="/auth",
    tags=["Аутентификация"]
)


@router.post("/register-user", response_model=RegisterResponse)
async def register_user(
        user: CreateUserSchema,
        auth_service: AuthService = Depends(get_auth_service),
):
    user_id = await auth_service.register(user)
    return {"success": True, "data": {"user_id": user_id}}


@router.post("/login-user", response_model=LoginResponse)
async def login_user(
        user: LoginUserSchema,
        auth_service: AuthService = Depends(get_auth_service)
):
    tokens = await auth_service.login(user.email, user.password)
    return {"success": True, "data": tokens}


@router.post("/refresh-token", response_model=LoginResponse)
async def refresh_token(
        token: RefreshTokenSchema,
        auth_service: AuthService = Depends(get_auth_service)
):
    tokens = await auth_service.refresh_token(token.token)
    return {"success": True, "data": tokens}


@router.get("/current-user", response_model=UserResponse)
async def get_current_user(user = Depends(get_current_user)):
    return {"success": True, "data": user}