"""
Centralized logging configuration for the FastAPI inbox assistant.
Supports LOG_LEVEL environment variable (default: INFO).
"""
import logging
import os
import sys


def configure_logging():
    """Configure structured logging to stdout with environment-based level."""
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    fmt = "%(asctime)s %(levelname)s [%(name)s] %(message)s"
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format=fmt,
        stream=sys.stdout,
        force=True
    )
    