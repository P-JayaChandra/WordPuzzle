"""Stable daily challenge identifiers and calendar rotation utilities."""
from __future__ import annotations
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from typing import Sequence
import hmac

def normalize_day(value: date | datetime | str | None = None) -> date:
    if value is None:
        return datetime.now(timezone.utc).date()
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(value)

def daily_identifier(namespace: str, value: date | datetime | str | None = None) -> str:
    if not namespace:
        raise ValueError("namespace is required")
    day = normalize_day(value).isoformat()
    return sha256(f"{namespace}:{day}".encode("utf-8")).hexdigest()[:20]

def deterministic_index(secret: str, namespace: str, value: date | datetime | str, size: int) -> int:
    if not secret or size <= 0:
        raise ValueError("secret and positive size are required")
    day = normalize_day(value).isoformat()
    message = f"{namespace}:{day}".encode("utf-8")
    digest = hmac.new(secret.encode("utf-8"), message, sha256).digest()
    return int.from_bytes(digest[:8], "big") % size

def rotation_for_days(items: Sequence[str], start: date, days: int) -> list[str]:
    if days < 0:
        raise ValueError("days cannot be negative")
    if not items and days:
        raise ValueError("items cannot be empty")
    return [items[index % len(items)] for index in range(days)]

def challenge_window(value: date | datetime | str | None = None) -> tuple[datetime, datetime]:
    day = normalize_day(value)
    start = datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc)
    return start, start + timedelta(days=1)

def is_same_challenge_day(first: date | datetime | str, second: date | datetime | str) -> bool:
    return normalize_day(first) == normalize_day(second)
