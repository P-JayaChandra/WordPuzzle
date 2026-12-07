"""Pure aggregation helpers for player and game-mode statistics."""
from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass
from statistics import mean, median
from typing import Iterable, Mapping, Any

@dataclass(frozen=True)
class RoundRecord:
    player_id: str
    game_id: str
    score: int
    correct: int
    attempted: int
    duration_seconds: float
    completed: bool
    difficulty: int = 1

    @property
    def accuracy(self) -> float:
        return self.correct / self.attempted if self.attempted else 0.0

def summarize_rounds(records: Iterable[RoundRecord]) -> dict[str, Any]:
    rows = list(records)
    if not rows:
        return {"rounds": 0, "players": 0, "wins": 0, "average_score": 0.0, "median_duration": 0.0, "accuracy": 0.0, "games": {}}
    games: dict[str, list[RoundRecord]] = defaultdict(list)
    for row in rows:
        games[row.game_id].append(row)
    game_summary = {}
    for game_id, group in games.items():
        game_summary[game_id] = {
            "rounds": len(group),
            "wins": sum(item.completed for item in group),
            "average_score": round(mean(item.score for item in group), 2),
            "accuracy": round(mean(item.accuracy for item in group) * 100, 2),
        }
    attempts = sum(item.attempted for item in rows)
    correct = sum(item.correct for item in rows)
    return {
        "rounds": len(rows),
        "players": len({item.player_id for item in rows}),
        "wins": sum(item.completed for item in rows),
        "average_score": round(mean(item.score for item in rows), 2),
        "median_duration": round(median(item.duration_seconds for item in rows), 2),
        "accuracy": round(correct * 100 / attempts, 2) if attempts else 0.0,
        "games": game_summary,
    }

def score_histogram(scores: Iterable[int], bucket_size: int = 100) -> dict[str, int]:
    if bucket_size <= 0:
        raise ValueError("bucket_size must be positive")
    counts = Counter()
    for score in scores:
        floor = (int(score) // bucket_size) * bucket_size
        counts[f"{floor}-{floor + bucket_size - 1}"] += 1
    return dict(sorted(counts.items(), key=lambda item: int(item[0].split("-")[0])))

def player_streaks(days_by_player: Mapping[str, Iterable[str]]) -> dict[str, int]:
    result = {}
    for player, values in days_by_player.items():
        dates = sorted(set(values))
        longest = current = 0
        previous = None
        from datetime import date
        for raw in dates:
            day = date.fromisoformat(raw)
            if previous is not None and (day - previous).days == 1:
                current += 1
            else:
                current = 1
            longest = max(longest, current)
            previous = day
        result[player] = longest
    return result
