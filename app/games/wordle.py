"""Wordle Challenge engine: 5-letter deduction in 6 attempts with Green/Yellow/Grey feedback."""

from __future__ import annotations

import random
from typing import Any

from app.games.base import BaseGameEngine, DIFFICULTY_SCORE_MULT, GameMetadata
from app.utils.validators import sanitize_word
from app.word_engine import WordGenerator, WordValidator


class WordleEngine(BaseGameEngine):
    """Implements Wordle Challenge with exact duplicate-letter feedback and hints."""

    metadata = GameMetadata(
        slug="wordle",
        name="Wordle Challenge",
        tagline="Deduce the hidden five-letter word in six sharp tries.",
        description="Guess the secret 5-letter word within 6 attempts using Green (exact), Yellow (present), and Grey (absent) tile feedback.",
        instructions=(
            "Type any valid 5-letter English word and press Enter. "
            "Green means the letter is in the right spot; Yellow means it belongs elsewhere; "
            "Grey means it does not appear in the target word."
        ),
        icon="bi-grid-3x3-gap-fill",
        accent_color="#10b981",
        base_xp=60,
        sort_order=1,
    )

    MAX_ATTEMPTS = 6
    WORD_LENGTH = 5

    def create_initial_state(
        self,
        difficulty: str,
        mode: str,
        exclude_words: set[str],
        seed_words: list[str] | None = None,
        rng: random.Random | None = None,
    ) -> tuple[dict[str, Any], list[str], int]:
        chooser = rng or self.build_rng(mode, self.metadata.slug)
        target_word_str = ""
        meaning = ""
        if seed_words:
            rec = WordValidator.get_word_record(seed_words[0])
            if rec and len(rec.text) == self.WORD_LENGTH:
                target_word_str = rec.text
                meaning = rec.meaning

        if not target_word_str:
            picked = WordGenerator.pick_single_word(
                difficulty=difficulty,
                min_length=self.WORD_LENGTH,
                max_length=self.WORD_LENGTH,
                exclude_words=exclude_words,
                wordle_only=True,
                rng=chooser,
            )
            if picked is None:
                picked = WordGenerator.pick_single_word(
                    min_length=self.WORD_LENGTH,
                    max_length=self.WORD_LENGTH,
                    rng=chooser,
                )
            target_word_str = picked.text if picked else "SPARK"
            meaning = picked.meaning if picked else "A small fiery particle or flash of insight."

        state: dict[str, Any] = {
            "target": target_word_str,
            "meaning": meaning,
            "max_attempts": self.MAX_ATTEMPTS,
            "word_length": self.WORD_LENGTH,
            "guesses": [],
            "evaluations": [],
            "keyboard": {},
            "revealed_positions": {},
            "hints_used": 0,
            "finished": False,
            "won": False,
            "score": 0,
            "accuracy": 0.0,
        }
        return state, [target_word_str], self.time_limit_for(difficulty, 1.0)

    @staticmethod
    def evaluate_guess(guess: str, target: str) -> list[str]:
        """Compute exact Wordle status ('correct', 'present', 'absent') handling duplicates."""
        n = len(target)
        result = ["absent"] * n
        remaining: dict[str, int] = {}

        for idx in range(n):
            if guess[idx] == target[idx]:
                result[idx] = "correct"
            else:
                ch = target[idx]
                remaining[ch] = remaining.get(ch, 0) + 1

        for idx in range(n):
            if result[idx] == "correct":
                continue
            ch = guess[idx]
            if remaining.get(ch, 0) > 0:
                result[idx] = "present"
                remaining[ch] -= 1

        return result

    @staticmethod
    def _merge_keyboard(keyboard: dict[str, str], guess: str, eval_row: list[str]) -> None:
        priority = {"absent": 1, "present": 2, "correct": 3}
        for ch, status in zip(guess, eval_row):
            prev = keyboard.get(ch)
            if prev is None or priority[status] > priority.get(prev, 0):
                keyboard[ch] = status

    def public_state(self, state: dict[str, Any], reveal_solution: bool = False) -> dict[str, Any]:
        done = bool(state.get("finished")) or reveal_solution
        return {
            "word_length": state["word_length"],
            "max_attempts": state["max_attempts"],
            "guesses": state["guesses"],
            "evaluations": state["evaluations"],
            "keyboard": state["keyboard"],
            "revealed_positions": state["revealed_positions"],
            "hints_used": state["hints_used"],
            "finished": state["finished"],
            "won": state["won"],
            "score": state["score"],
            "accuracy": state["accuracy"],
            "target": state["target"] if done else None,
            "meaning": state["meaning"] if done else None,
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
            return {"ok": False, "error": "This Wordle round has already finished."}

        if action == "hint":
            target = state["target"]
            known_correct = set()
            for row in state["evaluations"]:
                for idx, status in enumerate(row):
                    if status == "correct":
                        known_correct.add(idx)
            for idx_str in state["revealed_positions"]:
                known_correct.add(int(idx_str))

            unrevealed = [i for i in range(len(target)) if i not in known_correct]
            if not unrevealed:
                return {"ok": False, "error": "All letter positions are already revealed!"}
            if state["hints_used"] >= 2:
                return {"ok": False, "error": "Maximum of 2 hints reached for this round."}

            pick_idx = unrevealed[0]
            state["revealed_positions"][str(pick_idx)] = target[pick_idx]
            state["hints_used"] += 1
            return {
                "ok": True,
                "message": f"Hint: Position {pick_idx + 1} is '{target[pick_idx]}'.",
                "finished": False,
                "won": False,
            }

        if action != "guess":
            return {"ok": False, "error": "Unsupported action."}

        guess = sanitize_word(str(payload.get("guess", "")))
        if len(guess) != self.WORD_LENGTH:
            return {"ok": False, "error": "Please enter a 5-letter word."}
        if not WordValidator.is_known_word(guess, min_length=self.WORD_LENGTH):
            return {"ok": False, "error": f"'{guess}' is not in the WordVerse dictionary."}
        if guess in state["guesses"]:
            return {"ok": False, "error": f"You already guessed '{guess}'."}

        target = state["target"]
        evaluation = self.evaluate_guess(guess, target)
        state["guesses"].append(guess)
        state["evaluations"].append(evaluation)
        self._merge_keyboard(state["keyboard"], guess, evaluation)

        won = guess == target
        exhausted = len(state["guesses"]) >= state["max_attempts"]
        finished = won or exhausted

        if finished:
            state["finished"] = True
            state["won"] = won
            attempts = len(state["guesses"])
            mult = DIFFICULTY_SCORE_MULT.get(difficulty, 1.0)
            if won:
                attempt_bonus = (self.MAX_ATTEMPTS - attempts + 1) * 90
                time_bonus = max(0, 120 - elapsed_seconds // 2)
                hint_penalty = state["hints_used"] * 60
                state["score"] = max(100, int(round((250 + attempt_bonus + time_bonus - hint_penalty) * mult)))
                state["accuracy"] = round(max(40.0, 100.0 - (attempts - 1) * 10.0), 1)
            else:
                correct_greens = sum(1 for st in state["keyboard"].values() if st == "correct")
                state["score"] = correct_greens * 20
                state["accuracy"] = round((correct_greens / self.WORD_LENGTH) * 60.0, 1)

        return {
            "ok": True,
            "guess": guess,
            "evaluation": evaluation,
            "finished": finished,
            "won": won,
            "score": state["score"],
            "accuracy": state["accuracy"],
            "message": f"Solved in {len(state['guesses'])}/6!" if won else ("Out of attempts!" if finished else ""),
        }
