"""Progressive hint plans with transparent costs and reveal tracking."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, Mapping

class HintTier(IntEnum):
    NUDGE = 1
    CLUE = 2
    REVEAL = 3

@dataclass(frozen=True)
class Hint:
    tier: HintTier
    text: str
    cost: int
    payload: Mapping[str, Any] = field(default_factory=dict)

@dataclass
class HintState:
    puzzle_id: str
    viewed_tiers: set[HintTier] = field(default_factory=set)
    spent_points: int = 0

    def can_view(self, hint: Hint, balance: int) -> bool:
        return hint.tier not in self.viewed_tiers and balance >= hint.cost

    def apply(self, hint: Hint, balance: int) -> int:
        if not self.can_view(hint, balance):
            raise ValueError("Hint already viewed or insufficient points")
        self.viewed_tiers.add(hint.tier)
        self.spent_points += hint.cost
        return balance - hint.cost

class HintPlan:
    def __init__(self, hints: list[Hint]) -> None:
        ordered = sorted(hints, key=lambda item: item.tier)
        tiers = [item.tier for item in ordered]
        if len(tiers) != len(set(tiers)):
            raise ValueError("A hint plan may contain only one hint per tier")
        if any(item.cost < 0 for item in ordered):
            raise ValueError("Hint costs cannot be negative")
        self.hints = ordered

    def next_hint(self, state: HintState, balance: int) -> Hint | None:
        for hint in self.hints:
            if state.can_view(hint, balance):
                return hint
        return None

    def reveal_sequence(self, state: HintState) -> list[Hint]:
        return [hint for hint in self.hints if hint.tier in state.viewed_tiers]

def mask_word(word: str, reveal_positions: set[int]) -> str:
    return "".join(char if index in reveal_positions else "_" for index, char in enumerate(word))

def letter_reveal_hint(answer: str, guesses: int, tier: HintTier = HintTier.CLUE) -> Hint:
    if not answer or guesses < 0:
        raise ValueError("answer is required and guesses cannot be negative")
    reveal_count = min(len(answer), max(1, guesses + 1))
    payload = {"positions": list(range(reveal_count)), "pattern": mask_word(answer, set(range(reveal_count)))}
    return Hint(tier, "Reveal a few letter positions", 15 * int(tier), payload)
