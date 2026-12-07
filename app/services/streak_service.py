"""Daily/weekly challenge seeding and streak persistence service."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import random

from app.extensions import db
from app.models import DailyChallenge, Game, UserStreak
from app.models.user import utcnow
from app.word_engine import WordGenerator


class StreakService:
    """Manages daily/weekly streaks and deterministic daily/weekly challenges."""

    @staticmethod
    def today_utc() -> dt.date:
        return utcnow().date()

    @staticmethod
    def week_key(day: dt.date) -> str:
        iso_year, iso_week, _ = day.isocalendar()
        return f"{iso_year}-W{iso_week:02d}"

    @staticmethod
    def deterministic_rng(slug: str, day: dt.date, challenge_type: str = "daily") -> random.Random:
        """Create a deterministic PRNG seeded by date/week and game slug."""
        key = day.isoformat() if challenge_type == "daily" else StreakService.week_key(day)
        digest = hashlib.sha256(f"wordverse:{challenge_type}:{slug}:{key}".encode("utf-8")).hexdigest()
        return random.Random(int(digest[:16], 16))

    @classmethod
    def get_or_create_challenge(
        cls,
        game: Game,
        challenge_type: str = "daily",
        target_date: dt.date | None = None,
    ) -> DailyChallenge:
        """Fetch or deterministically generate today's DailyChallenge / WeeklyChallenge slot."""
        day = target_date or cls.today_utc()
        if challenge_type == "weekly":
            # Anchor weekly challenge to the Monday of the ISO week
            day = day - dt.timedelta(days=day.weekday())

        existing = DailyChallenge.query.filter_by(
            challenge_date=day,
            challenge_type=challenge_type,
            game_id=game.id,
        ).first()
        if existing is not None:
            return existing

        rng = cls.deterministic_rng(game.slug, day, challenge_type)
        difficulty = "intermediate" if challenge_type == "daily" else "advanced"
        bonus_xp = 75 if challenge_type == "daily" else 150

        # Pick deterministic seed word(s) tailored to game type
        if game.slug == "wordle":
            picked = WordGenerator.pick_words(
                count=1, difficulty=difficulty, min_length=5, max_length=5, wordle_only=True, rng=rng
            )
        elif game.slug in {"word_search", "crossword"}:
            picked = WordGenerator.pick_words(
                count=8, difficulty=difficulty, min_length=4, max_length=9, rng=rng
            )
        else:
            picked = WordGenerator.pick_words(
                count=6, difficulty=difficulty, min_length=4, max_length=10, rng=rng
            )

        payload = {
            "seed": rng.randint(100000, 99999999),
            "words": [w.text for w in picked],
        }
        challenge = DailyChallenge(
            challenge_date=day,
            challenge_type=challenge_type,
            game_id=game.id,
            difficulty=difficulty,
            seed_payload_json=json.dumps(payload),
            bonus_xp=bonus_xp,
        )
        db.session.add(challenge)
        db.session.commit()
        return challenge

    @classmethod
    def record_activity(cls, user_id: int, won: bool) -> UserStreak:
        """Update user's daily and weekly streak counters on game completion."""
        streak = UserStreak.query.filter_by(user_id=user_id).first()
        if streak is None:
            streak = UserStreak(user_id=user_id)
            db.session.add(streak)
            db.session.flush()

        if not won:
            return streak

        today = cls.today_utc()
        last = streak.last_activity_date
        if last is None:
            streak.current_daily_streak = 1
        elif last == today:
            pass
        elif last == today - dt.timedelta(days=1):
            streak.current_daily_streak += 1
        else:
            streak.current_daily_streak = 1

        streak.longest_daily_streak = max(
            streak.longest_daily_streak, streak.current_daily_streak
        )
        streak.last_activity_date = today

        current_week = cls.week_key(today)
        prev_week = cls.week_key(today - dt.timedelta(days=7))
        if streak.last_weekly_key is None:
            streak.current_weekly_streak = 1
        elif streak.last_weekly_key == current_week:
            pass
        elif streak.last_weekly_key == prev_week:
            streak.current_weekly_streak += 1
        else:
            streak.current_weekly_streak = 1

        streak.longest_weekly_streak = max(
            streak.longest_weekly_streak, streak.current_weekly_streak
        )
        streak.last_weekly_key = current_week
        db.session.commit()
        return streak
