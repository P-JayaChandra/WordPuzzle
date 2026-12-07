"""Export all SQLAlchemy models for metadata registration."""

from app.models.admin import AdminLog, Announcement
from app.models.arcade_plus import ArcadePlusRound
from app.models.community import (
    CustomPuzzle, StudyCard, Tournament, TournamentEntry, WordClub,
    WordClubMember, WordClubPost, SocialActivity,
)
from app.models.engagement import LocalDuel, QuestDefinition, UserNotification, UserQuestProgress
from app.models.game import Game, GameScore, GameSession, GameStatistic
from app.models.progression import (
    Achievement,
    DailyChallenge,
    Leaderboard,
    UserAchievement,
    UserStreak,
)
from app.models.user import Friendship, LoginAttempt, User, UserProfile, UserSetting
from app.models.word import Word, WordCategory

__all__ = [
    "User",
    "UserProfile",
    "UserSetting",
    "Friendship",
    "LoginAttempt",
    "WordCategory",
    "Word",
    "Game",
    "GameSession",
    "GameScore",
    "GameStatistic",
    "Achievement",
    "UserAchievement",
    "DailyChallenge",
    "UserStreak",
    "Leaderboard",
    "Announcement",
    "AdminLog",
    "StudyCard",
    "CustomPuzzle",
    "Tournament",
    "TournamentEntry",
    "QuestDefinition",
    "UserQuestProgress",
    "LocalDuel",
    "UserNotification",
    "ArcadePlusRound",
    "WordClub",
    "WordClubMember",
    "WordClubPost",
    "SocialActivity",
]
