from typing import Any

from langchain_gigachat.chat_models import GigaChat
from langchain_gigachat.embeddings import GigaChatEmbeddings

from src.config import config


def create_gigachat(**kwargs: Any) -> GigaChat:
    kwargs.setdefault("credentials", config.GIGA_TOKEN)
    kwargs.setdefault("verify_ssl_certs", config.GIGA_VERIFY_SSL)
    return GigaChat(**kwargs)


def create_gigachat_embeddings(**kwargs: Any) -> GigaChatEmbeddings:
    kwargs.setdefault("credentials", config.EMB_TOKEN)
    kwargs.setdefault("verify_ssl_certs", config.GIGA_VERIFY_SSL)
    return GigaChatEmbeddings(**kwargs)


__all__ = ["create_gigachat", "create_gigachat_embeddings"]
