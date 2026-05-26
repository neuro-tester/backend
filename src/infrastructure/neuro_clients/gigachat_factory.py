import logging
from typing import Any

from langchain_gigachat.chat_models import GigaChat
from langchain_gigachat.embeddings import GigaChatEmbeddings

from src.config import config

logger = logging.getLogger(__name__)


def create_gigachat(**kwargs: Any) -> GigaChat:
    kwargs.setdefault("credentials", config.GIGA_TOKEN)
    kwargs.setdefault("verify_ssl_certs", config.GIGA_VERIFY_SSL)
    logger.debug(
        "gigachat_client_create model=%s verify_ssl=%s timeout=%s max_tokens=%s",
        kwargs.get("model"),
        kwargs.get("verify_ssl_certs"),
        kwargs.get("timeout"),
        kwargs.get("max_tokens"),
    )
    return GigaChat(**kwargs)


def create_gigachat_embeddings(**kwargs: Any) -> GigaChatEmbeddings:
    kwargs.setdefault("credentials", config.EMB_TOKEN)
    kwargs.setdefault("verify_ssl_certs", config.GIGA_VERIFY_SSL)
    logger.debug("gigachat_embeddings_create model=%s verify_ssl=%s", kwargs.get("model"), kwargs.get("verify_ssl_certs"))
    return GigaChatEmbeddings(**kwargs)


__all__ = ["create_gigachat", "create_gigachat_embeddings"]
