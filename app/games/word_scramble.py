"""Word Scramble engine: rapid unscrambling with streak tracking and hint support."""

from __future__ import annotations

import random
from typing import Any

from app.games.base import BaseGameEngine, DIFFICULTY_SCORE_MULT, GameMetadata
from app.utils.validators import sanitize_word
from app.word_engine import WordGenerator

SCRAMBLE_CONFIG: dict[str, tuple[int, int, int]] = {
    # difficulty -> (min_len, max_len, round_size)
    "beginner": (4, 6, 5),
    "intermediate": (5, 7, 6),
    "advanced": (6, 9, 7),
    "expert": (7, 11, 8),
}


class WordScrambleEngine(BaseGameEngine):
    """Unscramble randomized words in sequence while building a hot streak multiplier."""

    metadata = GameMetadata(
        slug="word_scramble",
        name="Word Scramble",
        tagline="Untangle jumbled words in succession and build an unbroken streak.",
        description="Identify the original word from scrambled letters across consecutive rounds, tracking streaks and leveraging letter hints.",
        instructions=(
            "Type or click tiles to reconstruct the original word from the scramble. "
            "Consecutive correct answers build your streak multiplier!"
        ),
        icon="bi-lightning-fill",
        accent_color="#f59e0b",
        base_xp=55,
        sort_order=7,
    )

    def create_initial_state(
        self,
        difficulty: str,
        mode: str,
        exclude_words: set[str],
        seed_words: list[str] | None = None,
        rng: random.Random | None = None,
    ) -> tuple[dict[str, Any], list[str], int]:
        chooser = rng or self.build_rng(mode, self.metadata.slug)
        min_l, max_l, count = SCRAMBLE_CONFIG.get(difficulty, (5, 7, 6))

        picked = WordGenerator.pick_words(
            count=count,
            difficulty=difficulty,
            min_length=min_l,
            max_length=max_l,
            exclude_words=exclude_words,
            rng=chooser,
        )
        puzzles = []
        used = []
        for w in picked:
            puzzles.append(
                {
                    "word": w.text,
                    "scrambled": WordGenerator.scramble_word(w.text, rng=chooser),
                    "meaning": w.meaning,
                    "category": w.category.name if w.category else "General",
                    "revealed_letters": 0,
                    "solved": None,
                }
            )
            used.append(w.text)

        state: dict[str, Any] = {
            "puzzles": puzzles,
            "current_index": 0,
            "total_puzzles": len(puzzles),
            "current_streak": 0,
            "best_streak": 0,
            "solved_count": 0,
            "attempts": 0,
            "hints_used": 0,
            "finished": False,
            "won": False,
            "score": 0,
            "accuracy": 0.0,
        }
        return state, used, self.time_limit_for(difficulty, 0.9)

    def public_state(self, state: dict[str, Any], reveal_solution: bool = False) -> dict[str, Any]:
        idx = min(state["current_index"], max(0, len(state["puzzles"]) - 1))
        cur = state["puzzles"][idx] if state["puzzles"] else {}
        rev = int(cur.get("revealed_letters", 0))
        target = cur.get("word", "")
        masked_hint = (target[:rev] + ("_" * max(0, len(target) - rev))) if rev > 0 else ""

        return {
            "current_index": idx + 1,
            "total_puzzles": state["total_puzzles"],
            "scrambled": cur.get("scrambled", ""),
            "word_length": len(target),
            "category": cur.get("category", "General"),
            "masked_hint": masked_hint,
            "current_streak": state["current_streak"],
            "best_streak": state["best_streak"],
            "solved_count": state["solved_count"],
            "hints_used": state["hints_used"],
            "finished": state["finished"],
            "won": state["won"],
            "score": state["score"],
            "accuracy": state["accuracy"],
            "solutions": [
                {"word": p["word"], "solved": p["solved"], "meaning": p["meaning"]}
                for p in state["puzzles"]
            ]
            if (state["finished"] or reveal_solution)
            else None,
        }

    def process_action(
        self,
        state: dict[str, Any],
        action: str,
        payload: dict[str, Any],
        difficulty: str,
        elapsed_seconds: int = 0,
    ) -> dict[str, Any]:
        if state.get("finished"):
            return {"ok": False, "error": "Word Scramble session is already finished."}

        idx = state["current_index"]
        cur = state["puzzles"][idx]

        if action == "hint":
            if cur["revealed_letters"] >= len(cur["word"]) - 1:
                return {"ok": False, "error": "Most of the word is already revealed."}
            cur["revealed_letters"] += 1
            state["hints_used"] += 1
            return {
                "ok": True,
                "message": f"Hint: Starts with '{cur['word'][:cur['revealed_letters']]}'.",
                "finished": False,
                "won": False,
            }

        if action == "skip":
            cur["solved"] = False
            state["current_streak"] = 0
            return self._advance(state, difficulty, elapsed_seconds, f"Skipped! The word was {cur['word']}.")

        if action != "guess":
            return {"ok": False, "error": "Unsupported action."}

        guess = sanitize_word(str(payload.get("word", "")))
        if not guess:
            return {"ok": False, "error": "Type your unscrambled guess first."}

        state["attempts"] += 1
        if guess != cur["word"]:
            state["current_streak"] = 0
            return {"ok": False, "error": f"'{guess}' is not the original word. Streak reset!"}

        cur["solved"] = True
        state["solved_count"] += 1
        state["current_streak"] += 1
        state["best_streak"] = max(state["best_streak"], state["current_streak"])
        mult = DIFFICULTY_SCORE_MULT.get(difficulty, 1.0)
        streak_bonus = min(80, (state["current_streak"] - 1) * 20)
        state["score"] += int(round((70 + len(guess) * 8 + streak_bonus) * mult))
        return self._advance(state, difficulty, elapsed_seconds, f"Spot on! {guess} (+streak {state['current_streak']}).")

    @staticmethod
    def _advance(
        state: dict[str, Any],
        difficulty: str,
        elapsed_seconds: int,
        msg: str,
    ) -> dict[str, Any]:
        if state["current_index"] + 1 < state["total_puzzles"]:
            state["current_index"] += 1
            return {
                "ok": True,
                "message": msg,
                "finished": False,
                "won": False,
                "score": state["score"],
                "current_streak": state["current_streak"],
            }

        state["finished"] = True
        total = max(1, state["total_puzzles"])
        won = state["solved_count"] >= max(1, (total + 1) // 2)
        state["won"] = won
        state["accuracy"] = round(
            min(100.0, (state["solved_count"] / max(1, state["attempts"])) * 100.0), 1
        )
        if won:
            time_bonus = max(0, 100 - elapsed_seconds // 3)
            hint_penalty = state["hints_used"] * 20
            state["score"] = max(60, state["score"] + time_bonus - hint_penalty)
        return {
            "ok": True,
            "finished": True,
            "won": won,
            "score": state["score"],
            "accuracy": state["accuracy"],
            "message": f"{msg} Final: {state['solved_count']}/{total} solved!",
        }
