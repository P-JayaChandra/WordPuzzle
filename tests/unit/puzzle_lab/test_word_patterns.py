from app.puzzle_lab.word_patterns import (
    clue_candidates, find_palindromes, find_pangrams, letter_frequency,
    profile_word, rack_matches, repetition_pattern, words_by_letter_count,
    words_with_pattern,
)

WORDS = ["level", "radar", "rotor", "apple", "plea", "peal", "leap", "pale", "listen"]


def test_profile_and_repetition_pattern():
    profile = profile_word("LEVEL")
    assert profile.length == 5
    assert profile.unique_letters == 3
    assert profile.repeated_letters == (("E", 2), ("L", 2))
    assert repetition_pattern("LEVEL") == (0, 1, 2, 1, 0)


def test_pattern_and_length_searches():
    assert words_with_pattern(WORDS, "LEVEL") == ["LEVEL", "RADAR", "ROTOR"]
    assert words_by_letter_count(WORDS, length=4) == ["LEAP", "PALE", "PEAL", "PLEA"]


def test_frequency_and_palindrome_search():
    assert letter_frequency(["aba", "baa"])["A"] == 4
    assert find_palindromes(WORDS) == ["LEVEL", "RADAR", "ROTOR"]
    assert find_pangrams(["abcdefghijklmnopqrstuvwxyz"]) == ["ABCDEFGHIJKLMNOPQRSTUVWXYZ"]


def test_rack_respects_repeated_tiles():
    assert rack_matches(["apple", "plea", "peal", "leap", "pale"], "APPEL") == ["APPLE", "LEAP", "PALE", "PEAL", "PLEA"]
    assert rack_matches(["apple", "plea", "leap", "pale"], "APPEL", require_all=True) == ["APPLE"]


def test_crossword_candidate_filters():
    assert clue_candidates(["stone", "store", "stare", "start"], length=5,
                           starts_with="st", ends_with="e") == ["STARE", "STONE", "STORE"]
