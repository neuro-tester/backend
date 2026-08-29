import asyncio
import uvicorn

from src.infrastructure.database.pg_connection import delete_tables, create_tables
from src.infrastructure.logging import configure_logging
from src.presentation.lifespan import AppCreator
from src.config import config

configure_logging()

# Fail fast: приложение не должно подниматься с секретами-заглушками.
config.validate_required_secrets()

app = (
    AppCreator()
    .register_routers()
    .register_metrics()
    .register_rate_limit_middleware()
    .register_security_middleware()
    .register_error_handlers()
    .register_cors_middleware()
    .get_app()
)

if __name__ == "__main__":
    # asyncio.run(delete_tables())
    # asyncio.run(create_tables())
    uvicorn.run(app, host=config.APP_HOST, port=config.APP_PORT, access_log=False)
