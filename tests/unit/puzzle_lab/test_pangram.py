import random
from app.puzzle_lab.pangram import PangramFactory, PangramGame, PangramPuzzle

WORDS = ["planet", "planets", "plates", "staple", "petals", "pastel", "leap", "seat", "late", "sale", "tale", "teal"]


def test_pangram_factory_selects_seven_letter_rack():
    puzzle = PangramFactory.create(WORDS, rng=random.Random(3), min_answers=4)
    assert len(puzzle.letters) == 7
    assert puzzle.center in puzzle.letters
    assert puzzle.answers


def test_pangram_game_checks_center_and_rack():
    puzzle = PangramPuzzle(tuple("AEILPST"), "A", frozenset({"PLATE", "PASTEL", "STAPLE"}))
    game = PangramGame(puzzle)
    assert not game.submit("SLEEP").ok
    accepted = game.submit("PLATE")
    assert accepted.ok is True
    assert accepted.data["word"] == "PLATE"


def test_pangram_duplicate_and_completion():
    puzzle = PangramPuzzle(tuple("AEILPST"), "A", frozenset({"PLATE", "PASTEL", "PLATIES"}))
    game = PangramGame(puzzle)
    assert game.submit("PLATE").ok
    assert not game.submit("PLATE").ok
    assert game.submit("PASTEL").ok
    result = game.submit("PLATIES")
    assert result.ok and result.finished
    assert game.public_state()["pangrams_found"] >= 1


def test_hint_is_non_revealing():
    puzzle = PangramPuzzle(tuple("AEILPST"), "A", frozenset({"PLATE", "PASTEL", "PLATIES"}))
    hint = PangramGame(puzzle).hint()
    assert hint and "first_letter" in hint and "word" not in hint
