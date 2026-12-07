"""Crossword Puzzle engine: algorithmic intersecting layout, numbered Across/Down clues, and validation."""

from __future__ import annotations

import random
from typing import Any

from app.games.base import BaseGameEngine, DIFFICULTY_SCORE_MULT, GameMetadata
from app.utils.validators import sanitize_word
from app.word_engine import WordGenerator

CROSSWORD_CONFIG: dict[str, tuple[int, int, int]] = {
    # difficulty -> (target_words, min_len, max_len)
    "beginner": (5, 4, 6),
    "intermediate": (7, 4, 8),
    "advanced": (9, 5, 9),
    "expert": (11, 5, 10),
}


class CrosswordEngine(BaseGameEngine):
    """Generates intersecting Crossword grids with numbered Across & Down clues."""

    metadata = GameMetadata(
        slug="crossword",
        name="Crossword Puzzle",
        tagline="Solve intersecting Across and Down clues on a numbered grid.",
        description="Fill numbered intersecting cells using real dictionary clues across four difficulty levels, with cell hints and answer checking.",
        instructions=(
            "Click any white cell or select a clue from Across/Down to type letters. "
            "Use Arrow keys or Tab to navigate, Hint to reveal a square, and Submit Grid when finished."
        ),
        icon="bi-grid-fill",
        accent_color="#6366f1",
        base_xp=80,
        sort_order=5,
    )

    @staticmethod
    def _can_place(
        board: dict[tuple[int, int], str],
        word: str,
        r0: int,
        c0: int,
        direction: str,
    ) -> tuple[bool, int]:
        """Check whether `word` can be placed legally at (r0, c0) with at least 1 intersection."""
        dr, dc = (0, 1) if direction == "across" else (1, 0)
        # Ensure cell immediately before start and after end are empty
        before = (r0 - dr, c0 - dc)
        after = (r0 + dr * len(word), c0 + dc * len(word))
        if before in board or after in board:
            return False, 0

        intersections = 0
        for idx, ch in enumerate(word):
            rr = r0 + dr * idx
            cc = c0 + dc * idx
            existing = board.get((rr, cc))
            if existing is not None:
                if existing != ch:
                    return False, 0
                intersections += 1
            else:
                # Perpendicular neighbors must remain empty when not intersecting
                if direction == "across":
                    if (rr - 1, cc) in board or (rr + 1, cc) in board:
                        return False, 0
                else:
                    if (rr, cc - 1) in board or (rr, cc + 1) in board:
                        return False, 0

        return intersections > 0, intersections

    @classmethod
    def _build_layout(
        cls,
        word_records: list[tuple[str, str]],
        target_count: int,
        rng: random.Random,
    ) -> tuple[list[list[str | None]], list[dict[str, Any]]]:
        """Construct a compact intersecting crossword grid from candidate (word, clue) pairs."""
        # Start with a medium-length anchor word horizontally
        sorted_pool = sorted(word_records, key=lambda item: (-len(item[0]), item[0]))
        if not sorted_pool:
            sorted_pool = [("PUZZLE", "A problem designed to test ingenuity."), ("LETTER", "A character of the alphabet.")]

        anchor_word, anchor_clue = sorted_pool[len(sorted_pool) // 3]
        board: dict[tuple[int, int], str] = {}
        placed: list[dict[str, Any]] = []

        for idx, ch in enumerate(anchor_word):
            board[(0, idx)] = ch
        placed.append(
            {
                "word": anchor_word,
                "clue": anchor_clue,
                "row": 0,
                "col": 0,
                "direction": "across",
            }
        )

        remaining = [pair for pair in word_records if pair[0] != anchor_word]
        rng.shuffle(remaining)

        for word, clue in remaining:
            if len(placed) >= target_count:
                break
            best_spot: tuple[int, int, str, int] | None = None
            for idx, ch in enumerate(word):
                for (br, bc), bch in list(board.items()):
                    if bch != ch:
                        continue
                    for direction in ("down", "across"):
                        r0 = br - idx if direction == "down" else br
                        c0 = bc if direction == "down" else bc - idx
                        ok, hits = cls._can_place(board, word, r0, c0, direction)
                        if ok:
                            if best_spot is None or hits > best_spot[3]:
                                best_spot = (r0, c0, direction, hits)
            if best_spot is not None:
                r0, c0, direction, _ = best_spot
                dr, dc = (0, 1) if direction == "across" else (1, 0)
                for step, ch in enumerate(word):
                    board[(r0 + dr * step, c0 + dc * step)] = ch
                placed.append(
                    {
                        "word": word,
                        "clue": clue,
                        "row": r0,
                        "col": c0,
                        "direction": direction,
                    }
                )

        # Normalize coordinates to 0..rows-1, 0..cols-1
        min_r = min(r for r, _ in board)
        max_r = max(r for r, _ in board)
        min_c = min(c for _, c in board)
        max_c = max(c for _, c in board)

        rows = max_r - min_r + 1
        cols = max_c - min_c + 1
        solution_grid: list[list[str | None]] = [[None for _ in range(cols)] for _ in range(rows)]
        for (r, c), ch in board.items():
            solution_grid[r - min_r][c - min_c] = ch

        for entry in placed:
            entry["row"] -= min_r
            entry["col"] -= min_c

        # Assign standard crossword numbers in row-major order
        start_positions = sorted({(e["row"], e["col"]) for e in placed})
        number_map = {pos: idx + 1 for idx, pos in enumerate(start_positions)}
        for entry in placed:
            entry["number"] = number_map[(entry["row"], entry["col"])]
            entry["length"] = len(entry["word"])

        placed.sort(key=lambda e: (e["direction"], e["number"]))
        return solution_grid, placed

    def create_initial_state(
        self,
        difficulty: str,
        mode: str,
        exclude_words: set[str],
        seed_words: list[str] | None = None,
        rng: random.Random | None = None,
    ) -> tuple[dict[str, Any], list[str], int]:
        chooser = rng or self.build_rng(mode, self.metadata.slug)
        target_count, min_l, max_l = CROSSWORD_CONFIG.get(difficulty, (7, 4, 8))

        words = WordGenerator.pick_words(
            count=target_count * 4,
            difficulty=difficulty,
            min_length=min_l,
            max_length=max_l,
            exclude_words=exclude_words,
            rng=chooser,
        )
        word_pairs = [(w.text, w.meaning) for w in words]
        solution_grid, entries = self._build_layout(word_pairs, target_count, chooser)

        rows = len(solution_grid)
        cols = len(solution_grid[0]) if rows else 0
        user_grid = [[("" if solution_grid[r][c] is not None else None) for c in range(cols)] for r in range(rows)]

        used_words = [e["word"] for e in entries]
        state: dict[str, Any] = {
            "rows": rows,
            "cols": cols,
            "solution_grid": solution_grid,
            "user_grid": user_grid,
            "entries": entries,
            "hints_used": 0,
            "checks_used": 0,
            "checked_correct": [],
            "finished": False,
            "won": False,
            "score": 0,
            "accuracy": 0.0,
        }
        return state, used_words, self.time_limit_for(difficulty, 1.5)

    def public_state(self, state: dict[str, Any], reveal_solution: bool = False) -> dict[str, Any]:
        numbers_grid: list[list[int | None]] = [
            [None for _ in range(state["cols"])] for _ in range(state["rows"])
        ]
        for entry in state["entries"]:
            numbers_grid[entry["row"]][entry["col"]] = entry["number"]

        across_clues = [
            {
                "number": e["number"],
                "clue": e["clue"],
                "length": e["length"],
                "row": e["row"],
                "col": e["col"],
                "answer": e["word"] if (state["finished"] or reveal_solution) else None,
            }
            for e in state["entries"]
            if e["direction"] == "across"
        ]
        down_clues = [
            {
                "number": e["number"],
                "clue": e["clue"],
                "length": e["length"],
                "row": e["row"],
                "col": e["col"],
                "answer": e["word"] if (state["finished"] or reveal_solution) else None,
            }
            for e in state["entries"]
            if e["direction"] == "down"
        ]

        return {
            "rows": state["rows"],
            "cols": state["cols"],
            "user_grid": state["user_grid"],
            "numbers_grid": numbers_grid,
            "across_clues": across_clues,
            "down_clues": down_clues,
            "checked_correct": state["checked_correct"],
            "hints_used": state["hints_used"],
            "finished": state["finished"],
            "won": state["won"],
            "score": state["score"],
            "accuracy": state["accuracy"],
            "solution_grid": state["solution_grid"] if (state["finished"] or reveal_solution) else None,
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
            return {"ok": False, "error": "This Crossword puzzle is already finished."}

        # Sync client grid snapshot if provided
        incoming_grid = payload.get("grid")
        if isinstance(incoming_grid, list) and len(incoming_grid) == state["rows"]:
            for r in range(state["rows"]):
                if not isinstance(incoming_grid[r], list) or len(incoming_grid[r]) != state["cols"]:
                    continue
                for c in range(state["cols"]):
                    if state["solution_grid"][r][c] is not None:
                        val = sanitize_word(str(incoming_grid[r][c] or ""))[:1]
                        state["user_grid"][r][c] = val

        if action == "hint":
            # Reveal one empty or incorrect cell
            r_hint = payload.get("row")
            c_hint = payload.get("col")
            target_cell: tuple[int, int] | None = None
            if (
                isinstance(r_hint, int)
                and isinstance(c_hint, int)
                and 0 <= r_hint < state["rows"]
                and 0 <= c_hint < state["cols"]
                and state["solution_grid"][r_hint][c_hint] is not None
                and state["user_grid"][r_hint][c_hint] != state["solution_grid"][r_hint][c_hint]
            ):
                target_cell = (r_hint, c_hint)
            else:
                for r in range(state["rows"]):
                    for c in range(state["cols"]):
                        sol = state["solution_grid"][r][c]
                        if sol is not None and state["user_grid"][r][c] != sol:
                            target_cell = (r, c)
                            break
                    if target_cell:
                        break

            if target_cell is None:
                return {"ok": False, "error": "Every crossword square is already correct!"}

            rr, cc = target_cell
            state["user_grid"][rr][cc] = state["solution_grid"][rr][cc]
            state["hints_used"] += 1
            if [rr, cc] not in state["checked_correct"]:
                state["checked_correct"].append([rr, cc])
            return {
                "ok": True,
                "row": rr,
                "col": cc,
                "letter": state["solution_grid"][rr][cc],
                "message": f"Revealed square ({rr + 1}, {cc + 1}): {state['solution_grid'][rr][cc]}.",
                "finished": False,
                "won": False,
            }

        if action == "check":
            state["checks_used"] += 1
            correct_cells = []
            wrong_cells = []
            total_cells = 0
            for r in range(state["rows"]):
                for c in range(state["cols"]):
                    sol = state["solution_grid"][r][c]
                    if sol is None:
                        continue
                    total_cells += 1
                    val = state["user_grid"][r][c] or ""
                    if val == sol:
                        correct_cells.append([r, c])
                    elif val:
                        wrong_cells.append([r, c])
            state["checked_correct"] = correct_cells
            return {
                "ok": True,
                "correct_cells": correct_cells,
                "wrong_cells": wrong_cells,
                "total_cells": total_cells,
                "message": f"{len(correct_cells)}/{total_cells} squares verified.",
                "finished": False,
                "won": False,
            }

        if action != "submit":
            return {"ok": False, "error": "Unsupported action."}

        total_cells = 0
        correct_count = 0
        for r in range(state["rows"]):
            for c in range(state["cols"]):
                sol = state["solution_grid"][r][c]
                if sol is None:
                    continue
                total_cells += 1
                if (state["user_grid"][r][c] or "") == sol:
                    correct_count += 1

        won = total_cells > 0 and correct_count == total_cells
        state["finished"] = True
        state["won"] = won
        state["accuracy"] = round((correct_count / max(1, total_cells)) * 100.0, 1)

        mult = DIFFICULTY_SCORE_MULT.get(difficulty, 1.0)
        if won:
            base = len(state["entries"]) * 65
            time_bonus = max(0, 200 - elapsed_seconds // 3)
            hint_penalty = state["hints_used"] * 30
            check_penalty = state["checks_used"] * 15
            state["score"] = max(120, int(round((base + time_bonus - hint_penalty - check_penalty) * mult)))
        else:
            state["score"] = max(0, int(round(correct_count * 8 * mult)))

        return {
            "ok": True,
            "finished": True,
            "won": won,
            "score": state["score"],
            "accuracy": state["accuracy"],
            "message": "Crossword completed perfectly!" if won else f"Solved {correct_count}/{total_cells} squares.",
        }
