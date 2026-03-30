from fastapi import APIRouter

from src.api.routes.generation_sequences import router as sequences_router
from src.api.routes.strict_generations_routes import router as strict_router

base_router = APIRouter()

base_router.include_router(sequences_router)
base_router.include_router(strict_router)