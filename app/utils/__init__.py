"""Shared utilities package."""

from app.utils.errors import register_error_handlers
from app.utils.formatters import (
    difficulty_badge_class,
    format_datetime_short,
    format_duration,
    format_number,
)
from app.utils.validators import (
    VALID_DIFFICULTIES,
    VALID_MODES,
    clamp_int,
    is_valid_word_token,
    sanitize_word,
    validate_choice,
    validate_email,
    validate_password_strength,
    validate_username,
)

__all__ = [
    "register_error_handlers",
    "difficulty_badge_class",
    "format_datetime_short",
    "format_duration",
    "format_number",
    "VALID_DIFFICULTIES",
    "VALID_MODES",
    "clamp_int",
    "is_valid_word_token",
    "sanitize_word",
    "validate_choice",
    "validate_email",
    "validate_password_strength",
    "validate_username",
]
