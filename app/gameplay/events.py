"""In-process domain event journal with idempotent append semantics."""
from __future__ import annotations
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from hashlib import sha256
from typing import Any, Iterable, Mapping
import json

@dataclass(frozen=True)
class DomainEvent:
    event_id: str
    event_type: str
    aggregate_id: str
    occurred_at: str
    payload: Mapping[str, Any]
    version: int = 1

    @classmethod
    def create(cls, event_type: str, aggregate_id: str, payload: Mapping[str, Any], event_id: str | None = None) -> "DomainEvent":
        if not event_type or not aggregate_id:
            raise ValueError("event_type and aggregate_id are required")
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        identifier = event_id or sha256(f"{event_type}|{aggregate_id}|{canonical}".encode()).hexdigest()
        return cls(identifier, event_type, aggregate_id, datetime.now(timezone.utc).isoformat(), dict(payload))

class EventJournal:
    def __init__(self) -> None:
        self._events: list[DomainEvent] = []
        self._ids: set[str] = set()

    def append(self, event: DomainEvent) -> bool:
        if event.event_id in self._ids:
            return False
        self._events.append(event)
        self._ids.add(event.event_id)
        return True

    def extend(self, events: Iterable[DomainEvent]) -> int:
        return sum(1 for event in events if self.append(event))

    def for_aggregate(self, aggregate_id: str, after_version: int = 0) -> list[DomainEvent]:
        return [event for event in self._events if event.aggregate_id == aggregate_id and event.version > after_version]

    def count(self, event_type: str | None = None) -> int:
        return sum(1 for event in self._events if event_type is None or event.event_type == event_type)

    def export(self) -> list[dict[str, Any]]:
        return [asdict(event) for event in self._events]

    def clear_older_than(self, cutoff_iso: str) -> int:
        retained = [event for event in self._events if event.occurred_at >= cutoff_iso]
        removed = len(self._events) - len(retained)
        self._events = retained
        self._ids = {event.event_id for event in retained}
        return removed
