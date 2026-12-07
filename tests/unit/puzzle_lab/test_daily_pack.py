from datetime import date
import pytest
from app.puzzle_lab.daily_pack import DailyPackFactory

WORDS = ["cold", "cord", "card", "ward", "warm", "bold", "bald", "band", "sand", "send",
         "listen", "silent", "enlist", "tinsel", "inlets", "stone", "tones", "notes", "apple", "plea"]


def test_daily_pack_is_deterministic():
    day = date(2026, 12, 7)
    first = DailyPackFactory.create(WORDS, day=day).to_dict()
    second = DailyPackFactory.create(WORDS, day=day).to_dict()
    assert first == second
    assert len(first["challenges"]) == 4


def test_daily_pack_completion_and_duplicate_protection():
    pack = DailyPackFactory.create(WORDS, day=date(2026, 12, 7))
    challenge_id = pack.challenges[0].challenge_id
    assert pack.complete(challenge_id, score=120)
    assert not pack.complete(challenge_id, score=120)
    assert pack.points == 120
    assert pack.completion_percent == 25.0


def test_daily_pack_rejects_unknown_challenge_and_small_dictionary():
    pack = DailyPackFactory.create(WORDS, day=date(2026, 12, 7))
    with pytest.raises(KeyError):
        pack.complete("not-real", score=1)
    with pytest.raises(ValueError):
        DailyPackFactory.create(["cat", "dog"])
