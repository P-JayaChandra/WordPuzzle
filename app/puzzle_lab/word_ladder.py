"""Word-ladder puzzle generation and shortest-path solving."""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
import random
from typing import Iterable

from .common import PuzzleResult, normalize_word, unique_words


@dataclass(frozen=True)
class Ladder:
    start: str
    goal: str
    solution: tuple[str, ...]

    @property
    def moves(self) -> int:
        return max(0, len(self.solution) - 1)


class WordLadderSolver:
    """Find shortest transformations where each move changes one letter."""
    def __init__(self, words: Iterable[str]):
        self.words = frozenset(unique_words(words))
        self._buckets: dict[tuple[int, str], list[str]] = defaultdict(list)
        for word in self.words:
            for index in range(len(word)):
                self._buckets[(len(word), word[:index] + "_" + word[index + 1:])].append(word)

    def neighbors(self, word: str) -> tuple[str, ...]:
        candidate = normalize_word(word)
        found: set[str] = set()
        for index in range(len(candidate)):
            pattern = candidate[:index] + "_" + candidate[index + 1:]
            found.update(self._buckets.get((len(candidate), pattern), ()))
        found.discard(candidate)
        return tuple(sorted(found))

    def shortest_path(self, start: str, goal: str) -> list[str] | None:
        start_word = normalize_word(start)
        goal_word = normalize_word(goal)
        if len(start_word) != len(goal_word):
            return None
        if start_word == goal_word:
            return [start_word]
        if start_word not in self.words or goal_word not in self.words:
            return None
        queue = deque([start_word])
        previous: dict[str, str | None] = {start_word: None}
        while queue:
            current = queue.popleft()
            for neighbor in self.neighbors(current):
                if neighbor in previous:
                    continue
                previous[neighbor] = current
                if neighbor == goal_word:
                    path = [goal_word]
                    while previous[path[-1]] is not None:
                        path.append(previous[path[-1]])  # type: ignore[arg-type]
                    return list(reversed(path))
                queue.append(neighbor)
        return None

    def make_ladder(self, *, min_moves: int = 2, max_moves: int = 5,
                    rng: random.Random | None = None) -> Ladder | None:
        chooser = rng or random.Random()
        by_length: dict[int, list[str]] = defaultdict(list)
        for word in self.words:
            by_length[len(word)].append(word)
        candidates = [w for group in by_length.values() if len(group) > 1 for w in group]
        chooser.shuffle(candidates)
        for start in candidates:
            goals = list(by_length[len(start)])
            chooser.shuffle(goals)
            for goal in goals:
                if goal == start:
                    continue
                path = self.shortest_path(start, goal)
                if path and min_moves <= len(path) - 1 <= max_moves:
                    return Ladder(start, goal, tuple(path))
        return None


class WordLadderGame:
    """Stateful move validator with hidden shortest solution until completion."""
    def __init__(self, ladder: Ladder):
        self.ladder = ladder
        self.path = [ladder.start]
        self.finished = False
        self.won = False
        self.score = 0

    def submit(self, word: str) -> PuzzleResult:
        if self.finished:
            return PuzzleResult(False, True, self.won, self.score, "Round is finished.", {})
        try:
            candidate = normalize_word(word)
        except ValueError as exc:
            return PuzzleResult(False, False, False, self.score, str(exc), {})
        current = self.path[-1]
        if len(candidate) != len(current):
            return PuzzleResult(False, False, False, self.score, "Keep the same word length.", {})
        if sum(a != b for a, b in zip(current, candidate)) != 1:
            return PuzzleResult(False, False, False, self.score, "Change exactly one letter.", {})
        if candidate in self.path:
            return PuzzleResult(False, False, False, self.score, "That word is already in your ladder.", {})
        # Membership is checked against the ladder's valid solution vocabulary.
        if candidate not in self._vocabulary:
            return PuzzleResult(False, False, False, self.score, "That word is not in the puzzle dictionary.", {})
        self.path.append(candidate)
        if candidate == self.ladder.goal:
            self.finished = self.won = True
            optimal = self.ladder.moves
            used = len(self.path) - 1
            self.score = max(100, 500 - max(0, used - optimal) * 65)
            return PuzzleResult(True, True, True, self.score, "Ladder completed!", {"path": list(self.path)})
        return PuzzleResult(True, False, False, 0, "Good move. Keep going!", {"path": list(self.path)})

    @property
    def _vocabulary(self) -> frozenset[str]:
        # The exact solution words are always valid; callers may attach a wider
        # vocabulary to support alternative valid ladders without exposing it.
        return getattr(self, "vocabulary", frozenset(self.ladder.solution))

    def attach_vocabulary(self, words: Iterable[str]) -> None:
        self.vocabulary = frozenset(unique_words(words))

    def public_state(self, *, reveal: bool = False) -> dict[str, object]:
        state: dict[str, object] = {
            "start": self.ladder.start,
            "goal": self.ladder.goal,
            "path": list(self.path),
            "moves": len(self.path) - 1,
            "finished": self.finished,
            "won": self.won,
            "score": self.score,
        }
        if reveal or self.finished:
            state["optimal_path"] = list(self.ladder.solution)
        return state
