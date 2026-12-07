"""Anagram Master engine: rearrange scrambled letters into valid English words across rounds."""

from __future__ import annotations

import random
from typing import Any

from app.games.base import BaseGameEngine, DIFFICULTY_SCORE_MULT, GameMetadata
from app.utils.validators import sanitize_word
from app.word_engine import WordGenerator, WordValidator

ANAGRAM_CONFIG: dict[str, tuple[int, int, int]] = {
    # difficulty -> (min_len, max_len, stages)
    "beginner": (4, 5, 4),
    "intermediate": (5, 7, 5),
    "advanced": (6, 8, 5),
    "expert": (7, 10, 6),
}


class AnagramMasterEngine(BaseGameEngine):
    """Multi-stage Anagram rearrangement puzzle tracking attempts and hints."""

    metadata = GameMetadata(
        slug="anagram",
        name="Anagram Master",
        tagline="Rearrange every scrambled tile into an exact valid word.",
        description="Unscramble challenging letter sets across multiple stages. Rearrange tiles interactively, track attempts, and request letter or meaning hints.",
        instructions=(
            "Rearrange all available letters to form a valid dictionary word matching the scramble. "
            "Any valid English anagram of the displayed letters is accepted!"
        ),
        icon="bi-shuffle",
        accent_color="#ec4899",
        base_xp=60,
        sort_order=4,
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
        min_l, max_l, stages_count = ANAGRAM_CONFIG.get(difficulty, (5, 7, 5))

        picked = WordGenerator.pick_words(
            count=stages_count,
            difficulty=difficulty,
            min_length=min_l,
            max_length=max_l,
            exclude_words=exclude_words,
            rng=chooser,
        )
        stages = []
        used = []
        for w in picked:
            scrambled = WordGenerator.scramble_word(w.text, rng=chooser)
            stages.append(
                {
                    "target": w.text,
                    "scrambled": scrambled,
                    "meaning": w.meaning,
                    "pos": w.part_of_speech,
                    "revealed_count": 0,
                    "meaning_revealed": False,
                    "solved": False,
                    "solved_word": None,
                    "stage_attempts": 0,
                }
            )
            used.append(w.text)

        state: dict[str, Any] = {
            "stages": stages,
            "current_stage": 0,
            "total_stages": len(stages),
            "total_attempts": 0,
            "hints_used": 0,
            "finished": False,
            "won": False,
            "score": 0,
            "accuracy": 0.0,
        }
        return state, used, self.time_limit_for(difficulty, 1.0)

    def public_state(self, state: dict[str, Any], reveal_solution: bool = False) -> dict[str, Any]:
        idx = min(state["current_stage"], max(0, len(state["stages"]) - 1))
        cur = state["stages"][idx] if state["stages"] else {}
        solved_count = sum(1 for st in state["stages"] if st["solved"])
        return {
            "current_stage": idx + 1,
            "total_stages": state["total_stages"],
            "solved_count": solved_count,
            "scrambled": cur.get("scrambled", ""),
            "word_length": len(cur.get("target", "")),
            "pos": cur.get("pos", ""),
            "prefix_hint": cur.get("target", "")[: cur.get("revealed_count", 0)],
            "meaning_hint": cur.get("meaning") if cur.get("meaning_revealed") else None,
            "stage_attempts": cur.get("stage_attempts", 0),
            "total_attempts": state["total_attempts"],
            "hints_used": state["hints_used"],
            "finished": state["finished"],
            "won": state["won"],
            "score": state["score"],
            "accuracy": state["accuracy"],
            "solutions": [
                {"target": st["target"], "solved_word": st["solved_word"], "meaning": st["meaning"]}
                for st in state["stages"]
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
            return {"ok": False, "error": "Anagram Master round already ended."}

        idx = state["current_stage"]
        cur = state["stages"][idx]

        if action == "hint":
            state["hints_used"] += 1
            if not cur["meaning_revealed"]:
                cur["meaning_revealed"] = True
                return {
                    "ok": True,
                    "message": f"Definition hint ({cur['pos']}): {cur['meaning']}",
                    "finished": False,
                    "won": False,
                }
            if cur["revealed_count"] < len(cur["target"]) - 1:
                cur["revealed_count"] += 1
                prefix = cur["target"][: cur["revealed_count"]]
                return {
                    "ok": True,
                    "message": f"Starts with: {prefix}",
                    "finished": False,
                    "won": False,
                }
            return {"ok": False, "error": "Maximum hints already revealed for this word."}

        if action == "skip":
            cur["solved"] = False
            cur["solved_word"] = None
            return self._advance_or_finish(state, difficulty, elapsed_seconds, skipped=True)

        if action != "guess":
            return {"ok": False, "error": "Unsupported action."}

        guess = sanitize_word(str(payload.get("word", "")))
        if not guess:
            return {"ok": False, "error": "Enter a word before submitting."}

        cur["stage_attempts"] += 1
        state["total_attempts"] += 1

        if not WordValidator.is_anagram(guess, cur["target"]):
            return {"ok": False, "error": f"'{guess}' does not use the exact scrambled letters."}

        if guess != cur["target"] and not WordValidator.is_known_word(guess, min_length=len(cur["target"])):
            return {"ok": False, "error": f"'{guess}' is not in the WordVerse dictionary."}

        cur["solved"] = True
        cur["solved_word"] = guess
        mult = DIFFICULTY_SCORE_MULT.get(difficulty, 1.0)
        attempt_penalty = min(40, (cur["stage_attempts"] - 1) * 15)
        state["score"] += max(35, int(round((80 + len(guess) * 10 - attempt_penalty) * mult)))
        return self._advance_or_finish(state, difficulty, elapsed_seconds, skipped=False, solved_word=guess)

    @staticmethod
    def _advance_or_finish(
        state: dict[str, Any],
        difficulty: str,
        elapsed_seconds: int,
        skipped: bool,
        solved_word: str = "",
    ) -> dict[str, Any]:
        if state["current_stage"] + 1 < state["total_stages"]:
            state["current_stage"] += 1
            msg = "Skipped to next word." if skipped else f"Correct: {solved_word}! Next anagram ready."
            return {"ok": True, "message": msg, "finished": False, "won": False, "score": state["score"]}

        state["finished"] = True
        solved_count = sum(1 for st in state["stages"] if st["solved"])
        won = solved_count >= max(1, (state["total_stages"] + 1) // 2)
        state["won"] = won
        if won:
            time_bonus = max(0, 120 - elapsed_seconds // 3)
            hint_penalty = state["hints_used"] * 25
            state["score"] = max(60, state["score"] + time_bonus - hint_penalty)
        state["accuracy"] = round(
            min(100.0, (solved_count / max(1, state["total_attempts"])) * 100.0), 1
        )
        return {
            "ok": True,
            "finished": True,
            "won": won,
            "score": state["score"],
            "accuracy": state["accuracy"],
            "message": f"Completed {solved_count}/{state['total_stages']} anagrams!",
        }
