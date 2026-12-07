"""Spelling Challenge engine: incomplete words + multiple-choice spelling verification under timed rounds."""

from __future__ import annotations

import random
from typing import Any

from app.games.base import BaseGameEngine, DIFFICULTY_SCORE_MULT, GameMetadata
from app.utils.validators import sanitize_word
from app.word_engine import WordGenerator, WordValidator

SPELLING_CONFIG: dict[str, tuple[int, int, int, int]] = {
    # difficulty -> (min_len, max_len, questions, seconds)
    "beginner": (5, 7, 6, 180),
    "intermediate": (6, 9, 8, 160),
    "advanced": (7, 11, 10, 150),
    "expert": (7, 12, 12, 135),
}


class SpellingChallengeEngine(BaseGameEngine):
    """Timed multiple-choice spelling accuracy challenge with incomplete word prompts."""

    metadata = GameMetadata(
        slug="spelling",
        name="Spelling Challenge",
        tagline="Spot the exact spelling of incomplete words before time expires.",
        description="Examine incomplete words paired with definitions and pick the single accurate spelling from tricky lookalike options.",
        instructions=(
            "Read the masked word prompt and definition, then select the correctly spelled word. "
            "Maintain streaks for bonus points and use 50/50 hints if unsure."
        ),
        icon="bi-spellcheck",
        accent_color="#06b6d4",
        base_xp=55,
        sort_order=6,
    )

    @staticmethod
    def _mask_word(word: str, rng: random.Random) -> str:
        """Mask 30-45% of interior letters so the prompt shows an incomplete word."""
        chars = list(word)
        if len(chars) <= 4:
            chars[1] = "_"
            return " ".join(chars)
        hide_count = max(2, len(chars) // 3)
        indices = list(range(1, len(chars) - 1))
        rng.shuffle(indices)
        for idx in indices[:hide_count]:
            chars[idx] = "_"
        return " ".join(chars)

    def create_initial_state(
        self,
        difficulty: str,
        mode: str,
        exclude_words: set[str],
        seed_words: list[str] | None = None,
        rng: random.Random | None = None,
    ) -> tuple[dict[str, Any], list[str], int]:
        chooser = rng or self.build_rng(mode, self.metadata.slug)
        min_l, max_l, q_count, time_limit = SPELLING_CONFIG.get(difficulty, (6, 9, 8, 160))

        picked = WordGenerator.pick_words(
            count=q_count,
            difficulty=difficulty,
            min_length=min_l,
            max_length=max_l,
            exclude_words=exclude_words,
            rng=chooser,
        )

        questions = []
        used = []
        for w in picked:
            distractors = WordValidator.common_spelling_variants(w.text)
            while len(distractors) < 3:
                alt = w.text[:-1] + chooser.choice(["E", "A", "S", "T"])
                if alt != w.text and alt not in distractors:
                    distractors.append(alt)
            options = [w.text] + distractors[:3]
            chooser.shuffle(options)
            questions.append(
                {
                    "word": w.text,
                    "masked": self._mask_word(w.text, chooser),
                    "meaning": w.meaning,
                    "pos": w.part_of_speech,
                    "options": options,
                    "eliminated": [],
                    "selected": None,
                    "correct": None,
                }
            )
            used.append(w.text)

        state: dict[str, Any] = {
            "questions": questions,
            "current_index": 0,
            "total_questions": len(questions),
            "correct_count": 0,
            "round_streak": 0,
            "best_round_streak": 0,
            "hints_used": 0,
            "finished": False,
            "won": False,
            "score": 0,
            "accuracy": 0.0,
        }
        return state, used, time_limit

    def public_state(self, state: dict[str, Any], reveal_solution: bool = False) -> dict[str, Any]:
        idx = min(state["current_index"], max(0, len(state["questions"]) - 1))
        q = state["questions"][idx] if state["questions"] else {}
        return {
            "current_index": idx + 1,
            "total_questions": state["total_questions"],
            "correct_count": state["correct_count"],
            "round_streak": state["round_streak"],
            "masked": q.get("masked", ""),
            "meaning": q.get("meaning", ""),
            "pos": q.get("pos", ""),
            "options": q.get("options", []),
            "eliminated": q.get("eliminated", []),
            "hints_used": state["hints_used"],
            "finished": state["finished"],
            "won": state["won"],
            "score": state["score"],
            "accuracy": state["accuracy"],
            "review": [
                {
                    "word": item["word"],
                    "selected": item["selected"],
                    "correct": item["correct"],
                    "meaning": item["meaning"],
                }
                for item in state["questions"]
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
            return {"ok": False, "error": "Spelling Challenge has already ended."}

        idx = state["current_index"]
        q = state["questions"][idx]

        if action == "hint":
            wrong_opts = [
                opt for opt in q["options"] if opt != q["word"] and opt not in q["eliminated"]
            ]
            if len(wrong_opts) < 2:
                return {"ok": False, "error": "Hint already applied to this question."}
            q["eliminated"].extend(wrong_opts[:2])
            state["hints_used"] += 1
            return {
                "ok": True,
                "eliminated": q["eliminated"],
                "message": "Eliminated two incorrect spellings!",
                "finished": False,
                "won": False,
            }

        if action != "answer":
            return {"ok": False, "error": "Unsupported action."}

        choice = sanitize_word(str(payload.get("choice", "")))
        if choice not in q["options"]:
            return {"ok": False, "error": "Please select one of the listed options."}

        is_correct = choice == q["word"]
        q["selected"] = choice
        q["correct"] = is_correct

        mult = DIFFICULTY_SCORE_MULT.get(difficulty, 1.0)
        if is_correct:
            state["correct_count"] += 1
            state["round_streak"] += 1
            state["best_round_streak"] = max(state["best_round_streak"], state["round_streak"])
            streak_bonus = min(50, state["round_streak"] * 10)
            state["score"] += int(round((75 + streak_bonus) * mult))
        else:
            state["round_streak"] = 0

        if state["current_index"] + 1 < state["total_questions"]:
            state["current_index"] += 1
            return {
                "ok": True,
                "was_correct": is_correct,
                "expected": q["word"],
                "finished": False,
                "won": False,
                "score": state["score"],
                "message": "Correct spelling!" if is_correct else f"Correct spelling was {q['word']}.",
            }

        state["finished"] = True
        total = max(1, state["total_questions"])
        acc = round((state["correct_count"] / total) * 100.0, 1)
        state["accuracy"] = acc
        won = acc >= 60.0
        state["won"] = won
        if won:
            time_bonus = max(0, 90 - elapsed_seconds // 3)
            hint_penalty = state["hints_used"] * 20
            state["score"] = max(50, state["score"] + time_bonus - hint_penalty)
        return {
            "ok": True,
            "was_correct": is_correct,
            "expected": q["word"],
            "finished": True,
            "won": won,
            "score": state["score"],
            "accuracy": state["accuracy"],
            "message": f"Finished with {state['correct_count']}/{total} correct ({acc}%)!",
        }
