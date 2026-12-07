"""WordVerse Flask application factory and database bootstrap utilities."""

from __future__ import annotations

import json
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

from app.advanced_games.routes import arcade_plus_bp
from app.expansion import expansion_bp
from app.admin import admin_bp
from app.auth import auth_bp
from app.auth.avatar_catalog import get_avatar
from app.extensions import csrf, db, login_manager
from app.games import sync_games_to_db
from app.models import Announcement, User
from app.routes import (
    achievements_bp,
    dictionary_bp,
    duel_bp,
    games_bp,
    leaderboard_bp,
    main_bp,
    notifications_bp,
    profile_bp,
    social_bp,
    puzzle_lab_bp,
    quests_bp,
    studio_bp,
    study_bp,
    tools_bp,
    tournaments_bp,
)
from app.services import AchievementService, get_i18n_context
from app.services.notification_service import NotificationService
from app.services.quest_service import QuestService
from app.services.tournament_service import TournamentService
from app.utils import (
    difficulty_badge_class,
    format_datetime_short,
    format_duration,
    format_number,
    register_error_handlers,
)
from app.word_engine import OfflineLexicon
from config import configure_logging, get_config

load_dotenv()


def create_app(config_name: str | None = None) -> Flask:
    """Construct and configure a WordVerse Flask application instance."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    cfg_class = get_config(config_name)
    app.config.from_object(cfg_class)

    Path(app.config["INSTANCE_DIR"]).mkdir(parents=True, exist_ok=True)
    configure_logging(app)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id: str) -> User | None:
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    app.register_blueprint(arcade_plus_bp)
    app.register_blueprint(expansion_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(games_bp)
    app.register_blueprint(leaderboard_bp)
    app.register_blueprint(achievements_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(social_bp)
    app.register_blueprint(puzzle_lab_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(dictionary_bp)
    app.register_blueprint(study_bp)
    app.register_blueprint(studio_bp)
    app.register_blueprint(tournaments_bp)
    app.register_blueprint(quests_bp)
    app.register_blueprint(duel_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(tools_bp)

    register_error_handlers(app)

    @app.context_processor
    def inject_globals():
        from flask_login import current_user

        ctx = get_i18n_context()
        unread = (
            NotificationService.unread_count(current_user.id)
            if current_user.is_authenticated
            else 0
        )
        ctx.update(
            {
                "app_name": app.config["APP_NAME"],
                "app_version": app.config["APP_VERSION"],
                "format_duration": format_duration,
                "format_number": format_number,
                "format_datetime_short": format_datetime_short,
                "difficulty_badge_class": difficulty_badge_class,
                "get_avatar": get_avatar,
                "unread_notifications_count": unread,
            }
        )
        return ctx

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.headers.setdefault("X-Permitted-Cross-Domain-Policies", "none")
        return response

    return app


def seed_database(app: Flask, include_demo_users: bool = True) -> dict[str, int]:
    """Create tables and synchronize offline games, achievements, announcements, and lexicon."""
    with app.app_context():
        db.create_all()
        games_created = sync_games_to_db()

        data_dir = Path(app.config["DATA_DIR"])
        lexicon = OfflineLexicon(data_dir / "words_master.json")
        lex_stats = lexicon.sync_to_database()
        ach_created = AchievementService.sync_from_json(data_dir / "achievements.json")
        TournamentService.sync_default_tournaments()
        QuestService.sync_default_quests()

        ann_created = 0
        ann_path = data_dir / "announcements.json"
        if ann_path.exists() and Announcement.query.count() == 0:
            for item in json.loads(ann_path.read_text(encoding="utf-8")):
                db.session.add(
                    Announcement(
                        title=item["title"],
                        message=item["message"],
                        severity=item.get("severity", "info"),
                        is_active=True,
                    )
                )
                ann_created += 1
            db.session.commit()

        users_created = 0
        if include_demo_users:
            from app.auth.security import provision_user_records

            if not User.query.filter_by(username="admin").first():
                provision_user_records(
                    username="admin",
                    email="admin@wordverse.local",
                    password="AdminWordVerse2026!",
                    display_name="WordVerse Admin",
                    role="admin",
                    avatar_key="star_knight",
                    security_q1="What was the name of your first school?",
                    security_a1="wordverse academy",
                    security_q2="What is your favorite word or proverb?",
                    security_a2="lexicon",
                )
                users_created += 1

            if not User.query.filter_by(username="scholar").first():
                provision_user_records(
                    username="scholar",
                    email="scholar@wordverse.local",
                    password="ScholarPlayer2026!",
                    display_name="Aria Scholar",
                    role="player",
                    avatar_key="owl_scholar",
                    security_q1="What was the name of your first school?",
                    security_a1="maple ridge",
                    security_q2="What is the title of your favorite book?",
                    security_a2="odyssey",
                )
                users_created += 1

        return {
            "games_created": games_created,
            "categories_created": lex_stats["categories_created"],
            "words_created": lex_stats["words_created"],
            "achievements_created": ach_created,
            "announcements_created": ann_created,
            "users_created": users_created,
        }
