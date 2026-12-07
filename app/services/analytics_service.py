"""Platform-wide and per-user analytics aggregation service."""

from __future__ import annotations

import datetime as dt
from typing import Any

from app.extensions import db
from app.models import (
    Achievement,
    Announcement,
    Game,
    GameScore,
    GameSession,
    GameStatistic,
    User,
    UserAchievement,
    UserProfile,
    Word,
    WordCategory,
)
from app.models.user import utcnow


class AnalyticsService:
    """Provides platform analytics, player dashboards, and game completion recording."""

    @staticmethod
    def record_game_completion(
        user: User,
        game: Game,
        session_obj: GameSession,
        won: bool,
        score: int,
        accuracy: float,
        hints_used: int,
        duration_seconds: int,
    ) -> dict[str, Any]:
        """Atomically record GameScore, update UserProfile, GameStatistic, Streaks, and Achievements."""
        from app.services.achievement_service import AchievementService
        from app.services.streak_service import StreakService
        from app.services.xp_service import XPService

        profile = user.profile
        if profile is None:
            profile = UserProfile(user_id=user.id, display_name=user.username)
            db.session.add(profile)
            db.session.flush()

        streak = StreakService.record_activity(user.id, won=won)
        xp_earned = XPService.calculate_xp_reward(
            base_xp=game.base_xp,
            score=score,
            won=won,
            difficulty=session_obj.difficulty,
            mode=session_obj.mode,
            hints_used=hints_used,
            streak_count=streak.current_daily_streak if streak else 0,
        )

        # Update session
        session_obj.status = "won" if won else "lost"
        session_obj.hints_used = hints_used
        session_obj.elapsed_seconds = max(0, int(duration_seconds))
        session_obj.completed_at = utcnow()

        # Insert GameScore
        game_score = GameScore(
            user_id=user.id,
            game_id=game.id,
            session_id=session_obj.id,
            difficulty=session_obj.difficulty,
            mode=session_obj.mode,
            score=max(0, int(score)),
            xp_earned=xp_earned,
            won=won,
            accuracy=round(max(0.0, min(100.0, float(accuracy))), 1),
            duration_seconds=max(0, int(duration_seconds)),
            hints_used=max(0, int(hints_used)),
            streak_count=streak.current_daily_streak if streak else 0,
        )
        db.session.add(game_score)

        # Update UserProfile aggregates
        old_level = profile.level
        profile.xp += xp_earned
        profile.level = XPService.level_for_xp(profile.xp)
        profile.rank_title = XPService.rank_title_for_level(profile.level)
        profile.total_games_played += 1
        if won:
            profile.total_victories += 1
        profile.total_score += max(0, int(score))
        profile.total_hints_used += max(0, int(hints_used))
        if won:
            profile.total_words_solved += 1
        profile.best_single_score = max(profile.best_single_score, int(score))

        # Update per-game statistics
        stat = GameStatistic.query.filter_by(user_id=user.id, game_id=game.id).first()
        if stat is None:
            stat = GameStatistic(user_id=user.id, game_id=game.id)
            db.session.add(stat)
            db.session.flush()

        prev_games = stat.games_played
        stat.games_played += 1
        if won:
            stat.games_won += 1
            stat.current_win_streak += 1
            stat.best_win_streak = max(stat.best_win_streak, stat.current_win_streak)
            if stat.fastest_win_seconds is None or duration_seconds < stat.fastest_win_seconds:
                stat.fastest_win_seconds = max(1, int(duration_seconds))
        else:
            stat.current_win_streak = 0

        stat.best_score = max(stat.best_score, int(score))
        stat.total_score += max(0, int(score))
        stat.average_accuracy = round(
            ((stat.average_accuracy * prev_games) + game_score.accuracy) / stat.games_played,
            1,
        )
        stat.last_played_at = utcnow()
        db.session.commit()

        unlocked = AchievementService.evaluate_user(user)
        from app.services.notification_service import NotificationService
        from app.services.quest_service import QuestService

        QuestService.record_event(user.id, "game_played", game.slug)
        if won:
            QuestService.record_event(user.id, "game_won", game.slug)
            if hints_used == 0:
                QuestService.record_event(user.id, "no_hint_win", game.slug)
        if profile.level > old_level:
            NotificationService.push(
                user.id,
                f"Reached Level {profile.level}!",
                f"You advanced to {profile.rank_title}.",
                category="level_up",
            )
        for ach in unlocked:
            NotificationService.push(
                user.id,
                f"Badge Unlocked: {ach.name}",
                f"+{ach.xp_reward} XP — {ach.description}",
                category="achievement",
            )

        progress = XPService.get_progress(profile.xp)
        return {
            "score": game_score.score,
            "xp_earned": xp_earned,
            "won": won,
            "accuracy": game_score.accuracy,
            "duration_seconds": game_score.duration_seconds,
            "leveled_up": profile.level > old_level,
            "new_level": profile.level,
            "rank_title": profile.rank_title,
            "xp_progress": progress,
            "current_streak": streak.current_daily_streak if streak else 0,
            "unlocked_achievements": [
                {"code": a.code, "name": a.name, "tier": a.tier, "xp_reward": a.xp_reward, "icon": a.icon}
                for a in unlocked
            ],
        }

    @staticmethod
    def get_user_dashboard_data(user: User) -> dict[str, Any]:
        """Gather summary metrics, recent games, daily challenge, and previews for dashboard."""
        from app.services.leaderboard_service import LeaderboardService
        from app.services.streak_service import StreakService
        from app.services.xp_service import XPService

        profile = user.profile
        streak = user.streak
        xp_progress = XPService.get_progress(profile.xp if profile else 0)

        recent_scores = (
            GameScore.query.filter_by(user_id=user.id)
            .order_by(GameScore.created_at.desc())
            .limit(8)
            .all()
        )
        paused_sessions = (
            GameSession.query.filter(
                GameSession.user_id == user.id,
                GameSession.status.in_(["active", "paused"]),
            )
            .order_by(GameSession.started_at.desc())
            .limit(5)
            .all()
        )
        avg_acc = (
            db.session.query(db.func.avg(GameScore.accuracy))
            .filter(GameScore.user_id == user.id)
            .scalar()
        )
        unlocked_rows = (
            db.session.query(UserAchievement, Achievement)
            .join(Achievement, Achievement.id == UserAchievement.achievement_id)
            .filter(UserAchievement.user_id == user.id)
            .order_by(UserAchievement.unlocked_at.desc())
            .limit(6)
            .all()
        )
        games = Game.query.filter_by(is_active=True).order_by(Game.sort_order.asc()).all()
        daily_game = next((g for g in games if g.slug == "wordle"), games[0] if games else None)
        daily_challenge = (
            StreakService.get_or_create_challenge(daily_game, "daily")
            if daily_game
            else None
        )
        announcements = (
            Announcement.query.filter(
                Announcement.is_active.is_(True),
                db.or_(Announcement.expires_at.is_(None), Announcement.expires_at >= utcnow()),
            )
            .order_by(Announcement.created_at.desc())
            .limit(3)
            .all()
        )
        top_players = LeaderboardService.query_rankings(period="global", metric="xp", limit=5)

        return {
            "xp_progress": xp_progress,
            "accuracy_pct": round(float(avg_acc), 1) if avg_acc is not None else 0.0,
            "current_streak": streak.current_daily_streak if streak else 0,
            "longest_streak": streak.longest_daily_streak if streak else 0,
            "recent_scores": recent_scores,
            "paused_sessions": paused_sessions,
            "unlocked_achievements": unlocked_rows,
            "games": games,
            "daily_challenge": daily_challenge,
            "daily_game": daily_game,
            "announcements": announcements,
            "leaderboard_preview": top_players,
        }

    @staticmethod
    def get_platform_overview() -> dict[str, Any]:
        """Compute platform-wide KPIs and per-game analytics for the Admin Dashboard."""
        seven_days_ago = utcnow() - dt.timedelta(days=7)
        total_users = User.query.filter_by(is_guest=False).count()
        total_guests = User.query.filter_by(is_guest=True).count()
        total_words = Word.query.filter_by(is_active=True).count()
        total_categories = WordCategory.query.count()
        total_games_played = GameScore.query.count()
        total_wins = GameScore.query.filter_by(won=True).count()
        recent_rounds = GameScore.query.filter(GameScore.created_at >= seven_days_ago).count()
        active_announcements = Announcement.query.filter_by(is_active=True).count()

        per_game = (
            db.session.query(
                Game.name,
                Game.slug,
                db.func.count(GameScore.id).label("plays"),
                db.func.coalesce(
                    db.func.sum(db.case((GameScore.won.is_(True), 1), else_=0)), 0
                ).label("wins"),
                db.func.coalesce(db.func.avg(GameScore.score), 0.0).label("avg_score"),
                db.func.coalesce(db.func.avg(GameScore.duration_seconds), 0.0).label("avg_time"),
            )
            .outerjoin(GameScore, GameScore.game_id == Game.id)
            .group_by(Game.id)
            .order_by(Game.sort_order.asc())
            .all()
        )

        difficulty_breakdown = (
            db.session.query(
                GameScore.difficulty,
                db.func.count(GameScore.id).label("count"),
                db.func.coalesce(db.func.avg(GameScore.score), 0.0).label("avg_score"),
            )
            .group_by(GameScore.difficulty)
            .all()
        )

        return {
            "total_users": total_users,
            "total_guests": total_guests,
            "total_words": total_words,
            "total_categories": total_categories,
            "total_games_played": total_games_played,
            "total_wins": total_wins,
            "global_win_rate": round((total_wins / total_games_played) * 100.0, 1)
            if total_games_played > 0
            else 0.0,
            "recent_rounds_7d": recent_rounds,
            "active_announcements": active_announcements,
            "per_game": per_game,
            "difficulty_breakdown": difficulty_breakdown,
        }
