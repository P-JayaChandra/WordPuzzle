"""Player-skill estimation and bounded adaptive difficulty decisions."""
from __future__ import annotations
from dataclasses import dataclass
from math import exp, isfinite
from statistics import mean

@dataclass
class SkillProfile:
    rating: float = 1000.0
    uncertainty: float = 350.0
    observations: int = 0
    recent_accuracy: float = 0.5
    recent_speed: float = 0.5

    def update(self, accuracy: float, speed_score: float, expected: float | None = None) -> float:
        if not 0 <= accuracy <= 1 or not 0 <= speed_score <= 1:
            raise ValueError("accuracy and speed_score must be between zero and one")
        expectation = expected if expected is not None else 1 / (1 + exp((1000 - self.rating) / 400))
        actual = 0.7 * accuracy + 0.3 * speed_score
        k = max(12.0, self.uncertainty * 0.08)
        self.rating = max(100.0, min(3000.0, self.rating + k * (actual - expectation)))
        self.uncertainty = max(45.0, self.uncertainty * 0.94)
        self.observations += 1
        alpha = 0.25 if self.observations < 5 else 0.12
        self.recent_accuracy = (1 - alpha) * self.recent_accuracy + alpha * accuracy
        self.recent_speed = (1 - alpha) * self.recent_speed + alpha * speed_score
        return self.rating

@dataclass(frozen=True)
class DifficultyDecision:
    level: int
    reason: str
    confidence: float

class AdaptiveDifficulty:
    def __init__(self, minimum: int = 1, maximum: int = 5) -> None:
        if minimum < 1 or maximum < minimum:
            raise ValueError("Invalid difficulty bounds")
        self.minimum = minimum
        self.maximum = maximum

    def choose(self, profile: SkillProfile, current_level: int | None = None) -> DifficultyDecision:
        level = current_level or self.minimum
        if not self.minimum <= level <= self.maximum:
            raise ValueError("current level outside configured bounds")
        accuracy = profile.recent_accuracy
        speed = profile.recent_speed
        confidence = min(1.0, profile.observations / 12)
        if profile.observations < 3:
            return DifficultyDecision(level, "collecting_initial_results", confidence)
        if accuracy >= 0.88 and speed >= 0.65:
            target, reason = min(self.maximum, level + 1), "consistent_high_performance"
        elif accuracy < 0.45:
            target, reason = max(self.minimum, level - 1), "support_needed"
        elif accuracy < 0.62 and speed < 0.35:
            target, reason = max(self.minimum, level - 1), "accuracy_and_speed_below_target"
        else:
            target, reason = level, "maintain_current_challenge"
        return DifficultyDecision(target, reason, confidence)

def normalize_performance(samples: list[tuple[int, int]]) -> float:
    ratios = []
    for correct, total in samples:
        if total <= 0 or correct < 0 or correct > total:
            continue
        ratios.append(correct / total)
    return mean(ratios) if ratios else 0.0

def stable_level_from_rating(rating: float) -> int:
    if not isfinite(rating):
        raise ValueError("rating must be finite")
    return max(1, min(5, int((rating - 700) // 400) + 1))
