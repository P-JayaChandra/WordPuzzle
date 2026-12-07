"""Skill-aware matchmaking queue and Elo rating updates."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from math import pow
from typing import Iterable

@dataclass(frozen=True)
class QueueEntry:
    player_id: str
    rating: float
    queued_at: datetime
    region: str = "global"
    game_mode: str = "classic"

@dataclass(frozen=True)
class MatchPair:
    first: QueueEntry
    second: QueueEntry
    rating_gap: float
    wait_seconds: float

class MatchmakingQueue:
    def __init__(self, base_tolerance: float = 100, expansion_per_second: float = 2.0, max_tolerance: float = 600) -> None:
        if base_tolerance < 0 or expansion_per_second < 0 or max_tolerance < base_tolerance:
            raise ValueError("Invalid matchmaking tolerance settings")
        self.base_tolerance = base_tolerance
        self.expansion_per_second = expansion_per_second
        self.max_tolerance = max_tolerance
        self._entries: dict[str, QueueEntry] = {}

    def enqueue(self, entry: QueueEntry) -> None:
        if not entry.player_id:
            raise ValueError("player_id is required")
        self._entries[entry.player_id] = entry

    def remove(self, player_id: str) -> bool:
        return self._entries.pop(player_id, None) is not None

    def find_match(self, player_id: str, now: datetime | None = None) -> MatchPair | None:
        current = now or datetime.now(timezone.utc)
        source = self._entries.get(player_id)
        if source is None:
            return None
        waited = max(0.0, (current - source.queued_at).total_seconds())
        tolerance = min(self.max_tolerance, self.base_tolerance + waited * self.expansion_per_second)
        candidates = []
        for candidate in self._entries.values():
            if candidate.player_id == player_id:
                continue
            if candidate.region != source.region or candidate.game_mode != source.game_mode:
                continue
            gap = abs(candidate.rating - source.rating)
            if gap <= tolerance:
                candidates.append((gap, candidate.queued_at, candidate))
        if not candidates:
            return None
        gap, _, opponent = min(candidates, key=lambda item: (item[0], item[1]))
        self.remove(player_id)
        self.remove(opponent.player_id)
        return MatchPair(source, opponent, gap, waited)

    def waiting_players(self) -> list[QueueEntry]:
        return sorted(self._entries.values(), key=lambda item: item.queued_at)

def expected_score(rating_a: float, rating_b: float) -> float:
    return 1 / (1 + pow(10, (rating_b - rating_a) / 400))

def update_elo(rating: float, opponent_rating: float, outcome: float, k_factor: float = 32) -> float:
    if not 0 <= outcome <= 1 or k_factor <= 0:
        raise ValueError("outcome must be 0..1 and k_factor positive")
    return round(rating + k_factor * (outcome - expected_score(rating, opponent_rating)), 2)

def update_rating_pair(first: float, second: float, first_score: float, k_factor: float = 32) -> tuple[float, float]:
    new_first = update_elo(first, second, first_score, k_factor)
    new_second = update_elo(second, first, 1 - first_score, k_factor)
    return new_first, new_second
