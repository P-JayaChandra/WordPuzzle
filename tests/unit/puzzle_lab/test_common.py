from datetime import date
import pytest
from app.puzzle_lab.common import (
    daily_seed, hamming_distance, letter_signature, normalize_word,
    score_time_bonus, stable_rng, unique_words, validate_word_list,
)


def test_normalize_word_and_bounds():
    assert normalize_word("  apple ") == "APPLE"
    assert normalize_word("A", min_length=1) == "A"
    with pytest.raises(ValueError):
        normalize_word("two words")
    with pytest.raises(ValueError):
        normalize_word("A", min_length=2)


def test_unique_words_and_invalid_records():
    assert unique_words(["pear", "PEAR", "plum"]) == ("PEAR", "PLUM")
    assert validate_word_list(["pear", "bad word", "A", "plum"]) == ["PEAR", "PLUM"]


def test_seeded_rng_is_repeatable_and_namespaced():
    assert [stable_rng("x", 7).random() for _ in range(1)] == [stable_rng("x", 7).random()]
    assert stable_rng("x", 7).random() != stable_rng("y", 7).random()
    assert daily_seed("daily", date(2026, 12, 7)).random() == daily_seed("daily", date(2026, 12, 7)).random()


def test_hamming_distance_and_signature():
    assert hamming_distance("COLD", "CORD") == 1
    assert letter_signature("EEL") == letter_signature("LEE")
    with pytest.raises(ValueError):
        hamming_distance("CAT", "CATS")


def test_time_bonus_is_bounded():
    assert score_time_bonus(0) == 120
    assert score_time_bonus(1000) == 0
    assert score_time_bonus(-2) == 0
