"""Offline XP, rank, and streak calculations for Arcade Plus."""
from __future__ import annotations

from dataclasses import dataclass

RANKS = (
    (0, "Word Rookie"),
    (250, "Letter Scout"),
    (750, "Word Explorer"),
    (1600, "Puzzle Adept"),
    (3000, "Lexicon Master"),
    (5200, "Word Sage"),
    (8500, "Grand Linguist"),
)


@dataclass(frozen=True)
class ProgressSnapshot:
    total_xp: int
    rank: str
    next_rank: str | None
    xp_into_rank: int
    xp_to_next_rank: int


def snapshot(total_xp: int) -> ProgressSnapshot:
    """Map non-negative XP into a named rank and progress to the next rank."""
    xp = max(0, int(total_xp))
    current_index = 0
    for index, (threshold, _) in enumerate(RANKS):
        if xp >= threshold:
            current_index = index
    threshold, name = RANKS[current_index]
    if current_index == len(RANKS) - 1:
        return ProgressSnapshot(xp, name, None, xp - threshold, 0)
    next_threshold, next_name = RANKS[current_index + 1]
    return ProgressSnapshot(xp, name, next_name, xp - threshold, next_threshold - xp)


def award_xp(score: int, first_win_bonus: bool = False, daily_bonus: bool = False) -> int:
    """Convert arcade score to a capped XP award."""
    base = max(0, min(500, int(score))) // 5
    return min(150, base + (15 if first_win_bonus else 0) + (10 if daily_bonus else 0))


def update_streak(previous: int, won: bool) -> int:
    """Increment a winning streak or reset it after an unsuccessful round."""
    return min(999, max(0, int(previous)) + 1) if won else 0
