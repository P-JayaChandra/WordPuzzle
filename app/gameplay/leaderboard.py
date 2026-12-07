"""Stable leaderboard ranking, tie handling and cursor pagination."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable, Sequence

@dataclass(frozen=True)
class LeaderboardEntry:
    player_id: str
    display_name: str
    score: int
    achieved_at: str
    games_played: int = 0

@dataclass(frozen=True)
class RankedEntry:
    rank: int
    competition_rank: int
    entry: LeaderboardEntry

class Leaderboard:
    def __init__(self, entries: Iterable[LeaderboardEntry] = ()) -> None:
        self._entries: dict[str, LeaderboardEntry] = {}
        for entry in entries:
            self.upsert(entry)

    def upsert(self, entry: LeaderboardEntry) -> None:
        if not entry.player_id:
            raise ValueError("player_id is required")
        current = self._entries.get(entry.player_id)
        if current is None or (entry.score, entry.achieved_at) > (current.score, current.achieved_at):
            self._entries[entry.player_id] = entry

    def ranked(self) -> list[RankedEntry]:
        ordered = sorted(self._entries.values(), key=lambda item: (-item.score, item.achieved_at, item.player_id))
        result = []
        previous_score = None
        competition_rank = 0
        for index, entry in enumerate(ordered, start=1):
            if entry.score != previous_score:
                competition_rank = index
                previous_score = entry.score
            result.append(RankedEntry(index, competition_rank, entry))
        return result

    def page(self, offset: int = 0, limit: int = 25) -> list[RankedEntry]:
        if offset < 0 or limit < 1 or limit > 500:
            raise ValueError("Invalid leaderboard page")
        return self.ranked()[offset:offset + limit]

    def around_player(self, player_id: str, radius: int = 3) -> list[RankedEntry]:
        if radius < 0:
            raise ValueError("radius cannot be negative")
        rows = self.ranked()
        position = next((index for index, row in enumerate(rows) if row.entry.player_id == player_id), None)
        if position is None:
            return []
        return rows[max(0, position-radius):position+radius+1]

    def count(self) -> int:
        return len(self._entries)
