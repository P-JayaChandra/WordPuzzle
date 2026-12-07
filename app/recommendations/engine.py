"""Explainable, offline game recommendations based on player activity."""
from __future__ import annotations

from dataclasses import dataclass
from math import log1p
from typing import Iterable, Mapping


@dataclass(frozen=True)
class GameSignal:
    game_slug: str
    plays: int = 0
    wins: int = 0
    average_accuracy: float = 0.0
    last_played_days: int | None = None
    preferred_difficulty: str = "intermediate"
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class GameCandidate:
    slug: str
    tags: tuple[str, ...] = ()
    difficulty: str = "intermediate"
    estimated_minutes: int = 5
    is_new: bool = False
    is_active: bool = True


@dataclass(frozen=True)
class Recommendation:
    slug: str
    score: float
    reasons: tuple[str, ...]


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _tag_similarity(left: Iterable[str], right: Iterable[str]) -> float:
    a = {tag.casefold().strip() for tag in left if tag.strip()}
    b = {tag.casefold().strip() for tag in right if tag.strip()}
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def recommend_games(
    candidates: Iterable[GameCandidate],
    history: Iterable[GameSignal],
    *,
    preferred_tags: Iterable[str] = (),
    available_minutes: int | None = None,
    limit: int = 5,
) -> list[Recommendation]:
    """Rank active candidates with reasons; never require a network or ML model."""
    if limit < 0:
        raise ValueError("limit cannot be negative")
    signals = {item.game_slug: item for item in history}
    results: list[Recommendation] = []
    for candidate in candidates:
        if not candidate.is_active:
            continue
        signal = signals.get(candidate.slug)
        reasons: list[str] = []
        score = 0.25
        similarity = _tag_similarity(candidate.tags, preferred_tags)
        if similarity:
            score += similarity * 0.3
            reasons.append("matches your preferred topics")
        if signal is None:
            score += 0.2
            reasons.append("a fresh game to explore")
        else:
            if signal.plays:
                score += min(0.2, log1p(signal.plays) / 20)
            if signal.average_accuracy >= 0.8:
                score += 0.08
                reasons.append("builds on a skill you perform well")
            elif signal.average_accuracy and signal.average_accuracy < 0.45:
                score += 0.12
                reasons.append("offers practice in a challenging area")
            if signal.last_played_days is not None and signal.last_played_days >= 7:
                score += 0.1
                reasons.append("revisits a game you have not played recently")
            if candidate.difficulty == signal.preferred_difficulty:
                score += 0.08
                reasons.append("matches your usual difficulty")
        if available_minutes is not None:
            if candidate.estimated_minutes <= max(0, available_minutes):
                score += 0.08
                reasons.append("fits your available time")
            else:
                score -= 0.2
        if candidate.is_new:
            score += 0.03
        if not reasons:
            reasons.append("a balanced choice for your next round")
        results.append(Recommendation(candidate.slug, round(_clamp(score), 4), tuple(reasons)))
    return sorted(results, key=lambda item: (-item.score, item.slug))[:limit]


def summarize_player_level(signals: Iterable[GameSignal]) -> dict:
    items = list(signals)
    plays = sum(max(0, item.plays) for item in items)
    wins = sum(max(0, item.wins) for item in items)
    accuracy_values = [item.average_accuracy for item in items if item.average_accuracy > 0]
    return {
        "games_tried": len(items),
        "total_plays": plays,
        "total_wins": wins,
        "win_rate": round(wins / plays, 4) if plays else 0.0,
        "average_accuracy": round(sum(accuracy_values) / len(accuracy_values), 4) if accuracy_values else 0.0,
        "suggested_label": "Explorer" if plays < 10 else "Regular" if plays < 50 else "Wordsmith",
    }
