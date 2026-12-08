"""SQLAlchemy engine factory and small query helpers."""

import os
from sqlalchemy import create_engine
from .config import ConfigError



def get_engine(settings):
    url=settings.database_url
    if not url:
        raise ConfigError("Missing required environment variable: DATABASE_URL")
    engine=create_engine(url)
    return engine