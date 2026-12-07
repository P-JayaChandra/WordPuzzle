"""Portable user-data export helpers with explicit field allowlists."""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Mapping, Iterable
import json


USER_FIELDS = ("id", "username", "display_name", "created_at", "locale")
SCORE_FIELDS = ("game_slug", "score", "won", "accuracy", "duration_seconds", "created_at")
ACHIEVEMENT_FIELDS = ("slug", "name", "unlocked_at")


def _pick(record: Mapping, allowed: Iterable[str]) -> dict:
    return {key: record[key] for key in allowed if key in record}


def build_user_export(user: Mapping, scores: Iterable[Mapping] = (),
                      achievements: Iterable[Mapping] = (), exported_at: datetime | None = None) -> dict:
    """Build a minimal export; credentials, tokens, emails, and IPs are never copied."""
    timestamp = exported_at or datetime.now(timezone.utc)
    if timestamp.tzinfo is None:
        raise ValueError("export timestamp must be timezone-aware")
    return {
        "schema_version": 1,
        "exported_at": timestamp.isoformat(),
        "user": _pick(user, USER_FIELDS),
        "scores": [_pick(item, SCORE_FIELDS) for item in scores],
        "achievements": [_pick(item, ACHIEVEMENT_FIELDS) for item in achievements],
    }


def serialize_export(payload: Mapping) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2, default=str)


def validate_export(payload: Mapping) -> list[str]:
    errors = []
    if not isinstance(payload, Mapping):
        return ["export must be an object"]
    if payload.get("schema_version") != 1:
        errors.append("unsupported schema version")
    if not isinstance(payload.get("user"), Mapping):
        errors.append("user section must be an object")
    for section in ("scores", "achievements"):
        if not isinstance(payload.get(section), list):
            errors.append(f"{section} section must be a list")
    forbidden = {"password", "password_hash", "session_token", "csrf_token", "ip_address", "email"}
    def walk(value, path="$"):
        if isinstance(value, Mapping):
            for key, nested in value.items():
                if str(key).casefold() in forbidden:
                    errors.append(f"forbidden field at {path}.{key}")
                walk(nested, f"{path}.{key}")
        elif isinstance(value, list):
            for index, nested in enumerate(value):
                walk(nested, f"{path}[{index}]")
    walk(payload)
    return errors


def parse_export(raw: str) -> dict:
    try:
        payload = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid JSON export") from exc
    errors = validate_export(payload)
    if errors:
        raise ValueError("; ".join(errors))
    return payload
