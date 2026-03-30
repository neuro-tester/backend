import uvicorn

from fastapi import FastAPI

from src.api import base_router
from src.config import config

app = FastAPI()
app.include_router(base_router)


if __name__ == "__main__":
    uvicorn.run(app, host=config.APP_HOST, port=config.APP_PORT)