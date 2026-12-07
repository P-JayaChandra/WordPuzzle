"""Integration tests for Quests, Local Pass-and-Play Duel, Notifications, and Morphology Tools."""

from __future__ import annotations

from app.models import LocalDuel


def test_quests_notifications_and_morphology_routes(logged_in_client, app, player_user):
    # Quests page & claiming after game win
    from app.services.quest_service import QuestService

    with app.app_context():
        completed = QuestService.record_event(player_user, "game_won", "wordle")
        win_q = next(q for q in completed if q.code == "daily_win_1")
        qid = win_q.id

    assert logged_in_client.get("/quests/").status_code == 200
    claim_res = logged_in_client.post(f"/quests/claim/{qid}", follow_redirects=True)
    assert claim_res.status_code == 200
    assert b"Claimed" in claim_res.data

    # Notifications page & mark all read
    assert logged_in_client.get("/notifications/").status_code == 200
    read_res = logged_in_client.post("/notifications/read-all", follow_redirects=True)
    assert read_res.status_code == 200

    # Morphology workbench
    morph_res = logged_in_client.get("/tools/morphology?word=RADAR")
    assert morph_res.status_code == 200
    assert b"RADAR" in morph_res.data


def test_local_duel_creation_turns_and_winner(logged_in_client, app):
    assert logged_in_client.get("/duel/").status_code == 200
    create_res = logged_in_client.post(
        "/duel/",
        data={
            "player1_name": "Alice",
            "player2_name": "Bob",
            "game_slug": "wordle",
            "difficulty": "beginner",
        },
        follow_redirects=True,
    )
    assert create_res.status_code == 200
    assert b"Alice vs Bob" in create_res.data

    with app.app_context():
        duel = LocalDuel.query.first()
        assert duel is not None
        code = duel.duel_code

    turn1 = logged_in_client.post(f"/duel/{code}/turn/1", follow_redirects=True)
    assert turn1.status_code == 200

    rec1 = logged_in_client.post(
        f"/duel/{code}/record",
        data={"player_num": "1", "score": "420", "duration_seconds": "40"},
        follow_redirects=True,
    )
    assert rec1.status_code == 200

    rec2 = logged_in_client.post(
        f"/duel/{code}/record",
        data={"player_num": "2", "score": "510", "duration_seconds": "35"},
        follow_redirects=True,
    )
    assert rec2.status_code == 200
    assert b"Bob" in rec2.data
