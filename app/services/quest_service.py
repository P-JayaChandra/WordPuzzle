"""Daily and weekly quests & missions progression service."""

from __future__ import annotations

from typing import Any

from app.extensions import db
from app.models import QuestDefinition, User, UserQuestProgress
from app.services.streak_service import StreakService
from app.services.xp_service import XPService

DEFAULT_QUESTS: tuple[dict[str, Any], ...] = (
    {
        "code": "daily_play_2",
        "title": "Daily Warmup",
        "description": "Complete 2 puzzle rounds in any WordVerse arena today.",
        "cadence": "daily",
        "event_type": "game_played",
        "target_game_slug": None,
        "target_count": 2,
        "xp_reward": 75,
    },
    {
        "code": "daily_win_1",
        "title": "Daily Victory",
        "description": "Win at least 1 puzzle round today.",
        "cadence": "daily",
        "event_type": "game_won",
        "target_game_slug": None,
        "target_count": 1,
        "xp_reward": 90,
    },
    {
        "code": "daily_no_hint",
        "title": "Pure Deduction",
        "description": "Win 1 puzzle today without using any hints.",
        "cadence": "daily",
        "event_type": "no_hint_win",
        "target_game_slug": None,
        "target_count": 1,
        "xp_reward": 110,
    },
    {
        "code": "daily_study_3",
        "title": "Scholar's Flashcards",
        "description": "Review 3 vocabulary flashcards in the Study Studio today.",
        "cadence": "daily",
        "event_type": "study_review",
        "target_game_slug": None,
        "target_count": 3,
        "xp_reward": 80,
    },
    {
        "code": "weekly_wins_5",
        "title": "Weekly Strategist",
        "description": "Achieve 5 victories across any game modes this week.",
        "cadence": "weekly",
        "event_type": "game_won",
        "target_game_slug": None,
        "target_count": 5,
        "xp_reward": 250,
    },
    {
        "code": "weekly_wordle_2",
        "title": "Wordle Regular",
        "description": "Win 2 Wordle Challenge rounds this week.",
        "cadence": "weekly",
        "event_type": "game_won",
        "target_game_slug": "wordle",
        "target_count": 2,
        "xp_reward": 200,
    },
)


class QuestService:
    """Manages quest definitions, event recording, and XP claim rewards."""

    @staticmethod
    def sync_default_quests() -> int:
        created = 0
        for item in DEFAULT_QUESTS:
            if not QuestDefinition.query.filter_by(code=item["code"]).first():
                db.session.add(QuestDefinition(**item))
                created += 1
        if created:
            db.session.commit()
        return created

    @staticmethod
    def period_key_for(cadence: str) -> str:
        today = StreakService.today_utc()
        if cadence == "weekly":
            return StreakService.week_key(today)
        return today.isoformat()

    @classmethod
    def get_user_quests(cls, user_id: int) -> list[dict[str, Any]]:
        cls.sync_default_quests()
        quests = QuestDefinition.query.filter_by(is_active=True).order_by(QuestDefinition.cadence.asc(), QuestDefinition.id.asc()).all()
        rows: list[dict[str, Any]] = []
        for q in quests:
            pkey = cls.period_key_for(q.cadence)
            prog = UserQuestProgress.query.filter_by(
                user_id=user_id, quest_id=q.id, period_key=pkey
            ).first()
            current = prog.progress if prog else 0
            completed = prog.completed if prog else False
            claimed = prog.claimed if prog else False
            pct = min(100, int(round((current / max(1, q.target_count)) * 100)))
            rows.append(
                {
                    "quest": q,
                    "period_key": pkey,
                    "progress": current,
                    "completed": completed,
                    "claimed": claimed,
                    "percent": pct,
                }
            )
        return rows

    @classmethod
    def record_event(
        cls,
        user_id: int,
        event_type: str,
        game_slug: str | None = None,
        amount: int = 1,
    ) -> list[QuestDefinition]:
        cls.sync_default_quests()
        matching = QuestDefinition.query.filter_by(is_active=True, event_type=event_type).all()
        newly_completed: list[QuestDefinition] = []

        for q in matching:
            if q.target_game_slug and q.target_game_slug != game_slug:
                continue
            pkey = cls.period_key_for(q.cadence)
            prog = UserQuestProgress.query.filter_by(
                user_id=user_id, quest_id=q.id, period_key=pkey
            ).first()
            if prog is None:
                prog = UserQuestProgress(user_id=user_id, quest_id=q.id, period_key=pkey, progress=0)
                db.session.add(prog)
                db.session.flush()
            if prog.completed:
                continue
            prog.progress = min(q.target_count, prog.progress + amount)
            if prog.progress >= q.target_count:
                prog.completed = True
                newly_completed.append(q)

        db.session.commit()
        return newly_completed

    @classmethod
    def claim_reward(cls, user: User, quest_id: int) -> tuple[bool, str, int]:
        quest = db.session.get(QuestDefinition, quest_id)
        if quest is None:
            return False, "Quest not found.", 0
        pkey = cls.period_key_for(quest.cadence)
        prog = UserQuestProgress.query.filter_by(
            user_id=user.id, quest_id=quest.id, period_key=pkey
        ).first()
        if prog is None or not prog.completed:
            return False, "Quest is not completed yet.", 0
        if prog.claimed:
            return False, "Quest reward has already been claimed.", 0

        prog.claimed = True
        if user.profile:
            user.profile.xp += quest.xp_reward
            user.profile.level = XPService.level_for_xp(user.profile.xp)
            user.profile.rank_title = XPService.rank_title_for_level(user.profile.level)
        db.session.commit()
        return True, f"Claimed +{quest.xp_reward} XP for '{quest.title}'!", quest.xp_reward
