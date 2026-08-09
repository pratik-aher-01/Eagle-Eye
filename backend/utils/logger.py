"""Simple logger setup using loguru."""

from loguru import logger as _logger
import sys

_logger.remove()
_logger.add(sys.stderr, level="INFO", format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {name} → {message}")
_logger.add("logs/eagle_eye.log", rotation="10 MB", level="DEBUG")

def get_logger(name: str):
    return _logger.bind(name=name)
