import random
import pytest
from app.puzzle_lab.anagram_chain import AnagramChainGame, AnagramIndex

WORDS = ["listen", "silent", "enlist", "tinsel", "inlets", "stone", "tones", "notes"]


def test_index_finds_and_groups_anagrams():
    index = AnagramIndex(WORDS)
    assert set(index.find("listen")) == {"LISTEN", "SILENT", "ENLIST", "TINSEL", "INLETS"}
    groups = index.groups(minimum_size=3)
    assert groups[0].words[0] == "ENLIST"


def test_chain_game_flow():
    game = AnagramChainGame(["listen", "silent", "enlist"])
    assert "answers" not in game.public_state()
    assert not game.submit("stone").ok
    assert game.submit("listen").ok
    assert not game.submit("listen").ok
    assert game.submit("silent").ok
    result = game.submit("enlist")
    assert result.won and result.finished
    assert game.public_state()["answers"] == ["ENLIST", "LISTEN", "SILENT"]


def test_invalid_group_rejected():
    with pytest.raises(ValueError):
        AnagramChainGame(["listen", "stone"])


def test_chain_factory_uses_repeatable_rng():
    index = AnagramIndex(WORDS)
    assert index.make_chain(rounds=3, rng=random.Random(2)) == index.make_chain(rounds=3, rng=random.Random(2))
