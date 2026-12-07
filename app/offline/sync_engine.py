"""Idempotent offline event synchronization primitives."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from typing import Any, Iterable, Mapping
import json


@dataclass(frozen=True)
class SyncEvent:
    event_id: str
    aggregate_id: str
    event_type: str
    payload: Mapping[str, Any]
    occurred_at: str
    device_id: str
    sequence: int

    @classmethod
    def create(cls, aggregate_id: str, event_type: str, payload: Mapping[str, Any],
               device_id: str, sequence: int, occurred_at: datetime | None = None) -> "SyncEvent":
        timestamp = occurred_at or datetime.now(timezone.utc)
        if timestamp.tzinfo is None:
            raise ValueError("occurred_at must be timezone-aware")
        canonical = json.dumps(
            [aggregate_id, event_type, payload, device_id, sequence, timestamp.isoformat()],
            sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        )
        event_id = sha256(canonical.encode("utf-8")).hexdigest()
        return cls(event_id, aggregate_id, event_type, dict(payload),
                   timestamp.isoformat(), device_id, sequence)


@dataclass
class SyncResult:
    accepted: list[SyncEvent]
    duplicates: list[str]
    rejected: list[tuple[str, str]]


def merge_events(existing: Iterable[SyncEvent], incoming: Iterable[SyncEvent]) -> SyncResult:
    """Merge immutable events; identical IDs are duplicates, malformed events reject."""
    known = {event.event_id for event in existing}
    accepted: list[SyncEvent] = []
    duplicates: list[str] = []
    rejected: list[tuple[str, str]] = []
    for event in incoming:
        if not event.event_id or not event.aggregate_id or not event.device_id:
            rejected.append((event.event_id, "missing required identity"))
            continue
        if event.sequence < 0:
            rejected.append((event.event_id, "sequence cannot be negative"))
            continue
        try:
            timestamp = datetime.fromisoformat(event.occurred_at)
            if timestamp.tzinfo is None:
                raise ValueError
        except (TypeError, ValueError):
            rejected.append((event.event_id, "timestamp must be ISO-8601 with timezone"))
            continue
        if event.event_id in known:
            duplicates.append(event.event_id)
            continue
        known.add(event.event_id)
        accepted.append(event)
    accepted.sort(key=lambda item: (item.occurred_at, item.device_id, item.sequence, item.event_id))
    return SyncResult(accepted, duplicates, rejected)


def materialize_progress(events: Iterable[SyncEvent]) -> dict[str, dict]:
    """Fold recognized progress events without allowing negative counters."""
    state: dict[str, dict] = {}
    ordered = sorted(events, key=lambda item: (item.occurred_at, item.device_id, item.sequence))
    for event in ordered:
        record = state.setdefault(event.aggregate_id, {"plays": 0, "wins": 0, "xp": 0, "last_event": None})
        payload = event.payload
        if event.event_type == "game.completed":
            record["plays"] += 1
            record["wins"] += int(bool(payload.get("won")))
            record["xp"] += max(0, int(payload.get("xp", 0)))
        elif event.event_type == "xp.adjusted":
            record["xp"] = max(0, record["xp"] + int(payload.get("delta", 0)))
        record["last_event"] = event.event_id
    return state
