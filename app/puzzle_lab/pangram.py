"""Pangram hunt: discover words from a fixed letter rack and central letter."""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Iterable

from .common import PuzzleResult, normalize_word, unique_words


@dataclass(frozen=True)
class PangramPuzzle:
    letters: tuple[str, ...]
    center: str
    answers: frozenset[str]

    @property
    def pangrams(self) -> frozenset[str]:
        return frozenset(word for word in self.answers if set(word) == set(self.letters))


class PangramFactory:
    """Select a seven-letter rack with a useful local answer set."""
    @staticmethod
    def create(words: Iterable[str], *, rng: random.Random | None = None,
               min_answers: int = 8) -> PangramPuzzle:
        chooser = rng or random.Random()
        vocabulary = unique_words(list(words), min_length=4)
        candidates = [w for w in vocabulary if len(set(w)) == 7]
        chooser.shuffle(candidates)
        for seed in candidates:
            letters = tuple(sorted(set(seed)))
            valid = frozenset(w for w in vocabulary
                              if len(w) >= 4 and set(w).issubset(letters))
            if len(valid) >= min_answers:
                center = chooser.choice(letters)
                return PangramPuzzle(letters, center, valid)
        raise ValueError("The offline vocabulary does not contain a rich seven-letter rack.")


class PangramGame:
    """Validates rack words and awards bonuses for full-letter pangrams."""
    def __init__(self, puzzle: PangramPuzzle):
        self.puzzle = puzzle
        self.found: set[str] = set()
        self.score = 0
        self.finished = False

    def submit(self, value: str) -> PuzzleResult:
        if self.finished:
            return PuzzleResult(False, True, True, self.score, "Puzzle is complete.", {})
        try:
            word = normalize_word(value, min_length=4)
        except ValueError as exc:
            return PuzzleResult(False, False, False, self.score, str(exc), {})
        if word in self.found:
            return PuzzleResult(False, False, False, self.score, "Word already found.", {})
        if self.puzzle.center not in word:
            return PuzzleResult(False, False, False, self.score, "Word must include the center letter.", {})
        if not set(word).issubset(self.puzzle.letters):
            return PuzzleResult(False, False, False, self.score, "Use only the available letters.", {})
        if word not in self.puzzle.answers:
            return PuzzleResult(False, False, False, self.score, "Word is not in the accepted word list.", {})
        self.found.add(word)
        points = len(word) + (7 if set(word) == set(self.puzzle.letters) else 0)
        self.score += points
        completed = self.found == self.puzzle.answers
        self.finished = completed
        return PuzzleResult(True, completed, completed, self.score,
                            "All words found!" if completed else f"+{points} points.",
                            {"word": word, "points": points, "found": len(self.found),
                             "total": len(self.puzzle.answers),
                             "pangram": set(word) == set(self.puzzle.letters)})

    def hint(self) -> dict[str, object] | None:
        remaining = sorted(self.puzzle.answers - self.found)
        if not remaining:
            return None
        word = remaining[0]
        return {"length": len(word), "first_letter": word[0],
                "pangram": set(word) == set(self.puzzle.letters)}

    def public_state(self) -> dict[str, object]:
        return {"letters": list(self.puzzle.letters), "center": self.puzzle.center,
                "found": sorted(self.found), "score": self.score,
                "total": len(self.puzzle.answers), "finished": self.finished,
                "pangrams_found": len(self.found & self.puzzle.pangrams)}
