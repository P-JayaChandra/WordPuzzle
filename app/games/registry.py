"""Central registry and SQLite synchronization for all eight WordVerse game engines."""

from __future__ import annotations

from app.extensions import db
from app.games.anagram import AnagramMasterEngine
from app.games.base import BaseGameEngine
from app.games.crossword import CrosswordEngine
from app.games.spelling import SpellingChallengeEngine
from app.games.vocab_quiz import VocabularyQuizEngine
from app.games.word_connect import WordConnectEngine
from app.games.word_scramble import WordScrambleEngine
from app.games.word_search import WordSearchEngine
from app.games.wordle import WordleEngine
from app.models import Game

ENGINES: dict[str, BaseGameEngine] = {
    "wordle": WordleEngine(),
    "word_search": WordSearchEngine(),
    "word_connect": WordConnectEngine(),
    "anagram": AnagramMasterEngine(),
    "crossword": CrosswordEngine(),
    "spelling": SpellingChallengeEngine(),
    "word_scramble": WordScrambleEngine(),
    "vocab_quiz": VocabularyQuizEngine(),
}


def get_engine(slug: str) -> BaseGameEngine | None:
    """Look up a game engine instance by slug."""
    return ENGINES.get((slug or "").strip().lower())


def sync_games_to_db() -> int:
    """Ensure all 8 game catalog entries exist and stay updated in SQLite."""
    created = 0
    for engine in ENGINES.values():
        meta = engine.metadata
        game = Game.query.filter_by(slug=meta.slug).first()
        if game is None:
            game = Game(
                slug=meta.slug,
                name=meta.name,
                tagline=meta.tagline,
                description=meta.description,
                instructions=meta.instructions,
                icon=meta.icon,
                accent_color=meta.accent_color,
                base_xp=meta.base_xp,
                supports_daily=True,
                is_active=True,
                sort_order=meta.sort_order,
            )
            db.session.add(game)
            created += 1
        else:
            game.name = meta.name
            game.tagline = meta.tagline
            game.description = meta.description
            game.instructions = meta.instructions
            game.icon = meta.icon
            game.accent_color = meta.accent_color
            game.base_xp = meta.base_xp
            game.sort_order = meta.sort_order
    db.session.commit()
    return created
