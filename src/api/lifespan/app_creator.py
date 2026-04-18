from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from src.api.lifespan.lifespan import lifespan
from src.api import base_router


class AppCreator:
    def __init__(self, with_lifespan=False):
        if with_lifespan:
            self.app = FastAPI(lifespan=lifespan)
        else:
            self.app = FastAPI()

    def register_lifespan(self):
        return self.app

    def register_cors_middleware(self):
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        return self

    def register_routers(self):
        self.app.include_router(base_router)
        return self

    def get_app(self):
        return self.app