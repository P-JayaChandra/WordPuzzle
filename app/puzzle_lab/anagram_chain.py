"""Anagram-chain puzzle: connect words through shared letter signatures."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import random
from typing import Iterable

from .common import PuzzleResult, letter_signature, normalize_word, unique_words


@dataclass(frozen=True)
class AnagramGroup:
    signature: tuple[int, ...]
    words: tuple[str, ...]


class AnagramIndex:
    """Index a local vocabulary for fast anagram lookup and grouped puzzles."""
    def __init__(self, words: Iterable[str]):
        groups: dict[tuple[int, ...], set[str]] = defaultdict(set)
        for word in unique_words(words, min_length=2):
            groups[letter_signature(word)].add(word)
        self._groups = {key: tuple(sorted(value)) for key, value in groups.items()}

    def find(self, word: str) -> tuple[str, ...]:
        return self._groups.get(letter_signature(word), ())

    def groups(self, *, minimum_size: int = 2, word_length: int | None = None) -> list[AnagramGroup]:
        result = [AnagramGroup(sig, words) for sig, words in self._groups.items()
                  if len(words) >= minimum_size and (word_length is None or len(words[0]) == word_length)]
        return sorted(result, key=lambda group: (-len(group.words), group.words))

    def make_chain(self, *, rounds: int = 5, rng: random.Random | None = None) -> list[str]:
        chooser = rng or random.Random()
        groups = [group for group in self.groups(minimum_size=rounds)]
        if not groups:
            raise ValueError("No anagram group is large enough for this chain.")
        group = chooser.choice(groups)
        return chooser.sample(list(group.words), rounds)


class AnagramChainGame:
    """Find every anagram belonging to the hidden signature group."""
    def __init__(self, answers: Iterable[str]):
        words = unique_words(answers)
        if len(words) < 2 or len({letter_signature(w) for w in words}) != 1:
            raise ValueError("Answers must contain at least two anagrams.")
        self.answers = frozenset(words)
        self.signature = letter_signature(words[0])
        self.found: set[str] = set()
        self.finished = False
        self.score = 0

    def submit(self, value: str) -> PuzzleResult:
        if self.finished:
            return PuzzleResult(False, True, True, self.score, "Chain is complete.", {})
        try:
            word = normalize_word(value)
        except ValueError as exc:
            return PuzzleResult(False, False, False, self.score, str(exc), {})
        if word in self.found:
            return PuzzleResult(False, False, False, self.score, "Already discovered.", {})
        if letter_signature(word) != self.signature:
            return PuzzleResult(False, False, False, self.score, "Those letters do not match the chain.", {})
        if word not in self.answers:
            return PuzzleResult(False, False, False, self.score, "That anagram is not in this puzzle.", {})
        self.found.add(word)
        self.score += 100 + len(word) * 5
        self.finished = self.found == self.answers
        return PuzzleResult(True, self.finished, self.finished, self.score,
                            "All anagrams found!" if self.finished else "Anagram discovered.",
                            {"found": sorted(self.found), "remaining": len(self.answers - self.found)})

    def public_state(self, *, reveal: bool = False) -> dict[str, object]:
        state: dict[str, object] = {"letters": "".join(sorted(min(self.answers))),
                                   "found": sorted(self.found), "score": self.score,
                                   "total": len(self.answers), "finished": self.finished}
        if reveal or self.finished:
            state["answers"] = sorted(self.answers)
        return state
