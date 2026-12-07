"""Unit tests for all eight WordVerse game engines."""

from __future__ import annotations

import random

from app.games import (
    AnagramMasterEngine,
    CrosswordEngine,
    SpellingChallengeEngine,
    VocabularyQuizEngine,
    WordConnectEngine,
    WordScrambleEngine,
    WordSearchEngine,
    WordleEngine,
)
from app.games.wordle import WordleEngine as WE


def test_wordle_duplicate_letter_evaluation_and_win(app):
    with app.app_context():
        assert WE.evaluate_guess("ALLOY", "LLAMA") == ["present", "correct", "present", "absent", "absent"]
        assert WE.evaluate_guess("LLAMA", "PLANE") == ["absent", "correct", "correct", "absent", "absent"]
        assert WE.evaluate_guess("SPARK", "SPARK") == ["correct"] * 5

        engine = WordleEngine()
        state, used, _ = engine.create_initial_state(
            difficulty="beginner", mode="practice", exclude_words=set(), seed_words=["SPARK"]
        )
        assert state["target"] == "SPARK"
        assert used == ["SPARK"]

        hint_res = engine.process_action(state, "hint", {}, "beginner", 10)
        assert hint_res["ok"] is True

        bad_res = engine.process_action(state, "guess", {"guess": "ZZZZZ"}, "beginner", 15)
        assert bad_res["ok"] is False

        win_res = engine.process_action(state, "guess", {"guess": "SPARK"}, "beginner", 25)
        assert win_res["ok"] is True
        assert win_res["finished"] is True
        assert win_res["won"] is True
        assert win_res["score"] >= 100


def test_word_search_generation_and_selection(app):
    with app.app_context():
        engine = WordSearchEngine()
        state, words, _ = engine.create_initial_state(
            difficulty="beginner", mode="practice", exclude_words=set(), rng=random.Random(42)
        )
        assert state["size"] == 8
        assert len(words) >= 3
        assert len(state["placements"]) == len(words)

        first = state["placements"][0]
        start = first["cells"][0]
        end = first["cells"][-1]
        res = engine.process_action(state, "select", {"start": start, "end": end}, "beginner", 20)
        assert res["ok"] is True
        assert res["matched_word"] == first["word"]

        # Select remaining words to verify full win
        for placement in state["placements"][1:]:
            res = engine.process_action(
                state,
                "select",
                {"start": placement["cells"][0], "end": placement["cells"][-1]},
                "beginner",
                40,
            )
            assert res["ok"] is True
        assert state["finished"] is True
        assert state["won"] is True


def test_word_connect_levels_and_bonus(app):
    with app.app_context():
        engine = WordConnectEngine()
        state, _, _ = engine.create_initial_state(
            difficulty="beginner", mode="practice", exclude_words=set(), rng=random.Random(7)
        )
        assert state["total_levels"] == 2
        hint_res = engine.process_action(state, "hint", {}, "beginner", 10)
        assert hint_res["ok"] is True

        for _ in range(state["total_levels"]):
            lvl = state["levels"][state["current_level"]]
            for target in list(lvl["targets"]):
                res = engine.process_action(state, "submit", {"word": target}, "beginner", 30)
                assert res["ok"] is True
        assert state["finished"] is True
        assert state["won"] is True


def test_anagram_master_flow(app):
    with app.app_context():
        engine = AnagramMasterEngine()
        state, _, _ = engine.create_initial_state(
            difficulty="beginner", mode="practice", exclude_words=set(), rng=random.Random(11)
        )
        assert state["total_stages"] == 4
        assert engine.process_action(state, "hint", {}, "beginner", 5)["ok"] is True

        for st in list(state["stages"]):
            res = engine.process_action(state, "guess", {"word": st["target"]}, "beginner", 20)
            assert res["ok"] is True
        assert state["finished"] is True
        assert state["won"] is True


def test_crossword_generation_check_and_submit(app):
    with app.app_context():
        engine = CrosswordEngine()
        state, words, _ = engine.create_initial_state(
            difficulty="beginner", mode="practice", exclude_words=set(), rng=random.Random(19)
        )
        assert len(words) >= 2
        pub = engine.public_state(state)
        assert len(pub["across_clues"]) + len(pub["down_clues"]) == len(words)

        hint_res = engine.process_action(state, "hint", {}, "beginner", 10)
        assert hint_res["ok"] is True

        # Fill exact solution grid and submit
        full_grid = [
            [ch if ch is not None else None for ch in row]
            for row in state["solution_grid"]
        ]
        check_res = engine.process_action(state, "check", {"grid": full_grid}, "beginner", 25)
        assert check_res["ok"] is True
        assert len(check_res["wrong_cells"]) == 0

        sub_res = engine.process_action(state, "submit", {"grid": full_grid}, "beginner", 35)
        assert sub_res["ok"] is True
        assert sub_res["finished"] is True
        assert sub_res["won"] is True


def test_spelling_challenge_flow(app):
    with app.app_context():
        engine = SpellingChallengeEngine()
        state, _, _ = engine.create_initial_state(
            difficulty="beginner", mode="practice", exclude_words=set(), rng=random.Random(23)
        )
        assert state["total_questions"] == 6
        assert engine.process_action(state, "hint", {}, "beginner", 5)["ok"] is True

        for q in list(state["questions"]):
            res = engine.process_action(state, "answer", {"choice": q["word"]}, "beginner", 20)
            assert res["ok"] is True
        assert state["finished"] is True
        assert state["won"] is True
        assert state["accuracy"] == 100.0


def test_word_scramble_flow_and_streak(app):
    with app.app_context():
        engine = WordScrambleEngine()
        state, _, _ = engine.create_initial_state(
            difficulty="beginner", mode="practice", exclude_words=set(), rng=random.Random(29)
        )
        assert state["total_puzzles"] == 5
        for p in list(state["puzzles"]):
            res = engine.process_action(state, "guess", {"word": p["word"]}, "beginner", 25)
            assert res["ok"] is True
        assert state["finished"] is True
        assert state["won"] is True
        assert state["best_streak"] == 5


def test_vocab_quiz_all_question_types(app):
    with app.app_context():
        engine = VocabularyQuizEngine()
        state, _, _ = engine.create_initial_state(
            difficulty="beginner", mode="practice", exclude_words=set(), rng=random.Random(31)
        )
        assert state["total_questions"] == 6
        q_types = {q["q_type"] for q in state["questions"]}
        assert len(q_types) >= 3

        assert engine.process_action(state, "hint", {}, "beginner", 5)["ok"] is True
        for q in list(state["questions"]):
            res = engine.process_action(state, "answer", {"choice": q["correct_answer"]}, "beginner", 30)
            assert res["ok"] is True
        assert state["finished"] is True
        assert state["won"] is True
