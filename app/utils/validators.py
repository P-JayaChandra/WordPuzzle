"""Input validation and sanitization helpers for WordVerse."""

from __future__ import annotations

import re
from typing import Iterable

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
ALPHA_WORD_RE = re.compile(r"^[A-Za-z]{2,48}$")

VALID_DIFFICULTIES = ("beginner", "intermediate", "advanced", "expert")
VALID_MODES = ("practice", "daily", "weekly", "timed")


def validate_username(username: str) -> tuple[bool, str]:
    """Validate username format and length."""
    cleaned = (username or "").strip()
    if not cleaned:
        return False, "Username is required."
    if not USERNAME_RE.match(cleaned):
        return (
            False,
            "Username must be 3–32 characters using letters, numbers, underscores, dots, or hyphens.",
        )
    return True, cleaned


def validate_email(email: str) -> tuple[bool, str]:
    """Validate email syntax offline without external DNS lookups."""
    cleaned = (email or "").strip().lower()
    if not cleaned or len(cleaned) > 120:
        return False, "A valid email address (up to 120 characters) is required."
    if not EMAIL_RE.match(cleaned):
        return False, "Please enter a valid email address."
    return True, cleaned


def validate_password_strength(password: str) -> tuple[bool, str]:
    """Enforce strong local password policy."""
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password) > 128:
        return False, "Password must not exceed 128 characters."
    if not any(ch.isalpha() for ch in password):
        return False, "Password must include at least one letter."
    if not any(ch.isdigit() for ch in password):
        return False, "Password must include at least one number."
    return True, ""


def sanitize_word(raw_word: str) -> str:
    """Normalize a word to uppercase ASCII letters only."""
    return re.sub(r"[^A-Za-z]", "", (raw_word or "").strip()).upper()


def is_valid_word_token(raw_word: str, min_len: int = 2, max_len: int = 48) -> bool:
    """Return True if raw_word is strictly alphabetic within length bounds."""
    cleaned = (raw_word or "").strip()
    return bool(ALPHA_WORD_RE.match(cleaned)) and min_len <= len(cleaned) <= max_len


def validate_choice(value: str, allowed: Iterable[str], default: str) -> str:
    """Return normalized value if it is in allowed, else return default."""
    cleaned = (value or "").strip().lower()
    allowed_set = set(allowed)
    return cleaned if cleaned in allowed_set else default


def clamp_int(value: object, minimum: int, maximum: int, default: int) -> int:
    """Safely parse and clamp an integer within [minimum, maximum]."""
    try:
        parsed = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, parsed))
