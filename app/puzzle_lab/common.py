"""Shared primitives for WordVerse's offline puzzle laboratory.

This package intentionally uses only the Python standard library so its puzzle
algorithms remain usable without API keys, network access, or paid services.
"""
from __future__ import annotations

import hashlib
import random
import re
from dataclasses import dataclass
from datetime import date
from typing import Iterable, Sequence

_WORD_RE = re.compile(r"^[A-Z]+$")


def normalize_word(value: object, *, min_length: int = 2, max_length: int = 32) -> str:
    """Normalize a candidate and reject values that are not plain alphabetic words."""
    word = str(value or "").strip().upper()
    if not min_length <= len(word) <= max_length or not _WORD_RE.fullmatch(word):
        raise ValueError(f"Word must contain {min_length} to {max_length} letters.")
    return word


def stable_rng(namespace: str, seed: object) -> random.Random:
    """Return a deterministic RNG for repeatable daily and test puzzles."""
    digest = hashlib.sha256(f"{namespace}:{seed}".encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def daily_seed(namespace: str, day: date | None = None) -> random.Random:
    """Build a deterministic generator for a UTC-date puzzle."""
    return stable_rng(namespace, (day or date.today()).isoformat())


def unique_words(words: Iterable[str], *, min_length: int = 2) -> tuple[str, ...]:
    """Normalize, de-duplicate, and sort words without changing source data."""
    cleaned = {normalize_word(w, min_length=min_length) for w in words}
    return tuple(sorted(cleaned))


def hamming_distance(left: str, right: str) -> int:
    """Count differing positions for equal-length strings."""
    if len(left) != len(right):
        raise ValueError("Hamming distance requires equal-length words.")
    return sum(a != b for a, b in zip(left, right))


def letter_signature(word: str) -> tuple[int, ...]:
    """Return a stable 26-letter frequency signature."""
    counts = [0] * 26
    for char in normalize_word(word):
        counts[ord(char) - 65] += 1
    return tuple(counts)


def score_time_bonus(seconds: int, *, cap: int = 120, divisor: int = 5) -> int:
    """Convert elapsed time to a bounded bonus; invalid times score no bonus."""
    if seconds < 0 or divisor < 1:
        return 0
    return max(0, cap - seconds // divisor)


@dataclass(frozen=True)
class PuzzleResult:
    """Consistent result shape shared by puzzle-lab game services."""
    ok: bool
    finished: bool
    won: bool
    score: int
    message: str
    data: dict[str, object]


def validate_word_list(words: Sequence[str], *, min_length: int = 2) -> list[str]:
    """Return valid unique words, skipping malformed records from offline files."""
    accepted: set[str] = set()
    for item in words:
        try:
            accepted.add(normalize_word(item, min_length=min_length))
        except (TypeError, ValueError):
            continue
    return sorted(accepted)
