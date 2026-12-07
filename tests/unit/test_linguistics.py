"""Unit tests for WordTrie, Levenshtein fuzzy search, Soundex, and Wordle opener ranker."""

from __future__ import annotations

from app.word_engine.linguistics import (
    WordTrie,
    fuzzy_suggest,
    levenshtein_distance,
    rank_wordle_openers,
    soundex,
)


def test_word_trie_prefix_and_pattern():
    trie = WordTrie(["SPARK", "SPARE", "SPACE", "STONE", "STAR"])
    assert trie.size == 5
    assert trie.contains("SPARK") is True
    assert trie.contains("SPLASH") is False
    assert trie.starts_with("SPA") == ["SPACE", "SPARE", "SPARK"]
    assert trie.match_pattern("S?A?K") == ["SPARK"]
    assert trie.match_pattern("S?AR?") == ["SPARE", "SPARK"]


def test_levenshtein_and_fuzzy_suggest():
    assert levenshtein_distance("SPARK", "SPARK") == 0
    assert levenshtein_distance("SPARK", "SPARE") == 1
    assert levenshtein_distance("CAT", "DOG") == 3

    suggestions = fuzzy_suggest("SPRAK", ["SPARK", "STONE", "SPARE", "QUIZ"], max_distance=2)
    words = [w for w, _ in suggestions]
    assert "SPARK" in words


def test_soundex_and_wordle_opener_ranker():
    assert soundex("Robert") == soundex("Rupert")
    assert soundex("Ashcraft") == "A261"

    ranked = rank_wordle_openers(["CRANE", "SLATE", "TRACE", "AAAAA", "SPARK"], top_n=3)
    assert len(ranked) == 3
    assert ranked[0]["unique_letters"] == 5
    assert ranked[0]["word"] != "AAAAA"
