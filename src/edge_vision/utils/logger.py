"""Logging utilities for the Edge Vision application."""

from __future__ import annotations

import logging
import sys
from typing import Literal


LogLevel = Literal["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"]


def setup_logger(level: LogLevel = "INFO") -> logging.Logger:
    """Configure and return the shared application logger."""
    logger = logging.getLogger("edge_vision")
    logger.propagate = False
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)

    logger.setLevel(level.upper())
    return logger
