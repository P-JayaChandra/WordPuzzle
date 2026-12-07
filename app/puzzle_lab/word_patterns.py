"""Word pattern and lexical analysis tools used by puzzle creators."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import re
from typing import Iterable

from .common import normalize_word, unique_words

VOWELS = frozenset("AEIOU")


@dataclass(frozen=True)
class WordProfile:
    word: str
    length: int
    unique_letters: int
    vowel_count: int
    consonant_count: int
    repeated_letters: tuple[tuple[str, int], ...]
    pattern: tuple[int, ...]
    palindrome: bool
    is_pangram: bool


def repetition_pattern(word: str) -> tuple[int, ...]:
    indexes: dict[str, int] = {}
    result = []
    for char in normalize_word(word):
        if char not in indexes:
            indexes[char] = len(indexes)
        result.append(indexes[char])
    return tuple(result)


def profile_word(value: str) -> WordProfile:
    word = normalize_word(value)
    counts = Counter(word)
    return WordProfile(word=word, length=len(word), unique_letters=len(counts),
                       vowel_count=sum(counts[v] for v in VOWELS),
                       consonant_count=sum(counts[c] for c in counts if c not in VOWELS),
                       repeated_letters=tuple(sorted((c, n) for c, n in counts.items() if n > 1)),
                       pattern=repetition_pattern(word), palindrome=word == word[::-1],
                       is_pangram=len(counts) == 26)


def words_with_pattern(words: Iterable[str], pattern: str) -> list[str]:
    target = repetition_pattern(pattern)
    return sorted({w for w in unique_words(words) if len(w) == len(target)
                   and repetition_pattern(w) == target})


def words_by_letter_count(words: Iterable[str], *, length: int,
                          unique_letters: int | None = None) -> list[str]:
    if length < 1:
        raise ValueError("Length must be positive.")
    return sorted({w for w in unique_words(words) if len(w) == length
                   and (unique_letters is None or len(set(w)) == unique_letters)})


def letter_frequency(words: Iterable[str]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for word in unique_words(words):
        counts.update(word)
    return dict(sorted(counts.items()))


def find_palindromes(words: Iterable[str], *, minimum_length: int = 3) -> list[str]:
    return sorted(w for w in unique_words(words, min_length=minimum_length) if w == w[::-1])


def find_pangrams(words: Iterable[str]) -> list[str]:
    return sorted(w for w in unique_words(words) if len(set(w)) == 26)


def rack_matches(words: Iterable[str], rack: str, *, require_all: bool = False) -> list[str]:
    """Find words constructible from a rack, respecting repeated tile counts."""
    rack_word = normalize_word(rack)
    available = Counter(rack_word)
    matches = []
    for word in unique_words(words):
        needed = Counter(word)
        if all(needed[ch] <= available[ch] for ch in needed):
            if not require_all or needed == available:
                matches.append(word)
    return sorted(matches)


def clue_candidates(words: Iterable[str], *, length: int,
                    starts_with: str | None = None, ends_with: str | None = None,
                    contains: str | None = None) -> list[str]:
    """Return deterministic candidate words for crossword clue authoring."""
    if length < 1:
        raise ValueError("Length must be positive.")
    start = (starts_with or "").upper()
    end = (ends_with or "").upper()
    middle = (contains or "").upper()
    return sorted(w for w in unique_words(words) if len(w) == length
                  and w.startswith(start) and w.endswith(end) and middle in w)
