"""Declarative achievement requirements and safe progress evaluation."""
from __future__ import annotations
from dataclasses import dataclass, field
from operator import ge, eq
from typing import Mapping, Any, Callable

_OPERATORS: dict[str, Callable[[float, float], bool]] = {"gte": ge, "eq": eq}

@dataclass(frozen=True)
class Requirement:
    metric: str
    threshold: float
    operator: str = "gte"

    def satisfied(self, metrics: Mapping[str, float]) -> bool:
        if self.operator not in _OPERATORS:
            raise ValueError(f"Unsupported requirement operator: {self.operator}")
        return _OPERATORS[self.operator](float(metrics.get(self.metric, 0)), self.threshold)

@dataclass(frozen=True)
class AchievementDefinition:
    achievement_id: str
    title: str
    description: str
    requirements: tuple[Requirement, ...]
    reward_xp: int = 0
    category: str = "general"

    def __post_init__(self) -> None:
        if not self.achievement_id or not self.title:
            raise ValueError("Achievement identifier and title are required")
        if self.reward_xp < 0:
            raise ValueError("reward_xp cannot be negative")

@dataclass
class AchievementProgress:
    unlocked: set[str] = field(default_factory=set)
    newly_unlocked: list[str] = field(default_factory=list)

    def evaluate(self, definitions: list[AchievementDefinition], metrics: Mapping[str, float]) -> list[AchievementDefinition]:
        awarded = []
        for definition in definitions:
            if definition.achievement_id in self.unlocked:
                continue
            if all(requirement.satisfied(metrics) for requirement in definition.requirements):
                self.unlocked.add(definition.achievement_id)
                self.newly_unlocked.append(definition.achievement_id)
                awarded.append(definition)
        return awarded

def default_achievements() -> list[AchievementDefinition]:
    return [
        AchievementDefinition("first_round", "First Steps", "Complete a first round", (Requirement("rounds", 1),), 25),
        AchievementDefinition("ten_wins", "Word Champion", "Win ten rounds", (Requirement("wins", 10),), 100),
        AchievementDefinition("streak_7", "Weekly Focus", "Reach a seven-day streak", (Requirement("streak", 7),), 150),
        AchievementDefinition("accuracy_90", "Careful Thinker", "Maintain strong accuracy", (Requirement("accuracy", 90),), 80),
        AchievementDefinition("vocabulary_100", "Word Collector", "Learn one hundred words", (Requirement("words_learned", 100),), 200),
    ]

def summarize_progress(definitions: list[AchievementDefinition], metrics: Mapping[str, float], unlocked: set[str]) -> dict[str, Any]:
    rows = []
    for item in definitions:
        total = len(item.requirements)
        complete = sum(requirement.satisfied(metrics) for requirement in item.requirements)
        rows.append({"id": item.achievement_id, "title": item.title, "unlocked": item.achievement_id in unlocked, "completed_requirements": complete, "total_requirements": total})
    return {"items": rows, "unlocked": len(unlocked), "available": len(definitions)}
