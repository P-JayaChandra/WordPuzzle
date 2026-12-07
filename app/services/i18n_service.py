"""Offline localization (i18n) loader and translation helper."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from flask import current_app, session
from flask_login import current_user

LOCALE_NAMES: dict[str, str] = {
    "en": "English",
    "es": "Español",
    "fr": "Français",
    "de": "Deutsch",
    "pt": "Português",
}


@lru_cache(maxsize=8)
def load_locale_bundle(locales_dir_str: str, locale: str) -> dict[str, str]:
    """Load and cache JSON translation bundle for a locale."""
    locales_dir = Path(locales_dir_str)
    target = locales_dir / f"{locale}.json"
    if not target.exists():
        target = locales_dir / "en.json"
    if not target.exists():
        return {}
    return json.loads(target.read_text(encoding="utf-8"))


def get_active_locale() -> str:
    """Resolve current user/session locale safely."""
    supported = current_app.config.get("SUPPORTED_LOCALES", ("en", "es", "fr"))
    default_locale = current_app.config.get("DEFAULT_LOCALE", "en")

    if current_user.is_authenticated and getattr(current_user, "settings", None):
        user_loc = current_user.settings.locale
        if user_loc in supported:
            return user_loc

    sess_loc = session.get("locale")
    if sess_loc in supported:
        return sess_loc
    return default_locale


def translate(key: str, default: str | None = None, locale: str | None = None) -> str:
    """Translate a UI key using the active or specified offline locale bundle."""
    active_locale = locale or get_active_locale()
    locales_dir = str(current_app.config["LOCALES_DIR"])
    bundle = load_locale_bundle(locales_dir, active_locale)
    if key in bundle:
        return bundle[key]
    fallback = load_locale_bundle(locales_dir, "en")
    if key in fallback:
        return fallback[key]
    return default if default is not None else key


def get_i18n_context() -> dict[str, Any]:
    """Provide Jinja template helper `t` and locale metadata."""
    active = get_active_locale()
    return {
        "active_locale": active,
        "locale_names": LOCALE_NAMES,
        "t": lambda key, default=None: translate(key, default=default, locale=active),
    }
