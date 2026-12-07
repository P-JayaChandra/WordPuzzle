"""Offline morphological analysis, Scrabble tile scoring, and rhyme/suffix utilities."""

from __future__ import annotations

from collections import Counter
from typing import Iterable

from app.utils.validators import sanitize_word

TILE_VALUES: dict[str, int] = {
    **dict.fromkeys("AEILNORSTU", 1),
    **dict.fromkeys("DG", 2),
    **dict.fromkeys("BCMP", 3),
    **dict.fromkeys("FHVWY", 4),
    "K": 5,
    **dict.fromkeys("JX", 8),
    **dict.fromkeys("QZ", 10),
}

COMMON_PREFIXES: tuple[str, ...] = (
    "UN", "RE", "IN", "IM", "DIS", "MIS", "PRE", "PRO", "SUB", "INTER", "TRANS", "OVER", "UNDER"
)

COMMON_SUFFIXES: tuple[str, ...] = (
    "TION", "SION", "MENT", "NESS", "ABLE", "IBLE", "LESS", "FULL", "FUL", "ING", "ED", "LY", "ER", "EST", "ITY", "OUS"
)


class MorphologyAnalyzer:
    """Pure-Python lexical properties, scoring, and suffix/rhyme explorer."""

    @staticmethod
    def scrabble_score(word: str) -> int:
        token = sanitize_word(word)
        return sum(TILE_VALUES.get(ch, 0) for ch in token)

    @staticmethod
    def is_palindrome(word: str) -> bool:
        token = sanitize_word(word)
        return len(token) >= 2 and token == token[::-1]

    @staticmethod
    def is_isogram(word: str) -> bool:
        token = sanitize_word(word)
        return bool(token) and len(token) == len(set(token))

    @staticmethod
    def analyze_word(word: str) -> dict[str, object]:
        token = sanitize_word(word)
        vowels = sum(1 for ch in token if ch in "AEIOU")
        consonants = len(token) - vowels
        prefixes = [p for p in COMMON_PREFIXES if token.startswith(p) and len(token) > len(p) + 1]
        suffixes = [s for s in COMMON_SUFFIXES if token.endswith(s) and len(token) > len(s) + 1]
        return {
            "word": token,
            "length": len(token),
            "vowels": vowels,
            "consonants": consonants,
            "tile_score": MorphologyAnalyzer.scrabble_score(token),
            "is_palindrome": MorphologyAnalyzer.is_palindrome(token),
            "is_isogram": MorphologyAnalyzer.is_isogram(token),
            "prefixes": prefixes,
            "suffixes": suffixes,
            "reversed": token[::-1],
        }

    @staticmethod
    def find_suffix_rhymes(word: str, lexicon: Iterable[str], limit: int = 16) -> list[str]:
        token = sanitize_word(word)
        if len(token) < 3:
            return []
        tail = token[-3:] if len(token) >= 4 else token[-2:]
        matches = [
            w for w in lexicon
            if w != token and len(w) >= len(tail) and w.endswith(tail)
        ]
        matches.sort(key=lambda w: (len(w), w))
        return matches[:limit]

    @staticmethod
    def letter_frequency(words: Iterable[str]) -> list[tuple[str, int]]:
        counts: Counter[str] = Counter()
        for w in words:
            for ch in sanitize_word(w):
                counts[ch] += 1
        return sorted(counts.items(), key=lambda item: item[0])
