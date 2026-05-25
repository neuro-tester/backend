import asyncio
import logging

import uvicorn

from src.infrastructure.database.pg_connection import delete_tables, create_tables
from src.presentation.lifespan import AppCreator
from src.config import config

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

app = (
    AppCreator()
    .register_routers()
    .register_cors_middleware()
    .register_rate_limit_middleware()
    .register_error_handlers()
    .get_app()
)

if __name__ == "__main__":
    # asyncio.run(delete_tables())
    # asyncio.run(create_tables())
    uvicorn.run(app, host=config.APP_HOST, port=config.APP_PORT)
