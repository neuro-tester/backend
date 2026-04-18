import asyncio
import logging
import uvicorn

from src.database.pg_connection import create_tables, delete_tables
from src.api.lifespan.app_creator import AppCreator
from src.config import config

logging.basicConfig(
    level=logging.DEBUG,
    format='[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

app = (
    AppCreator()
    .register_routers()
    .register_cors_middleware()
    .register_error_handlers()
    .get_app()
)

if __name__ == "__main__":
    # asyncio.run(create_tables())
    uvicorn.run(app, host=config.APP_HOST, port=config.APP_PORT)