"""
Structured JSON logging configuration using structlog.
"""
import logging
import sys

import structlog


def configure_logging(debug: bool = False) -> None:
    """
    Configure structlog for JSON-formatted structured logging.

    Uses stdlib logging as the backend so that add_logger_name works
    correctly (PrintLoggerFactory does not expose a .name attribute).
    """
    log_level = logging.DEBUG if debug else logging.INFO

    # Configure standard library logging first
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,          # works with stdlib backend
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer(),
    ]

    structlog.configure(
        processors=shared_processors,
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),   # stdlib backend
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = __name__) -> structlog.BoundLogger:
    """Return a structlog logger bound to the given name."""
    return structlog.get_logger(name)

