from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.config import config


@asynccontextmanager
async def lifespan(_: FastAPI):
    # client = await aioredis.Redis(
    #     host="",
    #     port=6379,
    #     username="default",
    #     password=""
    # )
    # FastAPICache.init(RedisBackend(client), prefix="fastapi-cache")
    yield