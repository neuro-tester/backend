from fastapi import FastAPI, HTTPException
from starlette.middleware.cors import CORSMiddleware

from src.presentation.api import base_router
from src.presentation.api.exceptions.app_exceptions import app_exception_handler
from src.presentation.api.lifespan.lifespan import lifespan


class AppCreator:
    def __init__(self):
        self.app = FastAPI(lifespan=lifespan)

    def register_cors_middleware(self):
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        return self

    def register_error_handlers(self):
        self.app.add_exception_handler(HTTPException, app_exception_handler)
        self.app.add_exception_handler(Exception, app_exception_handler)
        return self

    def register_routers(self):
        self.app.include_router(base_router)
        return self

    def get_app(self):
        return self.app
