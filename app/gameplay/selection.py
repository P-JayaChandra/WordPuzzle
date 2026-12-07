"""Reproducible weighted puzzle selection with eligibility constraints."""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
from random import Random
from typing import Iterable, Sequence

@dataclass(frozen=True)
class PuzzleCandidate:
    puzzle_id: str
    game_id: str
    difficulty: int
    tags: frozenset[str] = frozenset()
    weight: float = 1.0
    active: bool = True

    def __post_init__(self) -> None:
        if not self.puzzle_id or not self.game_id:
            raise ValueError("Puzzle and game identifiers are required")
        if not 1 <= self.difficulty <= 5:
            raise ValueError("difficulty must be between one and five")
        if self.weight <= 0:
            raise ValueError("weight must be positive")

class PuzzleSelector:
    def __init__(self, candidates: Iterable[PuzzleCandidate]) -> None:
        self._items = tuple(candidates)
        ids = [item.puzzle_id for item in self._items]
        if len(ids) != len(set(ids)):
            raise ValueError("Puzzle identifiers must be unique")

    def eligible(self, game_id: str | None = None, difficulty: int | None = None, required_tags: set[str] | None = None, excluded_ids: set[str] | None = None) -> list[PuzzleCandidate]:
        required = required_tags or set()
        excluded = excluded_ids or set()
        return [
            item for item in self._items
            if item.active
            and (game_id is None or item.game_id == game_id)
            and (difficulty is None or item.difficulty == difficulty)
            and required.issubset(item.tags)
            and item.puzzle_id not in excluded
        ]

    @staticmethod
    def _seed(seed: str | int) -> int:
        digest = sha256(str(seed).encode("utf-8")).digest()
        return int.from_bytes(digest[:8], "big")

    def choose(self, seed: str | int, **filters: object) -> PuzzleCandidate:
        pool = self.eligible(**filters)
        if not pool:
            raise LookupError("No eligible puzzles match the selection filters")
        rng = Random(self._seed(seed))
        total = sum(item.weight for item in pool)
        point = rng.random() * total
        for item in pool:
            point -= item.weight
            if point <= 0:
                return item
        return pool[-1]

    def sample(self, seed: str | int, count: int, **filters: object) -> list[PuzzleCandidate]:
        if count < 0:
            raise ValueError("count cannot be negative")
        pool = self.eligible(**filters)
        rng = Random(self._seed(seed))
        rng.shuffle(pool)
        return pool[:count]

def balance_difficulty(candidates: Sequence[PuzzleCandidate], target: int) -> list[PuzzleCandidate]:
    if not candidates:
        return []
    return sorted(candidates, key=lambda item: (abs(item.difficulty - target), -item.weight, item.puzzle_id))
