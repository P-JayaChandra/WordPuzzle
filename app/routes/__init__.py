"""Main web blueprints package."""

from app.routes.achievements import achievements_bp
from app.routes.dictionary import dictionary_bp
from app.routes.duel import duel_bp
from app.routes.games import games_bp
from app.routes.leaderboard import leaderboard_bp
from app.routes.main import main_bp
from app.routes.notifications import notifications_bp
from app.routes.profile import profile_bp
from app.routes.puzzle_lab import puzzle_lab_bp
from app.routes.quests import quests_bp
from app.routes.studio import studio_bp
from app.routes.social import social_bp
from app.routes.study import study_bp
from app.routes.tools import tools_bp
from app.routes.tournaments import tournaments_bp

__all__ = [
    "main_bp",
    "games_bp",
    "leaderboard_bp",
    "achievements_bp",
    "profile_bp",
    "puzzle_lab_bp",
    "dictionary_bp",
    "study_bp",
    "studio_bp",
    "tournaments_bp",
    "quests_bp",
    "duel_bp",
    "notifications_bp",
    "tools_bp",
    "social_bp",
]
