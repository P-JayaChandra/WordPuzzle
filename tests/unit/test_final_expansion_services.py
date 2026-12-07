"""Regression tests for the Final Expansion offline domain services."""
from datetime import date, datetime, timezone
import json
import pytest

from app.study.spaced_repetition import (
    CardState, ReviewGrade, due_cards, review_card, study_summary, merge_card_states,
)
from app.content.puzzle_validation import (
    normalize_answer, validate_anagram, validate_word_search, validate_multiple_choice,
)
from app.recommendations.engine import GameCandidate, GameSignal, recommend_games, summarize_player_level
from app.tournaments.bracket_engine import build_bracket
from app.offline.sync_engine import SyncEvent, merge_events, materialize_progress
from app.content.pack_manager import build_manifest, parse_manifest, verify_pack_files
from app.analytics.retention import Activity, cohort_retention, conversion_funnel, engagement_segments
from app.accessibility.presentation import score_label, timer_label, keyboard_move, grid_move
from app.moderation.content_review import assess_puzzle_text, ContentReport, prioritize_reports, resolve_report
from app.economy.reward_ledger import LedgerEntry, RewardLedger
from app.classroom.lesson_builder import LessonActivity, build_lesson, completion_summary
from app.games.daily_seed import daily_seed, choose_daily_item
from app.privacy.data_export import build_user_export, serialize_export, parse_export
from app.search.query_tools import rank_dictionary, filter_by_length, filter_by_initial


def test_spaced_repetition_good_grades_and_due_order():
    state = CardState("a")
    first = review_card(state, ReviewGrade.GOOD, date(2026, 1, 1))
    second = review_card(first, ReviewGrade.GOOD, date(2026, 1, 2))
    assert first.interval_days == 1
    assert second.interval_days == 3
    assert due_cards([second, first], date(2026, 1, 3)) == [first]


def test_spaced_repetition_again_increases_lapses_and_resets():
    state = CardState("a", repetitions=5, interval_days=30, ease_factor=1.4)
    result = review_card(state, 0, date(2026, 1, 1))
    assert result.repetitions == 0
    assert result.interval_days == 1
    assert result.lapses == 1
    assert result.ease_factor == 1.3


def test_spaced_repetition_rejects_unknown_grade():
    with pytest.raises(ValueError):
        review_card(CardState("a"), 9)


def test_spaced_repetition_summary_and_merge():
    cards = [CardState("a"), CardState("b", repetitions=4, interval_days=30, due_date="2026-01-01", lapses=1)]
    assert study_summary(cards, date(2026, 1, 2))["mature"] == 1
    assert merge_card_states(cards[0], cards[1]).card_id == "b"


def test_puzzle_validation_normalizes_unicode_and_duplicates():
    assert normalize_answer("Café!") == "café".replace("é", "e")
    report = validate_anagram({"title": "Anagrams", "answers": ["listen", "silent", "listen"]})
    assert report.valid
    assert any(issue.code == "word.duplicate" for issue in report.warnings)


def test_word_search_validation_catches_grid_mismatch():
    report = validate_word_search({"title": "Long words", "grid_size": 5, "words": ["elephant"]})
    assert not report.valid
    assert any(issue.code == "grid.word_too_long" for issue in report.errors)


def test_multiple_choice_validation_checks_correct_answer():
    report = validate_multiple_choice({
        "title": "Vocabulary", "questions": [
            {"prompt": "Meaning?", "choices": ["one", "two"], "answer": "three"}
        ]
    })
    assert not report.valid


def test_recommendations_explain_matches_and_respect_inactive():
    candidates = [
        GameCandidate("anagram", tags=("vocabulary", "spelling"), estimated_minutes=4),
        GameCandidate("hidden", is_active=False),
    ]
    results = recommend_games(candidates, [], preferred_tags=("vocabulary",), available_minutes=5)
    assert [item.slug for item in results] == ["anagram"]
    assert "matches your preferred topics" in results[0].reasons


def test_player_summary_handles_empty_and_nonempty():
    assert summarize_player_level([])["win_rate"] == 0
    summary = summarize_player_level([GameSignal("wordle", plays=10, wins=7, average_accuracy=.8)])
    assert summary["win_rate"] == .7


def test_bracket_progression_and_champion():
    bracket = build_bracket("cup", ["a", "b", "c", "d"])
    bracket.record_result("R1M1", "a", 5, 2)
    bracket.record_result("R1M2", "d", 1, 3)
    bracket.record_result("R2M1", "a", 4, 3)
    assert bracket.champion == "a"
    assert bracket.standings()["completed_matches"] == 3


def test_bracket_rejects_duplicate_participants_and_ties():
    with pytest.raises(ValueError):
        build_bracket("cup", ["a", "a"])
    bracket = build_bracket("cup", ["a", "b"])
    with pytest.raises(ValueError):
        bracket.record_result("R1M1", "a", 2, 2)


def test_bracket_bye_advances_single_player():
    bracket = build_bracket("cup", ["a", "b", "c"])
    assert bracket.match("R2M1").player_b is not None or bracket.match("R2M1").player_a is not None


def test_offline_sync_is_idempotent_and_materializes_progress():
    event = SyncEvent.create("u1", "game.completed", {"won": True, "xp": 25}, "device-a", 1,
                             datetime(2026, 1, 1, tzinfo=timezone.utc))
    result = merge_events([], [event, event])
    assert len(result.accepted) == 1
    assert len(result.duplicates) == 1
    assert materialize_progress(result.accepted)["u1"]["xp"] == 25


