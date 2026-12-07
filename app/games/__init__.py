"""Game engines package exporting the registry and all 8 playable engines."""

from app.games.anagram import AnagramMasterEngine
from app.games.base import BaseGameEngine, GameMetadata
from app.games.crossword import CrosswordEngine
from app.games.registry import ENGINES, get_engine, sync_games_to_db
from app.games.spelling import SpellingChallengeEngine
from app.games.vocab_quiz import VocabularyQuizEngine
from app.games.word_connect import WordConnectEngine
from app.games.word_scramble import WordScrambleEngine
from app.games.word_search import WordSearchEngine
from app.games.wordle import WordleEngine

__all__ = [
    "BaseGameEngine",
    "GameMetadata",
    "ENGINES",
    "get_engine",
    "sync_games_to_db",
    "WordleEngine",
    "WordSearchEngine",
    "WordConnectEngine",
    "AnagramMasterEngine",
    "CrosswordEngine",
    "SpellingChallengeEngine",
    "WordScrambleEngine",
    "VocabularyQuizEngine",
]
