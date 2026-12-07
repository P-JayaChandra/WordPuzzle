"""Privacy-conscious cohort, funnel, and engagement calculations."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from typing import Iterable, Mapping


@dataclass(frozen=True)
class Activity:
    user_id: str
    occurred_on: date
    event_name: str


def _as_date(value: date | datetime | str) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(value)


def cohort_retention(signups: Mapping[str, date | str],
                     activities: Iterable[Activity], periods: int = 8) -> list[dict]:
    """Return weekly signup cohorts and retained-user ratios for subsequent weeks."""
    if periods < 1 or periods > 52:
        raise ValueError("periods must be between 1 and 52")
    cohorts: dict[date, set[str]] = defaultdict(set)
    for user_id, joined in signups.items():
        day = _as_date(joined)
        monday = day.fromordinal(day.toordinal() - day.weekday())
        cohorts[monday].add(str(user_id))
    active: dict[tuple[str, int], set[str]] = defaultdict(set)
    for event in activities:
        week = _as_date(event.occurred_on)
        cohort = next((start for start in cohorts if event.user_id in cohorts[start]), None)
        if cohort is None:
            continue
        age = (week - cohort).days // 7
        if 0 <= age < periods:
            active[(cohort.isoformat(), age)].add(event.user_id)
    rows = []
    for cohort, users in sorted(cohorts.items()):
        cells = []
        for age in range(periods):
            retained = len(active[(cohort.isoformat(), age)])
            cells.append({"week": age, "users": retained,
                          "rate": round(retained / len(users), 4) if users else 0.0})
        rows.append({"cohort": cohort.isoformat(), "size": len(users), "retention": cells})
    return rows


def conversion_funnel(events: Iterable[Mapping], stages: Iterable[str]) -> list[dict]:
    """Count unique users reaching each funnel stage in the declared order."""
    stage_names = list(stages)
    if len(set(stage_names)) != len(stage_names):
        raise ValueError("funnel stages must be unique")
    reached: dict[str, set[str]] = {stage: set() for stage in stage_names}
    for event in events:
        stage = event.get("event")
        if stage in reached and event.get("user_id") is not None:
            reached[stage].add(str(event["user_id"]))
    result = []
    previous = None
    for stage in stage_names:
        count = len(reached[stage])
        result.append({
            "stage": stage,
            "users": count,
            "conversion_from_previous": round(count / previous, 4) if previous else None,
        })
        previous = count
    return result


def engagement_segments(metrics: Iterable[Mapping]) -> dict[str, list[str]]:
    """Group accounts into clear, mutually exclusive activity segments."""
    segments = {"new": [], "casual": [], "regular": [], "power": [], "inactive": []}
    for item in metrics:
        user_id = str(item.get("user_id", ""))
        plays = max(0, int(item.get("plays", 0)))
        days = item.get("days_since_active")
        if days is None or int(days) > 30:
            bucket = "inactive"
        elif plays == 0:
            bucket = "new"
        elif plays < 5:
            bucket = "casual"
        elif plays < 25:
            bucket = "regular"
        else:
            bucket = "power"
        segments[bucket].append(user_id)
    return segments


def event_frequency(events: Iterable[Activity]) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for event in events:
        counts[event.event_name] += 1
    return dict(sorted(counts.items()))