def test_offline_sync_rejects_naive_timestamp():
    event = SyncEvent("id", "u", "game.completed", {}, "2026-01-01T00:00:00", "dev", 1)
    assert merge_events([], [event]).rejected


def test_pack_manifest_build_parse_and_verify():
    contents = {"puzzles/a.json": b'{"title":"A"}', "readme.txt": b"hello"}
    manifest_data = build_manifest("starter", "Starter", "1.0", "en", contents)
    manifest = parse_manifest(manifest_data)
    assert verify_pack_files(manifest, contents) == []
    assert verify_pack_files(manifest, {"readme.txt": b"wrong"})


def test_pack_manifest_rejects_path_traversal():
    payload = {"pack_id": "x", "title": "X", "version": "1", "locale": "en",
               "files": [{"path": "../secret", "size": 0, "sha256": "0" * 64}]}
    with pytest.raises(ValueError):
        parse_manifest(payload)


def test_retention_cohorts_and_funnel():
    rows = cohort_retention({"u1": date(2026, 1, 5), "u2": date(2026, 1, 6)},
                            [Activity("u1", date(2026, 1, 5), "play")], periods=2)
    assert rows[0]["size"] == 2
    assert rows[0]["retention"][0]["rate"] == .5
    funnel = conversion_funnel([
        {"user_id": "a", "event": "visit"}, {"user_id": "a", "event": "signup"},
        {"user_id": "b", "event": "visit"},
    ], ["visit", "signup"])
    assert funnel[1]["conversion_from_previous"] == .5


def test_engagement_segments_are_exclusive():
    result = engagement_segments([
        {"user_id": "a", "plays": 0, "days_since_active": 1},
        {"user_id": "b", "plays": 30, "days_since_active": 1},
        {"user_id": "c", "plays": 2, "days_since_active": 40},
    ])
    assert result["new"] == ["a"]
    assert result["power"] == ["b"]
    assert result["inactive"] == ["c"]


def test_accessibility_labels_and_keyboard_navigation():
    assert score_label(4, 5).spoken_text == "4 out of 5 points"
    assert timer_label(65).visible_text == "01:05"
    assert keyboard_move(0, "previous", 5, wrap=True) == 4
    assert grid_move(0, 0, "up", 3, 3) == (0, 0)


def test_moderation_quality_review_and_report_resolution():
    decision = assess_puzzle_text("Puzzle", "visit https://example.com", ["alpha", "alpha"])
    assert decision.score >= 20
    report = ContentReport("r1", "p1", "u1", "harassment", "2026-01-01")
    assert prioritize_reports([report])[0] is report
    assert resolve_report(report, "actioned").status == "actioned"


def test_reward_ledger_prevents_duplicate_and_enforces_cap():
    ledger = RewardLedger(daily_cap=100)
    entry = LedgerEntry("e1", "u1", "win", 40, "2026-01-01T10:00:00Z")
    assert ledger.award(entry) is True
    assert ledger.award(entry) is False
    assert ledger.balance("u1") == 40
    with pytest.raises(ValueError):
        ledger.award(LedgerEntry("e2", "u1", "win", 70, "2026-01-01T11:00:00Z"))


def test_lesson_builder_and_completion_metrics():
    activities = [
        LessonActivity("a", "Warm up", "wordle", 5, "Recognize patterns"),
        LessonActivity("b", "Practice", "anagram", 10, "Build vocabulary"),
    ]
    plan = build_lesson("Word skills", "middle", activities, time_limit=20)
    assert plan.total_minutes == 15
    summary = completion_summary(["s1", "s2"], [("s1", "a1"), ("s2", "a1")])
    assert summary["completion_rate"] == 1


def test_daily_seed_is_stable_and_selection_is_deterministic():
    day = date(2026, 2, 1)
    assert daily_seed("wordle", day) == daily_seed("wordle", day)
    assert choose_daily_item(["a", "b", "c"], "wordle", day) in {"a", "b", "c"}


def test_user_export_uses_allowlist_and_validates():
    payload = build_user_export(
        {"id": 1, "username": "chandu", "email": "private@example.com", "password_hash": "secret"},
        [{"game_slug": "wordle", "score": 10, "ip_address": "127.0.0.1"}],
        exported_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    assert "email" not in payload["user"]
    assert "ip_address" not in payload["scores"][0]
    assert parse_export(serialize_export(payload))["schema_version"] == 1


def test_dictionary_search_ranks_exact_before_prefix():
    entries = [
        {"word": "apple", "definition": "fruit"},
        {"word": "app", "definition": "software"},
        {"word": "pineapple", "definition": "fruit"},
    ]
    results = rank_dictionary("app", entries)
    assert results[0].word == "app"
    assert results[1].word == "apple"
    assert filter_by_initial(entries, "a") == entries[:2]
    assert len(filter_by_length(entries, 3, 5)) == 2


def test_pack_manifest_rejects_windows_drive_paths():
    payload = {"pack_id": "x", "title": "X", "version": "1", "locale": "en",
               "files": [{"path": "C:/private.txt", "size": 0, "sha256": "0" * 64}]}
    with pytest.raises(ValueError):
        parse_manifest(payload)


def test_moderation_handles_invalid_answer_collection():
    decision = assess_puzzle_text("Puzzle", "Description", None)
    assert "invalid_answers" in decision.reasons
