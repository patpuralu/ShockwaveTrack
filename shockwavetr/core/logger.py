"""Logging.

Logs go to stderr so that ``--json`` output on stdout stays clean.
"""

import logging
import sys

LOGGER_NAME = "shockwavetr"

logger = logging.getLogger(LOGGER_NAME)
logger.addHandler(logging.NullHandler())


def setup_logging(debug=False):
    """Attach a stderr handler. Safe to call more than once."""
    for handler in list(logger.handlers):
        if getattr(handler, "_shockwave", False):
            logger.removeHandler(handler)

    handler = logging.StreamHandler(sys.stderr)
    handler._shockwave = True
    handler.setFormatter(
        logging.Formatter(
            "[%(asctime)s] [%(levelname)s] %(message)s",
            datefmt="%H:%M:%S",
        )
    )

    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG if debug else logging.WARNING)

    return logger
