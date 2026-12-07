"""Offline word selection, clue generation, and puzzle seed generator."""

from __future__ import annotations

import random
from typing import Sequence

from app.models import Word
from app.word_engine.lexicon import OfflineLexicon
from app.word_engine.validator import WordValidator


DIFFICULTY_ORDER: dict[str, tuple[str, ...]] = {
    "beginner": ("beginner", "intermediate"),
    "intermediate": ("intermediate", "beginner", "advanced"),
    "advanced": ("advanced", "intermediate", "expert"),
    "expert": ("expert", "advanced"),
}


class WordGenerator:
    """Selects non-repeating words and builds clues/distractors from local SQLite data."""

    @staticmethod
    def pick_words(
        count: int = 1,
        difficulty: str | None = None,
        min_length: int = 3,
        max_length: int = 12,
        exclude_words: set[str] | None = None,
        wordle_only: bool = False,
        require_synonyms: bool = False,
        require_antonyms: bool = False,
        rng: random.Random | None = None,
    ) -> list[Word]:
        """Select up to `count` distinct active words matching constraints."""
        chooser = rng or random.Random()
        excluded = {w.upper() for w in (exclude_words or set())}

        def _query_for_tiers(tiers: Sequence[str] | None) -> list[Word]:
            q = Word.query.filter(
                Word.is_active.is_(True),
                Word.length >= min_length,
                Word.length <= max_length,
            )
            if tiers:
                q = q.filter(Word.difficulty.in_(list(tiers)))
            if wordle_only:
                q = q.filter(Word.is_wordle_target.is_(True))
            if require_synonyms:
                q = q.filter(Word.synonyms_json != "[]")
            if require_antonyms:
                q = q.filter(Word.antonyms_json != "[]")
            return q.all()

        tiers = DIFFICULTY_ORDER.get((difficulty or "").lower())
        pool = _query_for_tiers(tiers)
        filtered = [w for w in pool if w.text not in excluded]

        if len(filtered) < count:
            broad_pool = _query_for_tiers(None)
            broad_filtered = [w for w in broad_pool if w.text not in excluded]
            if len(broad_filtered) >= count:
                filtered = broad_filtered
            else:
                # Last resort: allow previously played words rather than failing
                filtered = broad_pool if broad_pool else pool

        if not filtered:
            return []

        if len(filtered) <= count:
            result = list(filtered)
            chooser.shuffle(result)
            return result
        return chooser.sample(filtered, count)

    @staticmethod
    def pick_single_word(**kwargs) -> Word | None:
        """Pick one Word matching the criteria."""
        items = WordGenerator.pick_words(count=1, **kwargs)
        return items[0] if items else None

    @staticmethod
    def scramble_word(word: str, rng: random.Random | None = None) -> str:
        """Return a scrambled permutation guaranteed not to equal the original word (when possible)."""
        chooser = rng or random.Random()
        letters = list(word.upper())
        if len(set(letters)) <= 1:
            return word.upper()
        for _ in range(20):
            chooser.shuffle(letters)
            candidate = "".join(letters)
            if candidate != word.upper():
                return candidate
        return word.upper()[1:] + word.upper()[0]

    @staticmethod
    def find_subwords(
        base_letters: str,
        min_length: int = 3,
        max_words: int = 12,
    ) -> list[Word]:
        """Find active dictionary words constructible from `base_letters`."""
        upper = base_letters.upper()
        candidates = (
            Word.query.filter(
                Word.is_active.is_(True),
                Word.length >= min_length,
                Word.length <= len(upper),
            )
            .order_by(Word.length.asc(), Word.frequency_score.desc())
            .all()
        )
        matched = [
            w for w in candidates if WordValidator.can_form_from_letters(w.text, upper)
        ]
        # Prefer diverse lengths and higher frequency
        matched.sort(key=lambda w: (w.length, -w.frequency_score, w.text))
        return matched[:max_words]

    @staticmethod
    def build_vocab_distractors(
        target_word: Word,
        field: str = "meaning",
        count: int = 3,
        rng: random.Random | None = None,
    ) -> list[str]:
        """Build plausible offline multiple-choice distractors from other words."""
        chooser = rng or random.Random()
        others = (
            Word.query.filter(Word.is_active.is_(True), Word.id != target_word.id)
            .all()
        )
        chooser.shuffle(others)
        distractors: list[str] = []

        if field == "meaning":
            for item in others:
                if item.meaning and item.meaning != target_word.meaning and item.meaning not in distractors:
                    distractors.append(item.meaning)
                if len(distractors) >= count:
                    break
        elif field == "synonym":
            target_syns = {s.upper() for s in OfflineLexicon.parse_list(target_word.synonyms_json)}
            for item in others:
                cand = item.text.title()
                if item.text not in target_syns and cand not in distractors:
                    distractors.append(cand)
                if len(distractors) >= count:
                    break
        elif field == "antonym":
            target_ants = {a.upper() for a in OfflineLexicon.parse_list(target_word.antonyms_json)}
            for item in others:
                cand = item.text.title()
                if item.text not in target_ants and cand not in distractors:
                    distractors.append(cand)
                if len(distractors) >= count:
                    break

        return distractors[:count]
