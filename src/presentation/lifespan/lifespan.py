from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi_cache import FastAPICache
from fastapi_cache.backends.redis import RedisBackend
from redis import asyncio as aioredis

from src.config import config
from src.infrastructure.utils.cache import authenticated_request_key_builder


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управляет жизненным циклом приложения FastAPI."""
    redis = aioredis.from_url(config.REDIS_DSN, encoding="utf-8", decode_responses=False)
    app.state.redis = redis
    FastAPICache.init(
        RedisBackend(redis),
        prefix="fastapi-cache",
        key_builder=authenticated_request_key_builder,
    )
    try:
        yield
    finally:
        await redis.aclose()
