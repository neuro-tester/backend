from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")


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

    AGENT_LLM_PROVIDER: str = Field(default="gigachat")  # gigachat | ollama
    AGENT_LLM_TEMPERATURE: float = Field(default=0.7)

    OLLAMA_BASE_URL: str = Field(default="http://ollama:11434")
    OLLAMA_AGENT_MODEL: str = Field(default="qwen2.5:7b")

    BOT_TOKEN: str = Field(default="unset")


config = Config()
