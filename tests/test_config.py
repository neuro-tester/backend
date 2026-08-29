import pytest

from src.config import Config


def test_mongodb_dsn_uses_container_host_and_escapes_credentials() -> None:
    config = Config(
        _env_file=None,
        MONGO_APP_USERNAME="api user",
        MONGO_APP_PASSWORD="p@ss/word",
    )

    assert config.mongodb_dsn == "mongodb://api+user:p%40ss%2Fword@mongodb:27017/iat?authSource=iat"


def test_explicit_mongodb_dsn_takes_precedence() -> None:
    config = Config(
        _env_file=None,
        MONGODB_DSN="mongodb://127.0.0.1:27017/custom",
    )

    assert config.mongodb_dsn == "mongodb://127.0.0.1:27017/custom"


def test_mongodb_dsn_requires_application_credentials() -> None:
    config = Config(_env_file=None)

    with pytest.raises(ValueError, match="MONGO_APP_USERNAME"):
        _ = config.mongodb_dsn
