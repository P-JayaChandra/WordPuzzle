"""Offline word validation, difficulty classification, and anti-repeat filters."""

from __future__ import annotations

import json
import re
from typing import Iterable

from app.extensions import db
from app.models import GameSession, Word
from app.utils.validators import is_valid_word_token, sanitize_word


class WordValidator:
    """Validates candidate words against the local SQLite dictionary and rule sets."""

    VOWELS = frozenset("AEIOU")
    RARE_LETTERS = frozenset("JQXZKV")

    @staticmethod
    def normalize(word: str) -> str:
        """Return uppercase alphabetic token."""
        return sanitize_word(word)

    @staticmethod
    def is_known_word(word: str, min_length: int = 2) -> bool:
        """Check whether an active word exists in the offline SQLite Word table."""
        token = sanitize_word(word)
        if not is_valid_word_token(token, min_len=min_length):
            return False
        return (
            db.session.query(Word.id)
            .filter(Word.text == token, Word.is_active.is_(True))
            .first()
            is not None
        )

    @staticmethod
    def get_word_record(word: str) -> Word | None:
        """Fetch active Word model by normalized spelling."""
        token = sanitize_word(word)
        if not token:
            return None
        return Word.query.filter(Word.text == token, Word.is_active.is_(True)).first()

    @classmethod
    def classify_difficulty(cls, word: str) -> str:
        """Heuristically classify difficulty from length and letter rarity."""
        token = sanitize_word(word)
        length = len(token)
        rare_count = sum(1 for ch in token if ch in cls.RARE_LETTERS)
        unique_ratio = len(set(token)) / max(1, length)
        score = length + (rare_count * 2) + (1 if unique_ratio > 0.85 else 0)
        if score <= 5:
            return "beginner"
        if score <= 8:
            return "intermediate"
        if score <= 11:
            return "advanced"
        return "expert"

    @staticmethod
    def recent_user_words(user_id: int, game_id: int | None = None, limit_sessions: int = 6) -> set[str]:
        """Return words used in the player's most recent rounds to avoid consecutive repeats."""
        query = GameSession.query.filter(GameSession.user_id == user_id)
        if game_id is not None:
            query = query.filter(GameSession.game_id == game_id)
        sessions = query.order_by(GameSession.started_at.desc()).limit(limit_sessions).all()
        used: set[str] = set()
        for sess in sessions:
            try:
                words = json.loads(sess.seed_words_json or "[]")
                for w in words:
                    used.add(sanitize_word(str(w)))
            except (json.JSONDecodeError, TypeError):
                continue
        return used

    @staticmethod
    def can_form_from_letters(candidate: str, pool: Iterable[str]) -> bool:
        """Verify candidate can be built using a multiset of available letters."""
        token = sanitize_word(candidate)
        if not token:
            return False
        counts: dict[str, int] = {}
        for ch in pool:
            up = sanitize_word(ch)
            for c in up:
                counts[c] = counts.get(c, 0) + 1
        for ch in token:
            if counts.get(ch, 0) <= 0:
                return False
            counts[ch] -= 1
        return True

    @staticmethod
    def is_anagram(word_a: str, word_b: str) -> bool:
        """Return True if word_a and word_b contain the exact same letter frequencies."""
        a = sanitize_word(word_a)
        b = sanitize_word(word_b)
        return bool(a) and sorted(a) == sorted(b)

    @staticmethod
    def common_spelling_variants(word: str) -> list[str]:
        """Generate plausible misspelled distractors locally for Spelling Challenge."""
        token = sanitize_word(word)
        if len(token) < 4:
            return []
        variants: list[str] = []
        swaps = [
            ("IE", "EI"),
            ("EI", "IE"),
            ("PH", "F"),
            ("CC", "C"),
            ("SS", "S"),
            ("LL", "L"),
            ("TT", "T"),
            ("EE", "EA"),
            ("EA", "EE"),
            ("AI", "AE"),
            ("OU", "OW"),
            ("TION", "SHUN"),
            ("ABLE", "IBLE"),
            ("IBLE", "ABLE"),
            ("ENCE", "ANCE"),
            ("ANCE", "ENCE"),
            ("C", "K"),
            ("K", "C"),
        ]
        for old, new in swaps:
            if old in token:
                candidate = token.replace(old, new, 1)
                if candidate != token and candidate not in variants:
                    variants.append(candidate)

        # Drop or double a middle consonant/vowel if still short of 3 distractors
        mid = len(token) // 2
        if len(variants) < 3:
            omitted = token[:mid] + token[mid + 1 :]
            if omitted != token and omitted not in variants:
                variants.append(omitted)
        if len(variants) < 3 and token[mid] not in "AEIOU":
            doubled = token[:mid] + token[mid] + token[mid:]
            if doubled != token and doubled not in variants:
                variants.append(doubled)
        if len(variants) < 3 and len(token) >= 4:
            transposed = token[: mid - 1] + token[mid] + token[mid - 1] + token[mid + 1 :]
            if transposed != token and transposed not in variants:
                variants.append(transposed)

        # Fallback vowel substitution
        vowel_swap = {"A": "E", "E": "I", "I": "E", "O": "U", "U": "O"}
        for idx, ch in enumerate(token):
            if len(variants) >= 3:
                break
            if ch in vowel_swap:
                cand = token[:idx] + vowel_swap[ch] + token[idx + 1 :]
                if cand != token and cand not in variants:
                    variants.append(cand)

        return variants[:3]
