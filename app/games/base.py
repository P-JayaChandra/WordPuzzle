"""Abstract base contract and shared helpers for all eight WordVerse game engines."""

from __future__ import annotations

import json
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from app.models import GameSession
from app.services.streak_service import StreakService


@dataclass(frozen=True)
class GameMetadata:
    slug: str
    name: str
    tagline: str
    description: str
    instructions: str
    icon: str
    accent_color: str
    base_xp: int
    sort_order: int


DIFFICULTY_TIME_LIMITS: dict[str, int] = {
    "beginner": 420,
    "intermediate": 300,
    "advanced": 240,
    "expert": 180,
}

DIFFICULTY_SCORE_MULT: dict[str, float] = {
    "beginner": 1.0,
    "intermediate": 1.25,
    "advanced": 1.5,
    "expert": 2.0,
}


class BaseGameEngine(ABC):
    """Shared lifecycle interface for generating, updating, hinting, and scoring games."""

    metadata: GameMetadata

    @staticmethod
    def build_rng(mode: str, slug: str, seed_override: int | None = None) -> random.Random:
        """Create a deterministic RNG for daily/weekly modes or fresh RNG for practice."""
        if seed_override is not None:
            return random.Random(seed_override)
        if mode in {"daily", "weekly"}:
            return StreakService.deterministic_rng(slug, StreakService.today_utc(), mode)
        return random.Random()

    @staticmethod
    def load_state(session_obj: GameSession) -> dict[str, Any]:
        """Deserialize session state_json safely."""
        try:
            data = json.loads(session_obj.state_json or "{}")
            return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, TypeError):
            return {}

    @staticmethod
    def save_state(session_obj: GameSession, state: dict[str, Any]) -> None:
        """Serialize updated engine state back into GameSession."""
        session_obj.state_json = json.dumps(state)

    @staticmethod
    def time_limit_for(difficulty: str, multiplier: float = 1.0) -> int:
        base = DIFFICULTY_TIME_LIMITS.get(difficulty, 300)
        return max(60, int(round(base * multiplier)))

    @abstractmethod
    def create_initial_state(
        self,
        difficulty: str,
        mode: str,
        exclude_words: set[str],
        seed_words: list[str] | None = None,
        rng: random.Random | None = None,
    ) -> tuple[dict[str, Any], list[str], int]:
        """Return (state_dict, used_words_list, time_limit_seconds)."""

    @abstractmethod
    def public_state(self, state: dict[str, Any], reveal_solution: bool = False) -> dict[str, Any]:
        """Return client-safe state hiding secret answers until the round finishes."""

    @abstractmethod
    def process_action(
        self,
        state: dict[str, Any],
        action: str,
        payload: dict[str, Any],
        difficulty: str,
        elapsed_seconds: int = 0,
    ) -> dict[str, Any]:
        """Process a player move/hint/submit and return structured feedback + completion status."""
