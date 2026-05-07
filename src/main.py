import logging

import uvicorn

from src.config import config
from src.presentation.api.lifespan.app_creator import AppCreator

logging.basicConfig(
    level=logging.INFO,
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
