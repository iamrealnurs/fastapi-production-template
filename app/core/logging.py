import logging
import logging.config

from app.core.config import Settings


def configure_logging(settings: Settings) -> None:
    if settings.log_format == "json":
        formatter = {
            "()": "pythonjsonlogger.json.JsonFormatter",
            "format": ("%(asctime)s " "%(levelname)s " "%(name)s " "%(message)s"),
        }
    else:
        formatter = {
            "format": ("%(asctime)s | " "%(levelname)s | " "%(name)s | " "%(message)s"),
        }

    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": formatter,
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "default",
                    "stream": "ext://sys.stdout",
                },
            },
            "root": {
                "handlers": ["console"],
                "level": settings.log_level,
            },
        }
    )
