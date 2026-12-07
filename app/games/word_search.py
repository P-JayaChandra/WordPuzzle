"""Word Search engine: multi-directional random letter grid with horizontal, vertical, diagonal, and reverse words."""

from __future__ import annotations

import random
import string
from typing import Any

from app.games.base import BaseGameEngine, DIFFICULTY_SCORE_MULT, GameMetadata
from app.utils.validators import sanitize_word
from app.word_engine import WordGenerator

DIRECTIONS: tuple[tuple[int, int, str], ...] = (
    (0, 1, "E"),
    (0, -1, "W"),
    (1, 0, "S"),
    (-1, 0, "N"),
    (1, 1, "SE"),
    (-1, -1, "NW"),
    (1, -1, "SW"),
    (-1, 1, "NE"),
)

GRID_CONFIG: dict[str, tuple[int, int, bool]] = {
    # difficulty -> (grid_size, target_word_count, allow_reverse_and_diag)
    "beginner": (8, 5, True),
    "intermediate": (10, 7, True),
    "advanced": (12, 9, True),
    "expert": (14, 11, True),
}


class WordSearchEngine(BaseGameEngine):
    """Generates random multi-directional Word Search grids and validates selections."""

    metadata = GameMetadata(
        slug="word_search",
        name="Word Search",
        tagline="Scan rows, columns, and diagonals—including backwards!",
        description="Locate all hidden words across a dynamic letter matrix spanning horizontal, vertical, diagonal, and reverse paths.",
        instructions=(
            "Click the first letter and drag (or click start then end letter) across any straight horizontal, "
            "vertical, or diagonal path—forward or reverse—to claim a word."
        ),
        icon="bi-search",
        accent_color="#3b82f6",
        base_xp=65,
        sort_order=2,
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
        size, target_count, _ = GRID_CONFIG.get(difficulty, (10, 7, True))

        candidates = WordGenerator.pick_words(
            count=target_count * 3,
            difficulty=difficulty,
            min_length=4,
            max_length=min(9, size - 1),
            exclude_words=exclude_words,
            rng=chooser,
        )
        candidate_words = [w.text for w in candidates]
        if seed_words:
            merged = [sanitize_word(w) for w in seed_words if 4 <= len(sanitize_word(w)) <= size - 1]
            for w in candidate_words:
                if w not in merged:
                    merged.append(w)
            candidate_words = merged

        grid = [["" for _ in range(size)] for _ in range(size)]
        placements: list[dict[str, Any]] = []

        # Guarantee at least one reverse or diagonal placement when space allows
        dir_pool = list(DIRECTIONS)
        for idx, word in enumerate(candidate_words):
            if len(placements) >= target_count:
                break
            placed = self._place_word(grid, word, size, dir_pool, chooser, prefer_reverse=(idx % 2 == 1))
            if placed is not None:
                placements.append(placed)

        # Fill remaining cells with weighted uppercase letters
        alphabet = string.ascii_uppercase + "AEIOURSTLN"
        for r in range(size):
            for c in range(size):
                if not grid[r][c]:
                    grid[r][c] = chooser.choice(alphabet)

        placed_words = [p["word"] for p in placements]
        state: dict[str, Any] = {
            "size": size,
            "grid": grid,
            "placements": placements,
            "words": placed_words,
            "found_words": [],
            "found_cells": [],
            "hinted_cells": [],
            "hints_used": 0,
            "attempts": 0,
            "finished": False,
            "won": False,
            "score": 0,
            "accuracy": 0.0,
        }
        return state, placed_words, self.time_limit_for(difficulty, 1.1)

    @staticmethod
    def _place_word(
        grid: list[list[str]],
        word: str,
        size: int,
        directions: list[tuple[int, int, str]],
        rng: random.Random,
        prefer_reverse: bool = False,
    ) -> dict[str, Any] | None:
        dirs = list(directions)
        rng.shuffle(dirs)
        if prefer_reverse:
            dirs.sort(key=lambda d: 0 if (d[0] < 0 or d[1] < 0) else 1)

        coords = [(r, c) for r in range(size) for c in range(size)]
        rng.shuffle(coords)

        for dr, dc, label in dirs:
            for r0, c0 in coords:
                r_end = r0 + dr * (len(word) - 1)
                c_end = c0 + dc * (len(word) - 1)
                if not (0 <= r_end < size and 0 <= c_end < size):
                    continue
                can_place = True
                cells = []
                for step, ch in enumerate(word):
                    rr = r0 + dr * step
                    cc = c0 + dc * step
                    existing = grid[rr][cc]
                    if existing and existing != ch:
                        can_place = False
                        break
                    cells.append([rr, cc])
                if can_place:
                    for step, ch in enumerate(word):
                        rr = r0 + dr * step
                        cc = c0 + dc * step
                        grid[rr][cc] = ch
                    return {
                        "word": word,
                        "direction": label,
                        "cells": cells,
                    }
        return None

    def public_state(self, state: dict[str, Any], reveal_solution: bool = False) -> dict[str, Any]:
        return {
            "size": state["size"],
            "grid": state["grid"],
            "words": state["words"],
            "found_words": state["found_words"],
            "found_cells": state["found_cells"],
            "hinted_cells": state["hinted_cells"],
            "hints_used": state["hints_used"],
            "finished": state["finished"],
            "won": state["won"],
            "score": state["score"],
            "accuracy": state["accuracy"],
            "placements": state["placements"] if (state["finished"] or reveal_solution) else None,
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
            return {"ok": False, "error": "This Word Search puzzle is already complete."}

        if action == "hint":
            remaining = [p for p in state["placements"] if p["word"] not in state["found_words"]]
            if not remaining:
                return {"ok": False, "error": "All words have already been found."}
            target = remaining[0]
            start_cell = target["cells"][0]
            if start_cell not in state["hinted_cells"]:
                state["hinted_cells"].append(start_cell)
            state["hints_used"] += 1
            return {
                "ok": True,
                "hint_cell": start_cell,
                "word": target["word"],
                "message": f"Look at row {start_cell[0] + 1}, col {start_cell[1] + 1} for '{target['word']}'.",
                "finished": False,
                "won": False,
            }

        if action == "forfeit":
            state["finished"] = True
            state["won"] = False
            found_n = len(state["found_words"])
            total_n = max(1, len(state["words"]))
            state["score"] = found_n * 35
            state["accuracy"] = round((found_n / total_n) * 100.0, 1)
            return {
                "ok": True,
                "finished": True,
                "won": False,
                "score": state["score"],
                "accuracy": state["accuracy"],
                "message": f"Found {found_n} of {total_n} words.",
            }

        if action != "select":
            return {"ok": False, "error": "Unsupported action."}

        start = payload.get("start")
        end = payload.get("end")
        if (
            not isinstance(start, list)
            or not isinstance(end, list)
            or len(start) != 2
            or len(end) != 2
        ):
            return {"ok": False, "error": "Invalid start or end cell coordinates."}

        r1, c1 = int(start[0]), int(start[1])
        r2, c2 = int(end[0]), int(end[1])
        size = state["size"]
        if not (0 <= r1 < size and 0 <= c1 < size and 0 <= r2 < size and 0 <= c2 < size):
            return {"ok": False, "error": "Selected coordinates are outside the grid."}

        dr_raw = r2 - r1
        dc_raw = c2 - c1
        steps = max(abs(dr_raw), abs(dc_raw))
        if steps == 0 or (dr_raw != 0 and dc_raw != 0 and abs(dr_raw) != abs(dc_raw)):
            state["attempts"] += 1
            return {"ok": False, "error": "Selection must form a straight horizontal, vertical, or diagonal line."}

        dr = 0 if dr_raw == 0 else (1 if dr_raw > 0 else -1)
        dc = 0 if dc_raw == 0 else (1 if dc_raw > 0 else -1)
        selected_cells = [[r1 + dr * i, c1 + dc * i] for i in range(steps + 1)]
        word_forward = "".join(state["grid"][r][c] for r, c in selected_cells)
        word_reverse = word_forward[::-1]

        matched_word = None
        for candidate in (word_forward, word_reverse):
            if candidate in state["words"] and candidate not in state["found_words"]:
                matched_word = candidate
                break

        state["attempts"] += 1
        if matched_word is None:
            return {"ok": False, "error": f"'{word_forward}' is not a remaining hidden word."}

        state["found_words"].append(matched_word)
        for cell in selected_cells:
            if cell not in state["found_cells"]:
                state["found_cells"].append(cell)

        all_found = len(state["found_words"]) == len(state["words"])
        if all_found:
            state["finished"] = True
            state["won"] = True
            mult = DIFFICULTY_SCORE_MULT.get(difficulty, 1.0)
            base_pts = len(state["words"]) * 70
            time_bonus = max(0, 180 - elapsed_seconds // 2)
            hint_penalty = state["hints_used"] * 45
            state["score"] = max(120, int(round((base_pts + time_bonus - hint_penalty) * mult)))
            state["accuracy"] = round(
                min(100.0, (len(state["words"]) / max(1, state["attempts"])) * 100.0), 1
            )

        return {
            "ok": True,
            "matched_word": matched_word,
            "cells": selected_cells,
            "finished": all_found,
            "won": all_found,
            "score": state["score"],
            "accuracy": state["accuracy"],
            "message": f"Found {matched_word}!" + (" All words cleared!" if all_found else ""),
        }
