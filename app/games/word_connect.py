"""Word Connect engine: circular letter wheel where players connect letters into valid words across levels."""

from __future__ import annotations

import random
from typing import Any

from app.games.base import BaseGameEngine, DIFFICULTY_SCORE_MULT, GameMetadata
from app.utils.validators import sanitize_word
from app.word_engine import WordGenerator, WordValidator

CONNECT_LEVEL_CONFIG: dict[str, tuple[int, int]] = {
    # difficulty -> (base_word_len, levels_per_session)
    "beginner": (5, 2),
    "intermediate": (6, 3),
    "advanced": (7, 3),
    "expert": (8, 4),
}


class WordConnectEngine(BaseGameEngine):
    """Multi-level Word Connect puzzle with bonus words, wheel shuffling, and hints."""

    metadata = GameMetadata(
        slug="word_connect",
        name="Word Connect",
        tagline="Link wheel letters into valid words across ascending levels.",
        description="Connect random letters on the wheel to discover all target words—plus extra dictionary bonus words—through escalating levels.",
        instructions=(
            "Tap or drag letters around the wheel (or type on your keyboard) to form valid words of 3+ letters. "
            "Discover all target words to clear the level and advance!"
        ),
        icon="bi-diagram-3-fill",
        accent_color="#8b5cf6",
        base_xp=70,
        sort_order=3,
    )

    @staticmethod
    def _build_level(
        letter_len: int,
        difficulty: str,
        exclude_words: set[str],
        rng: random.Random,
    ) -> dict[str, Any]:
        # Pick a root word that yields at least 3 valid subwords from the dictionary
        candidates = WordGenerator.pick_words(
            count=25,
            difficulty=difficulty,
            min_length=letter_len,
            max_length=letter_len,
            exclude_words=exclude_words,
            rng=rng,
        )
        chosen_root = None
        chosen_subwords: list[str] = []
        for word_obj in candidates:
            subwords = WordGenerator.find_subwords(word_obj.text, min_length=3, max_words=8)
            sub_texts = [w.text for w in subwords]
            if word_obj.text not in sub_texts:
                sub_texts.append(word_obj.text)
            if len(sub_texts) >= 3:
                chosen_root = word_obj.text
                chosen_subwords = sorted(set(sub_texts), key=lambda s: (len(s), s))[:7]
                break

        if chosen_root is None:
            chosen_root = candidates[0].text if candidates else "PLANET"
            chosen_subwords = [chosen_root]

        letters = list(chosen_root)
        rng.shuffle(letters)
        return {
            "root_word": chosen_root,
            "letters": letters,
            "targets": chosen_subwords,
            "found_targets": [],
            "bonus_words": [],
            "revealed_hints": {},
        }

    def create_initial_state(
        self,
        difficulty: str,
        mode: str,
        exclude_words: set[str],
        seed_words: list[str] | None = None,
        rng: random.Random | None = None,
    ) -> tuple[dict[str, Any], list[str], int]:
        chooser = rng or self.build_rng(mode, self.metadata.slug)
        base_len, total_levels = CONNECT_LEVEL_CONFIG.get(difficulty, (6, 3))

        levels: list[dict[str, Any]] = []
        used_roots = set(exclude_words)
        for lvl_idx in range(total_levels):
            lvl_len = min(9, base_len + (1 if lvl_idx >= 2 else 0))
            lvl = self._build_level(lvl_len, difficulty, used_roots, chooser)
            used_roots.add(lvl["root_word"])
            levels.append(lvl)

        seed_used = [lvl["root_word"] for lvl in levels]
        state: dict[str, Any] = {
            "levels": levels,
            "current_level": 0,
            "total_levels": len(levels),
            "hints_used": 0,
            "attempts": 0,
            "finished": False,
            "won": False,
            "score": 0,
            "accuracy": 0.0,
        }
        return state, seed_used, self.time_limit_for(difficulty, 1.2)

    def public_state(self, state: dict[str, Any], reveal_solution: bool = False) -> dict[str, Any]:
        idx = min(state["current_level"], len(state["levels"]) - 1)
        lvl = state["levels"][idx]
        found_set = set(lvl["found_targets"])
        masked_targets = []
        for word in lvl["targets"]:
            if word in found_set or state["finished"] or reveal_solution:
                masked_targets.append({"word": word, "length": len(word), "found": word in found_set})
            else:
                hint_count = int(lvl["revealed_hints"].get(word, 0))
                mask = word[:hint_count] + ("_" * (len(word) - hint_count))
                masked_targets.append({"word": mask, "length": len(word), "found": False})

        return {
            "current_level": state["current_level"] + 1,
            "total_levels": state["total_levels"],
            "letters": lvl["letters"],
            "targets": masked_targets,
            "bonus_words": lvl["bonus_words"],
            "hints_used": state["hints_used"],
            "finished": state["finished"],
            "won": state["won"],
            "score": state["score"],
            "accuracy": state["accuracy"],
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
            return {"ok": False, "error": "Word Connect session is already complete."}

        idx = state["current_level"]
        lvl = state["levels"][idx]

        if action == "shuffle":
            random.shuffle(lvl["letters"])
            return {"ok": True, "letters": lvl["letters"], "finished": False, "won": False}

        if action == "hint":
            remaining = [w for w in lvl["targets"] if w not in lvl["found_targets"]]
            if not remaining:
                return {"ok": False, "error": "All words in this level are already solved."}
            target = remaining[0]
            prev = int(lvl["revealed_hints"].get(target, 0))
            if prev >= len(target) - 1:
                return {"ok": False, "error": "That word is already nearly fully revealed."}
            lvl["revealed_hints"][target] = prev + 1
            state["hints_used"] += 1
            return {
                "ok": True,
                "message": f"Revealed letter {prev + 1} of a {len(target)}-letter word: '{target[prev]}'.",
                "finished": False,
                "won": False,
            }

        if action == "forfeit":
            state["finished"] = True
            state["won"] = False
            solved_total = sum(len(lv["found_targets"]) for lv in state["levels"])
            target_total = max(1, sum(len(lv["targets"]) for lv in state["levels"]))
            state["score"] = max(state["score"], solved_total * 25)
            state["accuracy"] = round((solved_total / target_total) * 100.0, 1)
            return {
                "ok": True,
                "finished": True,
                "won": False,
                "score": state["score"],
                "accuracy": state["accuracy"],
                "message": "Round ended.",
            }

        if action != "submit":
            return {"ok": False, "error": "Unsupported action."}

        guess = sanitize_word(str(payload.get("word", "")))
        if len(guess) < 3:
            return {"ok": False, "error": "Connect at least 3 letters."}
        if not WordValidator.can_form_from_letters(guess, lvl["letters"]):
            state["attempts"] += 1
            return {"ok": False, "error": f"'{guess}' uses letters not on the wheel."}

        state["attempts"] += 1
        if guess in lvl["found_targets"] or guess in lvl["bonus_words"]:
            return {"ok": False, "error": f"You already discovered '{guess}'."}

        if guess in lvl["targets"]:
            lvl["found_targets"].append(guess)
            state["score"] += len(guess) * 25
            msg = f"Target word found: {guess}!"
        elif WordValidator.is_known_word(guess, min_length=3):
            lvl["bonus_words"].append(guess)
            state["score"] += len(guess) * 15
            msg = f"Bonus word '{guess}' (+{len(guess) * 15} pts)!"
        else:
            return {"ok": False, "error": f"'{guess}' is not recognized in our dictionary."}

        level_cleared = len(lvl["found_targets"]) == len(lvl["targets"])
        all_done = False
        if level_cleared:
            if state["current_level"] + 1 < state["total_levels"]:
                state["current_level"] += 1
                msg = f"Level {idx + 1} cleared! Advancing to Level {state['current_level'] + 1}."
            else:
                all_done = True
                state["finished"] = True
                state["won"] = True
                mult = DIFFICULTY_SCORE_MULT.get(difficulty, 1.0)
                time_bonus = max(0, 150 - elapsed_seconds // 3)
                hint_penalty = state["hints_used"] * 35
                state["score"] = max(120, int(round((state["score"] + time_bonus - hint_penalty) * mult)))
                total_targets = sum(len(lv["targets"]) for lv in state["levels"])
                state["accuracy"] = round(
                    min(100.0, (total_targets / max(1, state["attempts"])) * 100.0), 1
                )
                msg = "All Word Connect levels conquered!"

        return {
            "ok": True,
            "message": msg,
            "level_cleared": level_cleared,
            "finished": all_done,
            "won": all_done,
            "score": state["score"],
            "accuracy": state["accuracy"],
        }
