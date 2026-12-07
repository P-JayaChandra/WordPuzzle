"""Season calendar, tier thresholds and reward-track progression."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date

@dataclass(frozen=True)
class Season:
    season_id: str
    title: str
    starts_on: date
    ends_on: date
    tier_thresholds: tuple[int,...]

    def __post_init__(self) -> None:
        if self.ends_on<self.starts_on:
            raise ValueError("Season end must not precede its start")
        if tuple(sorted(set(self.tier_thresholds)))!=self.tier_thresholds:
            raise ValueError("Tier thresholds must be unique and ascending")
        if any(value<0 for value in self.tier_thresholds):
            raise ValueError("Tier thresholds cannot be negative")

    def active_on(self, day: date) -> bool:
        return self.starts_on<=day<=self.ends_on

    def tier_for(self, points: int) -> int:
        if points<0:
            raise ValueError("points cannot be negative")
        tier=0
        for threshold in self.tier_thresholds:
            if points>=threshold:
                tier+=1
            else:
                break
        return tier

    def points_to_next_tier(self, points: int) -> int:
        for threshold in self.tier_thresholds:
            if points<threshold:
                return threshold-points
        return 0

@dataclass
class SeasonProgress:
    season_id: str
    points: int = 0
    claimed_tiers: set[int] | None = None

    def add_points(self, amount: int) -> int:
        if amount<0:
            raise ValueError("Cannot subtract season points through add_points")
        self.points+=amount
        return self.points

    def claim_tier(self, season: Season, tier: int) -> bool:
        if tier<1 or tier>season.tier_for(self.points):
            return False
        if self.claimed_tiers is None:
            self.claimed_tiers=set()
        if tier in self.claimed_tiers:
            return False
        self.claimed_tiers.add(tier)
        return True
