"""Accessible text labels and keyboard interaction helpers."""
from __future__ import annotations

from dataclasses import dataclass
import re
import unicodedata


@dataclass(frozen=True)
class AccessibleLabel:
    visible_text: str
    spoken_text: str
    role: str = "text"
    hint: str = ""


def normalize_spoken_text(value: str) -> str:
    text = unicodedata.normalize("NFKC", str(value))
    text = re.sub(r"[_\-]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def score_label(score: int, maximum: int) -> AccessibleLabel:
    maximum = max(0, int(maximum))
    score = max(0, min(int(score), maximum))
    visible = f"{score}/{maximum}"
    spoken = f"{score} out of {maximum} points"
    return AccessibleLabel(visible, spoken, "status")


def timer_label(seconds: int) -> AccessibleLabel:
    value = max(0, int(seconds))
    minutes, remaining = divmod(value, 60)
    visible = f"{minutes:02d}:{remaining:02d}"
    spoken = f"{minutes} minutes and {remaining} seconds remaining"
    return AccessibleLabel(visible, spoken, "timer", "Updates when the timer changes")


def button_label(action: str, subject: str | None = None) -> AccessibleLabel:
    action_text = normalize_spoken_text(action)
    subject_text = normalize_spoken_text(subject or "")
    spoken = " ".join(part for part in (action_text, subject_text) if part)
    if not spoken:
        spoken = "Button"
    return AccessibleLabel(spoken, spoken, "button")


def keyboard_move(position: int, direction: str, size: int, wrap: bool = False) -> int:
    """Move a linear focus index with optional wrapping."""
    if size <= 0:
        raise ValueError("size must be positive")
    current = max(0, min(int(position), size - 1))
    offsets = {"next": 1, "right": 1, "down": 1, "previous": -1, "left": -1, "up": -1}
    if direction not in offsets:
        raise ValueError("unsupported navigation direction")
    target = current + offsets[direction]
    if wrap:
        return target % size
    return max(0, min(target, size - 1))


def grid_move(row: int, column: int, direction: str, rows: int, columns: int) -> tuple[int, int]:
    if rows <= 0 or columns <= 0:
        raise ValueError("grid dimensions must be positive")
    row = max(0, min(int(row), rows - 1))
    column = max(0, min(int(column), columns - 1))
    deltas = {"up": (-1, 0), "down": (1, 0), "left": (0, -1), "right": (0, 1)}
    if direction not in deltas:
        raise ValueError("unsupported grid direction")
    dr, dc = deltas[direction]
    return max(0, min(row + dr, rows - 1)), max(0, min(column + dc, columns - 1))


def announce_game_result(won: bool, score: int, duration_seconds: int) -> str:
    outcome = "Puzzle completed successfully" if won else "Puzzle ended"
    minutes, seconds = divmod(max(0, int(duration_seconds)), 60)
    return f"{outcome}. Score: {max(0, int(score))} points. Time: {minutes} minutes {seconds} seconds."
