from fastapi import APIRouter

from src.presentation.api.routes.access_requests_routes import router as access_requests_router
from src.presentation.api.routes.auth_routes import router as auth_router
from src.presentation.api.routes.executor_routes import router as executor_router
from src.presentation.api.routes.files_routes import router as files_router
from src.presentation.api.routes.generations_routes import router as sequences_router
from src.presentation.api.routes.strict_routes import router as strict_router
from src.presentation.api.routes.tests_routes import router as tests_router
from src.presentation.api.routes.users_routes import router as users_router
from src.presentation.api.routes.workspaces_routes import router as workspaces_router

base_router = APIRouter()

base_router.include_router(access_requests_router.get_router())
base_router.include_router(auth_router.get_router())
base_router.include_router(users_router.get_router())
base_router.include_router(workspaces_router.get_router())
base_router.include_router(files_router.get_router())
base_router.include_router(tests_router.get_router())
base_router.include_router(executor_router.get_router())
base_router.include_router(sequences_router.get_router())
base_router.include_router(strict_router.get_router())
