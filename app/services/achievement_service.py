"""Achievement catalog synchronization and badge unlocking service."""

from __future__ import annotations

import json
from pathlib import Path

from app.extensions import db
from app.models import Achievement, GameScore, User, UserAchievement


class AchievementService:
    """Evaluates player milestones and awards achievement badges + bonus XP."""

    @staticmethod
    def sync_from_json(data_path: Path) -> int:
        """Ensure default achievements exist in SQLite."""
        if not data_path.exists():
            return 0
        entries = json.loads(data_path.read_text(encoding="utf-8"))
        created = 0
        for item in entries:
            existing = Achievement.query.filter_by(code=item["code"]).first()
            if existing is None:
                ach = Achievement(
                    code=item["code"],
                    name=item["name"],
                    description=item["description"],
                    category=item.get("category", "general"),
                    icon=item.get("icon", "bi-trophy-fill"),
                    tier=item.get("tier", "bronze"),
                    xp_reward=int(item.get("xp_reward", 100)),
                    criteria_type=item["criteria_type"],
                    criteria_value=int(item.get("criteria_value", 1)),
                    is_active=True,
                )
                db.session.add(ach)
                created += 1
        db.session.commit()
        return created

    @staticmethod
    def evaluate_user(user: User) -> list[Achievement]:
        """Check all active achievements and unlock newly satisfied badges."""
        profile = user.profile
        streak = user.streak
        if profile is None:
            return []

        already_unlocked = {
            ua.achievement_id
            for ua in UserAchievement.query.filter_by(user_id=user.id).all()
        }

        distinct_games = (
            db.session.query(db.func.count(db.func.distinct(GameScore.game_id)))
            .filter(GameScore.user_id == user.id)
            .scalar()
            or 0
        )
        daily_wins = (
            GameScore.query.filter_by(user_id=user.id, mode="daily", won=True).count()
        )
        expert_wins = (
            GameScore.query.filter_by(user_id=user.id, difficulty="expert", won=True).count()
        )
        no_hint_wins = (
            GameScore.query.filter_by(user_id=user.id, won=True, hints_used=0).count()
        )

        metrics: dict[str, int] = {
            "total_victories": profile.total_victories,
            "total_games_played": profile.total_games_played,
            "xp": profile.xp,
            "best_single_score": profile.best_single_score,
            "longest_streak": streak.longest_daily_streak if streak else 0,
            "distinct_games_played": int(distinct_games),
            "daily_wins": int(daily_wins),
            "expert_wins": int(expert_wins),
            "no_hint_wins": int(no_hint_wins),
        }

        newly_unlocked: list[Achievement] = []
        active_achievements = Achievement.query.filter_by(is_active=True).all()
        for ach in active_achievements:
            if ach.id in already_unlocked:
                continue
            current_val = metrics.get(ach.criteria_type, 0)
            if current_val >= ach.criteria_value:
                db.session.add(UserAchievement(user_id=user.id, achievement_id=ach.id))
                profile.xp += ach.xp_reward
                newly_unlocked.append(ach)

        if newly_unlocked:
            from app.services.xp_service import XPService

            profile.level = XPService.level_for_xp(profile.xp)
            profile.rank_title = XPService.rank_title_for_level(profile.level)
            db.session.commit()

        return newly_unlocked
