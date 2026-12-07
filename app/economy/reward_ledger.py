"""Idempotent XP ledger for replay-safe rewards."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class LedgerEntry:
    entry_id: str
    user_id: str
    source: str
    amount: int
    created_at: str
    description: str = ""


class RewardLedger:
    def __init__(self, entries: Iterable[LedgerEntry] = (), daily_cap: int = 5000):
        self._entries = list(entries)
        self._ids = {entry.entry_id for entry in self._entries}
        self.daily_cap = max(0, int(daily_cap))

    @property
    def entries(self) -> tuple[LedgerEntry, ...]:
        return tuple(self._entries)

    def balance(self, user_id: str) -> int:
        return sum(entry.amount for entry in self._entries if entry.user_id == user_id)

    def award(self, entry: LedgerEntry) -> bool:
        if not entry.entry_id or not entry.user_id or not entry.source:
            raise ValueError("ledger identity fields are required")
        if entry.amount <= 0:
            raise ValueError("award amount must be positive")
        if entry.entry_id in self._ids:
            return False
        earned_today = sum(
            item.amount for item in self._entries
            if item.user_id == entry.user_id and item.created_at[:10] == entry.created_at[:10]
        )
        if earned_today + entry.amount > self.daily_cap:
            raise ValueError("daily reward cap would be exceeded")
        self._entries.append(entry)
        self._ids.add(entry.entry_id)
        return True

    def audit(self, user_id: str | None = None) -> dict:
        entries = [entry for entry in self._entries if user_id is None or entry.user_id == user_id]
        return {
            "entry_count": len(entries),
            "positive_total": sum(max(0, item.amount) for item in entries),
            "negative_total": sum(min(0, item.amount) for item in entries),
            "users": len({item.user_id for item in entries}),
            "duplicate_ids": len(entries) - len({item.entry_id for item in entries}),
        }
