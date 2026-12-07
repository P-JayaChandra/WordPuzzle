"""Composable scoring rules for timed and untimed WordVerse games."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

@dataclass(frozen=True)
class ScoreInput:
    correct: int = 0
    incorrect: int = 0
    hints_used: int = 0
    elapsed_seconds: float = 0.0
    difficulty: int = 1
    combo_peak: int = 0
    perfect_round: bool = False

@dataclass(frozen=True)
class ScoreBreakdown:
    base: int
    difficulty_bonus: int
    speed_bonus: int
    combo_bonus: int
    perfect_bonus: int
    hint_penalty: int
    error_penalty: int
    total: int

class ScoringPolicy:
    def __init__(self, base_per_correct: int = 100, hint_cost: int = 25, error_cost: int = 10, speed_window: float = 60.0) -> None:
        if min(base_per_correct, hint_cost, error_cost) < 0 or speed_window <= 0:
            raise ValueError("Scoring policy values must be non-negative and speed_window positive")
        self.base_per_correct = base_per_correct
        self.hint_cost = hint_cost
        self.error_cost = error_cost
        self.speed_window = speed_window

    def calculate(self, item: ScoreInput) -> ScoreBreakdown:
        values = (item.correct, item.incorrect, item.hints_used, item.combo_peak, item.difficulty)
        if any(int(x) < 0 for x in values) or item.elapsed_seconds < 0:
            raise ValueError("Score inputs cannot be negative")
        difficulty = max(1, min(5, int(item.difficulty)))
        base = item.correct * self.base_per_correct
        difficulty_bonus = base * (difficulty - 1) // 4
        speed_ratio = max(0.0, min(1.0, (self.speed_window - item.elapsed_seconds) / self.speed_window))
        speed_bonus = int(item.correct * 30 * speed_ratio)
        combo_bonus = max(0, item.combo_peak - 1) * 15
        perfect_bonus = 100 if item.perfect_round and item.incorrect == 0 else 0
        hint_penalty = item.hints_used * self.hint_cost
        error_penalty = item.incorrect * self.error_cost
        raw = base + difficulty_bonus + speed_bonus + combo_bonus + perfect_bonus - hint_penalty - error_penalty
        return ScoreBreakdown(base, difficulty_bonus, speed_bonus, combo_bonus, perfect_bonus, hint_penalty, error_penalty, max(0, raw))

def grade_accuracy(correct: int, incorrect: int) -> Decimal:
    if correct < 0 or incorrect < 0:
        raise ValueError("Counts cannot be negative")
    total = correct + incorrect
    if total == 0:
        return Decimal("0.0")
    return (Decimal(correct) * Decimal(100) / Decimal(total)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

def score_percentile(score: int, reference_scores: Iterable[int]) -> float:
    values = sorted(int(x) for x in reference_scores)
    if not values:
        return 0.0
    below = sum(1 for value in values if value < score)
    equal = sum(1 for value in values if value == score)
    return round((below + equal / 2) * 100 / len(values), 2)

class ComboTracker:
    def __init__(self, reset_on_error: bool = True) -> None:
        self.current = 0
        self.peak = 0
        self.reset_on_error = reset_on_error

    def record(self, correct: bool) -> int:
        if correct:
            self.current += 1
            self.peak = max(self.peak, self.current)
        elif self.reset_on_error:
            self.current = 0
        return self.current

    def multiplier(self, cap: float = 3.0) -> float:
        if cap < 1:
            raise ValueError("cap must be at least one")
        return min(cap, 1.0 + max(0, self.current - 1) * 0.1)
