"""Offline advanced arcade games for WordVerse.

The package deliberately contains no network clients or external service calls.
"""
from app.advanced_games.engine import (
    GAME_CATALOG,
    ArcadeEngine,
    ArcadeError,
    create_round,
    evaluate_answer,
    make_hint,
    score_round,
)

__all__ = [
    "GAME_CATALOG", "ArcadeEngine", "ArcadeError", "create_round",
    "evaluate_answer", "make_hint", "score_round",
]
