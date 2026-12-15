"""Console and rotating-file logging configuration."""
import logging
import json
from logging.handlers import RotatingFileHandler


def setup_logging(level=logging.INFO):
   root=logging.getLogger()
   if root.handlers:
      return
   root.setLevel(level)

   fmt=logging.Formatter(
      "%(asctime)s %(levelname)s %(name)s: %(message)s"
   )

   console=logging.StreamHandler()
   console.setFormatter(fmt)

   handler = RotatingFileHandler(
      "logs/batch.log", maxBytes=1_000_000, backupCount=5, encoding="utf-8")
   handler.setFormatter(fmt)


   root.addHandler(console)
   root.addHandler(handler)