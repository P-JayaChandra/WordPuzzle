"""Small in-memory round lifecycle state machine independent of Flask."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.advanced_games.engine import ArcadeError, create_round, evaluate_answer, make_hint, score_round


@dataclass
class RoundManager:
    game: str
    difficulty: str = "intermediate"
    seed: int | None = None
    max_attempts: int = 3
    puzzle: dict[str, Any] = field(init=False)
    attempts: int = field(default=0, init=False)
    hints_used: int = field(default=0, init=False)
    completed: bool = field(default=False, init=False)
    won: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        self.max_attempts = max(1, min(10, int(self.max_attempts)))
        self.puzzle = create_round(self.game, self.difficulty, self.seed)

    def public_puzzle(self) -> dict[str, Any]:
        return {key: value for key, value in self.puzzle.items() if key not in {"answer", "explanation"}}

    def submit(self, answer: Any, elapsed_seconds: int = 0) -> dict[str, Any]:
        if self.completed:
            raise ArcadeError("This round is already complete.")
        self.attempts += 1
        result = evaluate_answer(self.puzzle, answer)
        self.won = bool(result["correct"])
        self.completed = self.won or self.attempts >= self.max_attempts
        result.update({
            "attempts": self.attempts,
            "attempts_remaining": max(0, self.max_attempts - self.attempts),
            "completed": self.completed,
            "score": score_round(self.won, elapsed_seconds, self.difficulty, self.hints_used),
        })
        if self.completed and self.won and self.puzzle.get("explanation"):
            result["explanation"] = self.puzzle["explanation"]
        if self.completed and not self.won:
            result["solution"] = self.puzzle.get("answer")
        return result

    def hint(self) -> str:
        if self.completed:
            raise ArcadeError("Hints are unavailable after a round is complete.")
        if self.hints_used >= 3:
            raise ArcadeError("You have used all available hints.")
        self.hints_used += 1
        return make_hint(self.puzzle, self.hints_used)
