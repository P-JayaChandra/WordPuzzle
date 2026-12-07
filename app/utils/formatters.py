"""Display formatting helpers for WordVerse templates and services."""

from __future__ import annotations

from datetime import datetime


def format_duration(seconds: int | None) -> str:
    """Format elapsed seconds as MM:SS or HH:MM:SS."""
    if seconds is None or seconds < 0:
        return "00:00"
    total = int(seconds)
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def format_number(value: int | float | None) -> str:
    """Format numbers with thousands separators."""
    if value is None:
        return "0"
    if isinstance(value, float):
        return f"{value:,.1f}"
    return f"{int(value):,}"


def format_datetime_short(dt: datetime | None) -> str:
    """Format a UTC datetime for compact display."""
    if dt is None:
        return "—"
    return dt.strftime("%Y-%m-%d %H:%M")


def difficulty_badge_class(difficulty: str) -> str:
    """Map difficulty level to a Bootstrap/WordVerse badge CSS class."""
    mapping = {
        "beginner": "badge-diff-beginner",
        "intermediate": "badge-diff-intermediate",
        "advanced": "badge-diff-advanced",
        "expert": "badge-diff-expert",
    }
    return mapping.get((difficulty or "").lower(), "badge-diff-intermediate")
