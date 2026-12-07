import random
import pytest
from app.puzzle_lab.cryptogram import (
    Cryptogram, CryptogramFactory, CryptogramGame, decode, encode,
    matching_pattern_words, pattern_signature,
)


def test_substitution_round_trip_preserves_punctuation_and_case():
    puzzle = CryptogramFactory.create("Hello, WordVerse!", random.Random(12))
    cipher_to_plain = {cipher: plain for plain, cipher in puzzle.mapping.items()}
    assert decode(puzzle.ciphertext, cipher_to_plain) == puzzle.plaintext
    assert encode(puzzle.plaintext, puzzle.mapping) == puzzle.ciphertext


def test_mapping_has_no_fixed_points():
    puzzle = CryptogramFactory.create("Offline puzzles are fun.", random.Random(4))
    assert all(plain != cipher for plain, cipher in puzzle.mapping.items())


def test_pattern_signature_and_candidates():
    assert pattern_signature("LEVEL") == (0, 1, 2, 1, 0)
    assert matching_pattern_words("LEVEL", ["LEVEL", "RADAR", "APPLE", "ROTOR"]) == ["LEVEL", "RADAR", "ROTOR"]


def test_cryptogram_game_assignments_and_hint():
    puzzle = Cryptogram("CAT", "QXZ", {"C": "Q", "A": "X", "T": "Z"})
    game = CryptogramGame(puzzle)
    assert "solution" not in game.public_state()
    assert game.assign("Q", "C").ok
    assert not game.assign("X", "C").ok
    assert game.assign("X", "A").ok
    assert game.assign("Z", "T").won
    assert game.public_state()["solution"] == "CAT"


def test_cryptogram_hint_reveals_one_mapping():
    puzzle = Cryptogram("DOG", "ABC", {"D": "A", "O": "B", "G": "C"})
    game = CryptogramGame(puzzle)
    result = game.reveal_hint()
    assert result.ok and result.data["cipher"] in "ABC"


def test_factory_rejects_empty_phrase():
    with pytest.raises(ValueError):
        CryptogramFactory.create("123 !!!")
