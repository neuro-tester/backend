import asyncio
import logging
import uvicorn

from fastapi import FastAPI

from src.api import base_router
from src.config import config
from src.database.pg_connection import create_tables, delete_tables

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

app = FastAPI()
app.include_router(base_router)


if __name__ == "__main__":
    # asyncio.run(create_tables())
    uvicorn.run(app, host=config.APP_HOST, port=config.APP_PORT)