"""Console and rotating-file logging configuration."""
import logging
import json
from logging.handlers import RotatingFileHandler


def setup_logging():
   logger = logging.getLogger(__name__)
   logger.info("run %s started for %s", run_id, window)
   handler = RotatingFileHandler("logs/batch.log", maxBytes=1_000_000, backupCount=3)
