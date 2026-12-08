"""Settings loader: reads config/config.yaml and environment variables (DATABASE_URL)."""
import yaml
import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv


class ConfigError(Exception):
    """Raised when configuration is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    database_url: str
    config: dict


def load_settings():
    load_dotenv()

    conf_path = Path("config/config.yaml")
    if not conf_path.is_file():
        raise ConfigError(f"Config file not found: {conf_path.resolve()}")

    with conf_path.open() as f:
        config = yaml.safe_load(f) or {}

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        raise ConfigError("Missing required environment variable: DATABASE_URL")

    return Settings(database_url=db_url, config=config)