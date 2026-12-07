"""Deterministic daily puzzle-pack manifest and completion tracker."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Iterable

from .common import daily_seed, stable_rng, unique_words
from .word_ladder import WordLadderSolver
from .anagram_chain import AnagramIndex


@dataclass(frozen=True)
class DailyChallenge:
    challenge_id: str
    game_type: str
    title: str
    difficulty: str
    payload: dict[str, object]
    base_points: int


@dataclass
class DailyPack:
    pack_date: str
    challenges: list[DailyChallenge]
    completed: set[str] = field(default_factory=set)
    points: int = 0

    @property
    def total(self) -> int:
        return len(self.challenges)

    @property
    def completion_percent(self) -> float:
        return round(100 * len(self.completed) / self.total, 1) if self.total else 0.0

    def complete(self, challenge_id: str, *, score: int) -> bool:
        if challenge_id in self.completed:
            return False
        if challenge_id not in {challenge.challenge_id for challenge in self.challenges}:
            raise KeyError("Challenge does not belong to this daily pack.")
        self.completed.add(challenge_id)
        self.points += max(0, int(score))
        return True

    def to_dict(self) -> dict[str, object]:
        return {"date": self.pack_date,
                "challenges": [{"id": c.challenge_id, "game_type": c.game_type,
                                "title": c.title, "difficulty": c.difficulty,
                                "payload": c.payload, "base_points": c.base_points}
                               for c in self.challenges],
                "completed": sorted(self.completed), "points": self.points,
                "completion_percent": self.completion_percent}


class DailyPackFactory:
    """Build stable daily challenges from a local dictionary."""
    @staticmethod
    def create(words: Iterable[str], *, day: date | None = None) -> DailyPack:
        vocabulary = unique_words(words, min_length=3)
        if len(vocabulary) < 20:
            raise ValueError("At least 20 unique words are required for a daily pack.")
        current_day = day or date.today()
        seed = current_day.isoformat()
        rng = daily_seed("wordverse-daily-pack", current_day)
        ladder_solver = WordLadderSolver(vocabulary)
        ladder = ladder_solver.make_ladder(min_moves=1, max_moves=4, rng=rng)
        if ladder is None:
            # A daily pack can still be built from a small/disconnected corpus.
            ladder_payload: dict[str, object] = {"available": False}
        else:
            ladder_payload = {"available": True, "start": ladder.start, "goal": ladder.goal,
                              "optimal_moves": ladder.moves}
        groups = AnagramIndex(vocabulary).groups(minimum_size=2)
        rng.shuffle(groups)
        anagram_payload: dict[str, object] = {"available": False}
        if groups:
            group = groups[0]
            anagram_payload = {"available": True, "letters": "".join(sorted(group.words[0])),
                               "answer_count": len(group.words)}
        length_buckets: dict[int, list[str]] = {}
        for word in vocabulary:
            length_buckets.setdefault(len(word), []).append(word)
        chosen_length = sorted(length_buckets)[rng.randrange(len(length_buckets))]
        rack_word = rng.choice(length_buckets[chosen_length])
        challenges = [
            DailyChallenge(f"{seed}-pattern", "pattern_hunt", "Pattern Detective", "intermediate",
                           {"word_length": len(rack_word), "unique_letters": len(set(rack_word))}, 100),
            DailyChallenge(f"{seed}-ladder", "word_ladder", "Letter Steps", "advanced",
                           ladder_payload, 150),
            DailyChallenge(f"{seed}-anagram", "anagram_chain", "Anagram Vault", "intermediate",
                           anagram_payload, 125),
            DailyChallenge(f"{seed}-rack", "letter_rack", "Rack Master", "beginner",
                           {"rack": "".join(sorted(set(rack_word)))}, 100),
        ]
        return DailyPack(seed, challenges)
