from fastapi import APIRouter

from src.api.routes.auth_routes import router as auth_router
from src.api.routes.users_routes import router as users_router
from src.api.routes.files_routes import router as files_router
from src.api.routes.generations_routes import router as sequences_router
from src.api.routes.strict_routes import router as strict_router

base_router = APIRouter()

base_router.include_router(auth_router)
base_router.include_router(users_router)
base_router.include_router(files_router)
base_router.include_router(sequences_router)
base_router.include_router(strict_router)