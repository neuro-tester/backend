import logging
import logging.config

from src.config import config


class MetricsLogFilter(logging.Filter):
    """Drops noisy Prometheus scrape lines from generic log handlers."""

    def filter(self, record: logging.LogRecord) -> bool:
        return "/metrics" not in record.getMessage()


def configure_logging() -> None:
    """Configures consistent application logging for stdout/Loki collection."""
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "filters": {
                "metrics": {"()": MetricsLogFilter},
            },
            "formatters": {
                "default": {
                    "format": "[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s",
                    "datefmt": "%Y-%m-%d %H:%M:%S",
                },
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "default",
                    "filters": ["metrics"],
                },
            },
            "root": {
                "level": config.LOG_LEVEL,
                "handlers": ["console"],
            },
            "loggers": {
                "src.infrastructure": {"level": config.INFRA_LOG_LEVEL},
                "src.infrastructure.notifications": {"level": config.NOTIFICATION_LOG_LEVEL},
                "uvicorn.access": {"level": "WARNING", "propagate": False},
                "httpx": {"level": config.INFRA_LOG_LEVEL},
            },
        }
    )
