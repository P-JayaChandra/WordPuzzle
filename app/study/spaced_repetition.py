"""Deterministic spaced-repetition scheduling for vocabulary study.

The scheduler is intentionally persistence-agnostic. Applications can store each
CardState as JSON and pass it back to review_card on the next study session.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date, timedelta
from enum import Enum
from typing import Iterable, Mapping


class ReviewGrade(int, Enum):
    AGAIN = 0
    HARD = 1
    GOOD = 2
    EASY = 3


@dataclass(frozen=True)
class CardState:
    card_id: str
    repetitions: int = 0
    interval_days: int = 0
    ease_factor: float = 2.5
    due_date: str = ""
    lapses: int = 0
    last_grade: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: Mapping) -> "CardState":
        return cls(
            card_id=str(payload["card_id"]),
            repetitions=max(0, int(payload.get("repetitions", 0))),
            interval_days=max(0, int(payload.get("interval_days", 0))),
            ease_factor=min(3.0, max(1.3, float(payload.get("ease_factor", 2.5)))),
            due_date=str(payload.get("due_date", "")),
            lapses=max(0, int(payload.get("lapses", 0))),
            last_grade=payload.get("last_grade"),
        )


def _safe_today(value: date | None) -> date:
    return value or date.today()


def review_card(
    state: CardState,
    grade: ReviewGrade | int,
    reviewed_on: date | None = None,
) -> CardState:
    """Return the next card state using a bounded SM-2-inspired schedule."""
    try:
        score = ReviewGrade(int(grade))
    except (TypeError, ValueError) as exc:
        raise ValueError("grade must be 0, 1, 2, or 3") from exc

    today = _safe_today(reviewed_on)
    ease = state.ease_factor
    lapses = state.lapses
    repetitions = state.repetitions
    interval = state.interval_days

    if score is ReviewGrade.AGAIN:
        repetitions = 0
        interval = 1
        ease = max(1.3, ease - 0.2)
        lapses += 1
    elif score is ReviewGrade.HARD:
        repetitions += 1
        interval = max(1, round(max(1, interval) * 1.2))
        ease = max(1.3, ease - 0.15)
    elif score is ReviewGrade.GOOD:
        repetitions += 1
        if repetitions == 1:
            interval = 1
        elif repetitions == 2:
            interval = 3
        else:
            interval = max(1, round(max(1, interval) * ease))
    else:
        repetitions += 1
        interval = 4 if repetitions == 1 else max(2, round(max(1, interval) * ease * 1.3))
        ease = min(3.0, ease + 0.1)

    interval = min(interval, 365)
    return CardState(
        card_id=state.card_id,
        repetitions=repetitions,
        interval_days=interval,
        ease_factor=round(ease, 2),
        due_date=(today + timedelta(days=interval)).isoformat(),
        lapses=lapses,
        last_grade=int(score),
    )


def due_cards(states: Iterable[CardState], on_date: date | None = None) -> list[CardState]:
    """Return due cards in stable order; undated cards are immediately due."""
    today = _safe_today(on_date).isoformat()
    return sorted(
        (state for state in states if not state.due_date or state.due_date <= today),
        key=lambda state: (state.due_date or "", state.card_id.casefold()),
    )


def study_summary(states: Iterable[CardState], on_date: date | None = None) -> dict:
    materialized = list(states)
    due = due_cards(materialized, on_date)
    return {
        "total": len(materialized),
        "due": len(due),
        "learning": sum(1 for card in materialized if card.repetitions == 0),
        "mature": sum(1 for card in materialized if card.interval_days >= 21),
        "lapses": sum(card.lapses for card in materialized),
    }


def merge_card_states(local: CardState, remote: CardState) -> CardState:
    """Resolve offline edits by latest due date, then by stronger review history."""
    local_key = (local.due_date, local.repetitions, -local.lapses)
    remote_key = (remote.due_date, remote.repetitions, -remote.lapses)
    winner = local if local_key >= remote_key else remote
    return CardState.from_dict(winner.to_dict())


def grade_label(grade: ReviewGrade | int) -> str:
    labels = {
        ReviewGrade.AGAIN: "Again",
        ReviewGrade.HARD: "Hard",
        ReviewGrade.GOOD: "Good",
        ReviewGrade.EASY: "Easy",
    }
    try:
        return labels[ReviewGrade(int(grade))]
    except (ValueError, TypeError, KeyError) as exc:
        raise ValueError("unknown review grade") from exc
