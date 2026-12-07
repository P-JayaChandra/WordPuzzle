"""Offline monoalphabetic cryptogram creation and solving helpers."""
from __future__ import annotations

import random
import string
from dataclasses import dataclass
from typing import Mapping

from .common import PuzzleResult, normalize_word

ALPHABET = string.ascii_uppercase


def make_substitution(rng: random.Random | None = None) -> dict[str, str]:
    """Create a substitution alphabet with no fixed points where possible."""
    chooser = rng or random.Random()
    shuffled = list(ALPHABET)
    for _ in range(100):
        chooser.shuffle(shuffled)
        mapping = dict(zip(ALPHABET, shuffled))
        if all(mapping[ch] != ch for ch in ALPHABET):
            return mapping
    # A cyclic shift is a deterministic-safe fallback if a pathological RNG
    # repeatedly returns the identity permutation.
    return dict(zip(ALPHABET, ALPHABET[1:] + ALPHABET[:1]))


def encode(text: str, mapping: Mapping[str, str]) -> str:
    """Encode letters while preserving case, spaces, punctuation, and digits."""
    output: list[str] = []
    for char in text:
        upper = char.upper()
        if upper in mapping:
            encoded = mapping[upper]
            output.append(encoded if char.isupper() else encoded.lower())
        else:
            output.append(char)
    return "".join(output)


def decode(text: str, mapping: Mapping[str, str]) -> str:
    """Decode using a cipher-to-plain mapping (partial mappings are supported)."""
    return encode(text, mapping)


def pattern_signature(word: str) -> tuple[int, ...]:
    """Represent repeated-letter positions (e.g. LEVEL -> 0,1,2,1,3)."""
    indexes: dict[str, int] = {}
    result = []
    for char in normalize_word(word):
        if char not in indexes:
            indexes[char] = len(indexes)
        result.append(indexes[char])
    return tuple(result)


def matching_pattern_words(pattern: str, vocabulary: list[str]) -> list[str]:
    """Find vocabulary words with the same repeated-letter structure."""
    signature = pattern_signature(pattern)
    return sorted({w.upper() for w in vocabulary if w.isalpha() and len(w) == len(pattern)
                   and pattern_signature(w) == signature})


@dataclass(frozen=True)
class Cryptogram:
    plaintext: str
    ciphertext: str
    mapping: dict[str, str]


class CryptogramFactory:
    """Create repeatable quote-like cryptograms from a local phrase collection."""
    @staticmethod
    def create(phrase: str, rng: random.Random | None = None) -> Cryptogram:
        if not phrase or not any(ch.isalpha() for ch in phrase):
            raise ValueError("A cryptogram phrase must contain letters.")
        mapping = make_substitution(rng)
        return Cryptogram(phrase, encode(phrase, mapping), mapping)


class CryptogramGame:
    """Tracks player substitutions and validates a complete plaintext guess."""
    def __init__(self, puzzle: Cryptogram):
        self.puzzle = puzzle
        self.guesses: dict[str, str] = {}
        self.finished = False
        self.won = False
        self.score = 0

    def assign(self, cipher_letter: str, plain_letter: str) -> PuzzleResult:
        if self.finished:
            return PuzzleResult(False, True, self.won, self.score, "Round is finished.", {})
        cipher = normalize_word(cipher_letter, min_length=1, max_length=1)
        plain = normalize_word(plain_letter, min_length=1, max_length=1)
        if plain in self.guesses.values() and self.guesses.get(cipher) != plain:
            return PuzzleResult(False, False, False, 0, "Each plaintext letter can be used only once.", {})
        self.guesses[cipher] = plain
        decoded = decode(self.puzzle.ciphertext, self.guesses)
        solved = decoded.upper() == self.puzzle.plaintext.upper()
        if solved:
            self.finished = self.won = True
            self.score = max(100, 1000 - len(self.guesses) * 8)
        return PuzzleResult(True, self.finished, self.won, self.score,
                            "Cryptogram solved!" if solved else "Substitution saved.",
                            {"decoded": decoded, "filled_letters": len(self.guesses)})

    def reveal_hint(self) -> PuzzleResult:
        if self.finished:
            return PuzzleResult(False, True, self.won, self.score, "Round is finished.", {})
        missing = [(cipher, plain) for plain, cipher in self.puzzle.mapping.items()
                   if cipher not in self.guesses]
        if not missing:
            return PuzzleResult(False, False, False, 0, "No hint is available.", {})
        cipher, plain = missing[0]
        self.guesses[cipher] = plain
        return PuzzleResult(True, False, False, 0, "One letter revealed.",
                            {"cipher": cipher, "plain": plain})

    def public_state(self, *, reveal: bool = False) -> dict[str, object]:
        decoded = decode(self.puzzle.ciphertext, self.guesses)
        state: dict[str, object] = {
            "ciphertext": self.puzzle.ciphertext,
            "decoded": decoded,
            "guesses": dict(self.guesses),
            "finished": self.finished,
            "won": self.won,
            "score": self.score,
        }
        if reveal or self.finished:
            state["solution"] = self.puzzle.plaintext
        return state
