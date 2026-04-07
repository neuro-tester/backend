from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")


class Config(Settings):
    GIGA_TOKEN: str = Field(default="unset")
    POSTGRES_DSN: str = Field(default="unset")
    MONGODB_DSN: str = Field(default="unset")
    REDIS_DSN: str = Field(default="unset")

    APP_HOST: str = Field(default="0.0.0.0")
    APP_PORT: int = Field(default=8000)


config = Config()