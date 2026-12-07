"""Environment-based configuration classes for WordVerse."""

from __future__ import annotations

import os
import secrets
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None, default: int) -> int:
    if value is None:
        return default
    try:
        return int(value.strip())
    except ValueError:
        return default


class Config:
    """Base configuration shared across all environments."""

    APP_NAME: str = "WordVerse"
    APP_VERSION: str = "1.0.0"
    BASE_DIR: Path = BASE_DIR
    INSTANCE_DIR: Path = INSTANCE_DIR
    DATA_DIR: Path = BASE_DIR / "app" / "data"
    LOCALES_DIR: Path = DATA_DIR / "locales"
    LOG_DIR: Path = BASE_DIR / "logs"

    # Security: never hardcode a production secret; fallback is ephemeral per-process for dev convenience
    SECRET_KEY: str = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    WTF_CSRF_ENABLED: bool = _parse_bool(os.environ.get("WTF_CSRF_ENABLED"), True)
    WTF_CSRF_TIME_LIMIT: int = 3600

    # Database
    SQLALCHEMY_DATABASE_URI: str = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{(INSTANCE_DIR / 'wordverse.db').as_posix()}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    SQLALCHEMY_ENGINE_OPTIONS: dict = {
        "pool_pre_ping": True,
    }

    # Session & Cookies
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "Lax"
    SESSION_COOKIE_SECURE: bool = _parse_bool(os.environ.get("SESSION_COOKIE_SECURE"), False)
    PERMANENT_SESSION_LIFETIME: timedelta = timedelta(days=7)
    REMEMBER_COOKIE_HTTPONLY: bool = True
    REMEMBER_COOKIE_SAMESITE: str = "Lax"
    REMEMBER_COOKIE_DURATION: timedelta = timedelta(days=14)

    # Rate Limiting (local in-memory/SQLite-backed)
    LOGIN_RATE_LIMIT_MAX_ATTEMPTS: int = _parse_int(
        os.environ.get("LOGIN_RATE_LIMIT_MAX_ATTEMPTS"), 5
    )
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = _parse_int(
        os.environ.get("LOGIN_RATE_LIMIT_WINDOW_SECONDS"), 300
    )

    # Localization & Pagination
    SUPPORTED_LOCALES: tuple[str, ...] = ("en", "es", "fr", "de", "pt")
    DEFAULT_LOCALE: str = os.environ.get("DEFAULT_LOCALE", "en")
    ITEMS_PER_PAGE: int = 20
    MAX_CONTENT_LENGTH: int = 2 * 1024 * 1024
    TRUST_PROXY_HEADERS: bool = _parse_bool(os.environ.get("TRUST_PROXY_HEADERS"), False)

    # Logging
    LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "INFO")


class DevelopmentConfig(Config):
    """Development configuration with debug logging enabled."""

    DEBUG: bool = True
    TESTING: bool = False


class TestingConfig(Config):
    """Isolated testing configuration using in-memory SQLite."""

    DEBUG: bool = False
    TESTING: bool = True
    WTF_CSRF_ENABLED: bool = False
    SQLALCHEMY_DATABASE_URI: str = "sqlite:///:memory:"
    LOGIN_RATE_LIMIT_MAX_ATTEMPTS: int = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 60


class ProductionConfig(Config):
    """Hardened production configuration."""

    DEBUG: bool = False
    TESTING: bool = False
    SESSION_COOKIE_SECURE: bool = _parse_bool(os.environ.get("SESSION_COOKIE_SECURE"), True)
    REMEMBER_COOKIE_SECURE: bool = True


CONFIG_MAP: dict[str, type[Config]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(env_name: str | None = None) -> type[Config]:
    """Return the configuration class matching the requested environment."""
    resolved = (env_name or os.environ.get("FLASK_ENV") or "development").strip().lower()
    return CONFIG_MAP.get(resolved, DevelopmentConfig)
