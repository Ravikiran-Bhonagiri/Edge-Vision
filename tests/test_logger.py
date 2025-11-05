import logging

from edge_vision.utils.logger import setup_logger


def test_setup_logger_is_idempotent() -> None:
    logger = setup_logger("INFO")
    handler_count = len(logger.handlers)

    logger = setup_logger("DEBUG")

    assert logger.level == logging.DEBUG
    assert len(logger.handlers) == handler_count
