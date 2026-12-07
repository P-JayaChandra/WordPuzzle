"""Adaptive difficulty recommendations based on recent round outcomes."""
from __future__ import annotations

from dataclasses import dataclass
from statistics import mean
from typing import Iterable

LEVELS = ("beginner", "intermediate", "advanced", "expert")


@dataclass(frozen=True)
class RoundResult:
    correct: bool
    elapsed_seconds: int
    hints_used: int = 0

    def normalized_speed(self, target_seconds: int) -> float:
        target = max(1, int(target_seconds))
        elapsed = max(0, int(self.elapsed_seconds))
        return min(2.0, target / max(1, elapsed))


def recommend_difficulty(results: Iterable[RoundResult], current: str = "intermediate") -> str:
    """Recommend at most one level change from the last five rounds."""
    if current not in LEVELS:
        current = "intermediate"
    sample = list(results)[-5:]
    if len(sample) < 3:
        return current
    accuracy = mean(1.0 if item.correct else 0.0 for item in sample)
    hint_rate = mean(min(3, max(0, item.hints_used)) / 3 for item in sample)
    speed = mean(item.normalized_speed(90) for item in sample)
    index = LEVELS.index(current)
    if accuracy >= .8 and hint_rate <= .25 and speed >= .75:
        return LEVELS[min(len(LEVELS) - 1, index + 1)]
    if accuracy <= .35 or hint_rate >= .8:
        return LEVELS[max(0, index - 1)]
    return current


def performance_summary(results: Iterable[RoundResult]) -> dict[str, float | int]:
    """Return small, JSON-friendly performance metrics for a player."""
    sample = list(results)
    if not sample:
        return {"rounds": 0, "accuracy": 0.0, "average_seconds": 0.0, "average_hints": 0.0}
    return {
        "rounds": len(sample),
        "accuracy": round(sum(item.correct for item in sample) / len(sample) * 100, 1),
        "average_seconds": round(mean(max(0, item.elapsed_seconds) for item in sample), 1),
        "average_hints": round(mean(max(0, item.hints_used) for item in sample), 2),
    }
