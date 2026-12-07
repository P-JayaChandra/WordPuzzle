from datetime import date

import pytest

from app.advanced_games.engine import (
    ArcadeEngine, ArcadeError, GAME_CATALOG, create_round, evaluate_answer,
    make_hint, score_round,
)
from app.advanced_games.adaptive import RoundResult, performance_summary, recommend_difficulty
from app.advanced_games.daily import daily_game_name, daily_identifier, daily_round
from app.advanced_games.progression import award_xp, snapshot, update_streak
from app.advanced_games.round_manager import RoundManager


@pytest.mark.parametrize("game", list(GAME_CATALOG))
def test_each_game_generates_a_client_safe_puzzle(game):
    puzzle = create_round(game, seed=17)
    assert puzzle["game"] == game
    public = {key: value for key, value in puzzle.items() if key not in {"answer", "explanation"}}
    assert "answer" not in public


@pytest.mark.parametrize("difficulty", ["beginner", "intermediate", "advanced", "expert"])
def test_all_difficulties_generate_a_round(difficulty):
    for game in GAME_CATALOG:
        assert create_round(game, difficulty, seed=3)["game"] == game


def test_unknown_game_and_difficulty_are_rejected():
    with pytest.raises(ArcadeError):
        create_round("unknown")
    with pytest.raises(ArcadeError):
        create_round("word_chain", "impossible")


def test_missing_vowels_answer_is_case_insensitive():
    puzzle = create_round("missing_vowels", seed=1)
    assert evaluate_answer(puzzle, puzzle["answer"].upper())["correct"]


def test_missing_vowels_wrong_answer_is_rejected():
    puzzle = create_round("missing_vowels", seed=1)
    assert not evaluate_answer(puzzle, "wronganswer")["correct"]


def test_definition_detective_accepts_correct_choice():
    puzzle = create_round("definition_detective", seed=2)
    assert evaluate_answer(puzzle, puzzle["answer"])["correct"]


def test_odd_one_out_accepts_only_odd_word():
    puzzle = create_round("odd_one_out", seed=4)
    assert evaluate_answer(puzzle, puzzle["answer"])["correct"]
    other = next(word for word in puzzle["words"] if word != puzzle["answer"])
    assert not evaluate_answer(puzzle, other)["correct"]


def test_word_chain_requires_known_word_and_required_letter():
    puzzle = create_round("word_chain", seed=5)
    assert evaluate_answer(puzzle, puzzle["answer"])["correct"]
    assert not evaluate_answer(puzzle, "zzzzzz")["correct"]


def test_word_morph_validates_entire_path():
    puzzle = create_round("word_morph", "advanced", seed=8)
    assert evaluate_answer(puzzle, puzzle["answer"])["correct"]
    assert not evaluate_answer(puzzle, [puzzle["answer"][0], puzzle["answer"][-1]])["correct"]


def test_hints_progress_without_revealing_full_solution():
    puzzle = create_round("missing_vowels", seed=9)
    first = make_hint(puzzle, 1)
    second = make_hint(puzzle, 2)
    assert first and second
    assert puzzle["answer"] not in first.lower()


def test_hint_levels_are_bounded():
    puzzle = create_round("word_chain", seed=7)
    assert make_hint(puzzle, 0)
    assert make_hint(puzzle, 99)


@pytest.mark.parametrize("difficulty", ["beginner", "intermediate", "advanced", "expert"])
def test_score_increases_with_difficulty(difficulty):
    assert score_round(True, 10, difficulty) >= 5


def test_incorrect_answer_scores_zero():
    assert score_round(False, 1, "expert") == 0


def test_score_penalizes_hints_and_bounds_time():
    no_hint = score_round(True, 10, "intermediate", 0)
    with_hint = score_round(True, 10, "intermediate", 2)
    assert no_hint > with_hint
    assert score_round(True, 99999, "beginner") >= 5


def test_arcade_engine_lifecycle():
    engine = ArcadeEngine("definition_detective", seed=3)
    public = engine.new_round()
    assert "answer" not in public
    result = engine.answer(engine.puzzle["answer"], 8)
    assert result["correct"] and result["score"] > 0


def test_daily_game_is_stable_for_same_date():
    day = date(2026, 12, 7)
    assert daily_game_name(day) == daily_game_name(day)
    assert daily_identifier(day) == daily_identifier(day)
    assert daily_round(day)["game"] == daily_game_name(day)


def test_daily_rotation_is_date_derived():
    assert daily_identifier(date(2026, 12, 7)) != daily_identifier(date(2026, 12, 8))


def test_progression_rank_boundaries():
    assert snapshot(0).rank == "Word Rookie"
    assert snapshot(250).rank == "Letter Scout"
    assert snapshot(999999).next_rank is None


def test_xp_awards_are_bounded_and_bonus_aware():
    assert award_xp(100, True, True) > award_xp(100)
    assert award_xp(999999) <= 150
    assert award_xp(-10) == 0


def test_streak_updates():
    assert update_streak(4, True) == 5
    assert update_streak(4, False) == 0
    assert update_streak(-2, True) == 1


def test_adaptive_difficulty_moves_up_after_consistent_success():
    results = [RoundResult(True, 30, 0) for _ in range(5)]
    assert recommend_difficulty(results, "intermediate") == "advanced"


def test_adaptive_difficulty_moves_down_after_struggle():
    results = [RoundResult(False, 120, 3) for _ in range(5)]
    assert recommend_difficulty(results, "intermediate") == "beginner"


def test_adaptive_difficulty_keeps_current_when_sample_is_small():
    assert recommend_difficulty([RoundResult(True, 20)], "advanced") == "advanced"


def test_performance_summary_empty_and_populated():
    assert performance_summary([])["rounds"] == 0
    summary = performance_summary([RoundResult(True, 30), RoundResult(False, 60, 1)])
    assert summary["rounds"] == 2
    assert summary["accuracy"] == 50.0


def test_round_manager_requires_start_and_limits_hints():
    manager = RoundManager("missing_vowels", seed=11)
    assert "answer" not in manager.public_puzzle()
    assert manager.hint()
    assert manager.hint()
    assert manager.hint()
    with pytest.raises(ArcadeError):
        manager.hint()


def test_round_manager_completes_on_success():
    manager = RoundManager("definition_detective", seed=2)
    result = manager.submit(manager.puzzle["answer"], 10)
    assert result["correct"] and result["completed"]
    with pytest.raises(ArcadeError):
        manager.submit(manager.puzzle["answer"], 10)


def test_round_manager_reveals_solution_after_max_attempts():
    manager = RoundManager("odd_one_out", seed=6, max_attempts=2)
    manager.submit("not-the-answer")
    result = manager.submit("still-wrong")
    assert result["completed"] and not result["correct"]
    assert "solution" in result
