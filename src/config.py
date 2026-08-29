from urllib.parse import quote_plus

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


class Config(Settings):
    POSTGRES_DSN: str = Field(default="unset")
    MONGODB_DSN: str | None = Field(default=None)
    MONGODB_HOST: str = Field(default="mongodb")
    MONGODB_PORT: int = Field(default=27017)
    MONGODB_DATABASE: str = Field(default="iat")
    MONGODB_AUTH_SOURCE: str = Field(default="iat")
    MONGO_APP_USERNAME: str = Field(default="unset")
    MONGO_APP_PASSWORD: str = Field(default="unset")

    S3_ENDPOINT: str = Field(default="unset")
    S3_REGION: str = Field(default="unset")
    S3_ACCESS_KEY: str = Field(default="unset")
    S3_SECRET_KEY: str = Field(default="unset")

    SECRET_KEY: str = Field(default="unset")
    ALGORITHM: str = Field(default="HS256")

    APP_HOST: str = Field(default="0.0.0.0")
    APP_PORT: int = Field(default=7777)
    LOG_LEVEL: str = Field(default="INFO")
    INFRA_LOG_LEVEL: str = Field(default="DEBUG")
    NOTIFICATION_LOG_LEVEL: str = Field(default="INFO")

    REDIS_DSN: str = Field(default="redis://redis:6379")
    RATE_LIMIT_REQUESTS: int = Field(default=200)
    RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60)
    RATE_LIMIT_AUTH_REQUESTS: int = Field(default=100)
    RATE_LIMIT_AUTH_WINDOW_SECONDS: int = Field(default=60)
    RATE_LIMIT_GENERATION_REQUESTS: int = Field(default=5)
    RATE_LIMIT_GENERATION_WINDOW_SECONDS: int = Field(default=300)
    RATE_LIMIT_EXECUTOR_REQUESTS: int = Field(default=10)
    RATE_LIMIT_EXECUTOR_WINDOW_SECONDS: int = Field(default=300)
    REQUEST_MAX_BODY_SIZE_BYTES: int = Field(default=10 * 1024 * 1024)
    UPLOAD_MAX_FILE_SIZE_BYTES: int = Field(default=10 * 1024 * 1024)
    REQUEST_TIMEOUT_SECONDS: float = Field(default=180.0)
    GENERATION_REQUEST_TIMEOUT_SECONDS: float = Field(default=900.0)
    TRUST_PROXY_HEADERS: bool = Field(default=True)
    EXECUTOR_ALLOW_PRIVATE_BASE_URLS: bool = Field(default=False)
    CORS_ALLOW_ORIGINS: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173"
    )
    CORS_ALLOW_ORIGIN_REGEX: str | None = Field(default=r"https?://(localhost|127\.0\.0\.1)(:\d+)?")

    AUTH_ACCESS_COOKIE_NAME: str = Field(default="access_token")
    AUTH_REFRESH_COOKIE_NAME: str = Field(default="refresh_token")
    AUTH_COOKIE_SECURE: bool = Field(default=True)
    AUTH_COOKIE_SAMESITE: str = Field(default="lax")
    AUTH_COOKIE_DOMAIN: str | None = Field(default=None)
    AUTH_ACCESS_COOKIE_MAX_AGE_SECONDS: int = Field(default=60 * 60)
    AUTH_REFRESH_COOKIE_MAX_AGE_SECONDS: int = Field(default=60 * 60 * 24 * 30)

    AGENT_LLM_PROVIDER: str = Field(default="timeweb")  # timeweb | ollama
    AGENT_LLM_TEMPERATURE: float = Field(default=0.4)
    AGENT_LLM_TIMEOUT_SECONDS: float = Field(default=900.0)
    AGENT_LLM_MAX_TOKENS: int = Field(default=16000)

    OLLAMA_BASE_URL: str = Field(default="http://ollama:11434")
    OLLAMA_AGENT_MODEL: str = Field(default="qwen2.5:7b")

    # Timeweb AI Gateway - OpenAI-совместимый шлюз к нескольким провайдерам.
    # Один ключ покрывает и чат-модель, и эмбеддинги ретривера.
    # Смена модели - это правка TIMEWEB_AGENT_MODEL, без правки кода.
    TIMEWEB_API_KEY: str = Field(default="unset")
    TIMEWEB_BASE_URL: str = Field(default="https://api.timeweb.ai/v1")
    TIMEWEB_AGENT_MODEL: str = Field(default="deepseek/deepseek-v4-flash")
    TIMEWEB_EMBEDDINGS_MODEL: str = Field(default="openai/text-embedding-3-large")
    # Reasoning-модели могут отвергать temperature. Выключается без выката кода.
    TIMEWEB_SEND_TEMPERATURE: bool = Field(default=True)
    # Размер батча при векторизации операций OpenAPI.
    TIMEWEB_EMBEDDINGS_CHUNK_SIZE: int = Field(default=64)

    # Сколько эндпоинтов ретривер отдаёт на один поисковый запрос.
    # Было захардкожено 8. Вынесено ради бенчмарка: это отдельная ось,
    # которая влияет на покрытие сильнее, чем выбор модели.
    RETRIEVER_K: int = Field(default=8)

    TG_BOT_TOKEN: str = Field(default="unset")
    TG_CHAT_ID: str = Field(default="unset")

    @property
    def mongodb_dsn(self) -> str:
        """Возвращает явный DSN или собирает его для контейнерной MongoDB."""
        if self.MONGODB_DSN:
            return self.MONGODB_DSN

        if (
            self.MONGO_APP_USERNAME in {"", "unset"}
            or self.MONGO_APP_PASSWORD in {"", "unset"}
        ):
            raise ValueError("MONGO_APP_USERNAME and MONGO_APP_PASSWORD must be configured")

        username = quote_plus(self.MONGO_APP_USERNAME)
        password = quote_plus(self.MONGO_APP_PASSWORD)
        database = quote_plus(self.MONGODB_DATABASE)
        auth_source = quote_plus(self.MONGODB_AUTH_SOURCE)
        return (
            f"mongodb://{username}:{password}@{self.MONGODB_HOST}:{self.MONGODB_PORT}/"
            f"{database}?authSource={auth_source}"
        )


config = Config()
