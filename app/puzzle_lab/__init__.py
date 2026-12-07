"""Offline puzzle-generation and analysis toolkit for WordVerse."""
from .anagram_chain import AnagramChainGame, AnagramIndex, AnagramGroup
from .common import PuzzleResult, daily_seed, hamming_distance, normalize_word, stable_rng
from .cryptogram import Cryptogram, CryptogramFactory, CryptogramGame, decode, encode
from .daily_pack import DailyChallenge, DailyPack, DailyPackFactory
from .pangram import PangramFactory, PangramGame, PangramPuzzle
from .word_ladder import Ladder, WordLadderGame, WordLadderSolver
from .word_patterns import (
    WordProfile, clue_candidates, find_palindromes, find_pangrams,
    letter_frequency, profile_word, rack_matches, repetition_pattern,
    words_by_letter_count, words_with_pattern,
)

__all__ = [
    "AnagramChainGame", "AnagramIndex", "AnagramGroup", "PuzzleResult",
    "daily_seed", "hamming_distance", "normalize_word", "stable_rng",
    "Cryptogram", "CryptogramFactory", "CryptogramGame", "decode", "encode",
    "DailyChallenge", "DailyPack", "DailyPackFactory", "PangramFactory",
    "PangramGame", "PangramPuzzle", "Ladder", "WordLadderGame",
    "WordLadderSolver", "WordProfile", "clue_candidates", "find_palindromes",
    "find_pangrams", "letter_frequency", "profile_word", "rack_matches",
    "repetition_pattern", "words_by_letter_count", "words_with_pattern",
]
