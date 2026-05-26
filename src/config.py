from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


class Config(Settings):
    GIGA_TOKEN: str = Field(default="unset")
    EMB_TOKEN: str = Field(default="unset")
    GIGA_VERIFY_SSL: bool = Field(default=False)
    POSTGRES_DSN: str = Field(default="unset")
    MONGODB_DSN: str = Field(default="unset")

    S3_ENDPOINT: str = Field(default="unset")
    S3_REGION: str = Field(default="unset")
    S3_ACCESS_KEY: str = Field(default="unset")
    S3_SECRET_KEY: str = Field(default="unset")

    SECRET_KEY: str = Field(default="unset")
    ALGORITHM: str = Field(default="HS256")

    APP_HOST: str = Field(default="0.0.0.0")
    APP_PORT: int = Field(default=8000)

    REDIS_DSN: str = Field(default="redis://redis:6379")
    RATE_LIMIT_REQUESTS: int = Field(default=120)
    RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60)
    CORS_ALLOW_ORIGINS: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173"
    )
    CORS_ALLOW_ORIGIN_REGEX: str | None = Field(default=r"https?://(localhost|127\.0\.0\.1)(:\d+)?")

    AUTH_ACCESS_COOKIE_NAME: str = Field(default="access_token")
    AUTH_REFRESH_COOKIE_NAME: str = Field(default="refresh_token")
    AUTH_COOKIE_SECURE: bool = Field(default=False)
    AUTH_COOKIE_SAMESITE: str = Field(default="lax")
    AUTH_COOKIE_DOMAIN: str | None = Field(default=None)
    AUTH_ACCESS_COOKIE_MAX_AGE_SECONDS: int = Field(default=60 * 60)
    AUTH_REFRESH_COOKIE_MAX_AGE_SECONDS: int = Field(default=60 * 60 * 24 * 30)

    AGENT_LLM_PROVIDER: str = Field(default="gigachat")  # gigachat | ollama
    AGENT_LLM_TEMPERATURE: float = Field(default=0.4)
    AGENT_LLM_TIMEOUT_SECONDS: float = Field(default=660.0)
    AGENT_LLM_MAX_TOKENS: int = Field(default=16000)

    OLLAMA_BASE_URL: str = Field(default="http://ollama:11434")
    OLLAMA_AGENT_MODEL: str = Field(default="qwen2.5:7b")

    TG_BOT_TOKEN: str = Field(default="unset")
    TG_CHAT_ID: str = Field(default="unset")


config = Config()
