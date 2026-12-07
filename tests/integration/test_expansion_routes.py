"""Integration tests for Dictionary, Study Studio, Custom Studio, Tournaments, and expanded Locales."""

from __future__ import annotations

from app.models import CustomPuzzle, StudyCard, Tournament


def test_dictionary_analyzer_and_roots_routes(client):
    assert client.get("/dictionary/").status_code == 200
    res_pattern = client.get("/dictionary/?pattern=S%3FA%3FK")
    assert res_pattern.status_code == 200
    assert b"SPARK" in res_pattern.data

    res_fuzzy = client.get("/dictionary/?q=SPRAK")
    assert res_fuzzy.status_code == 200
    assert b"SPARK" in res_fuzzy.data

    assert client.get("/dictionary/analyzer").status_code == 200
    assert client.get("/dictionary/roots").status_code == 200
    assert client.get("/dictionary/roots?origin=greek").status_code == 200


def test_study_studio_and_tournament_flows(logged_in_client, app):
    # Study enroll and review
    assert logged_in_client.get("/study/").status_code == 200
    res_enroll = logged_in_client.post("/study/enroll", data={"difficulty": "beginner"}, follow_redirects=True)
    assert res_enroll.status_code == 200

    with app.app_context():
        card = StudyCard.query.first()
        assert card is not None
        card_id = card.id

    res_rev = logged_in_client.post(f"/study/review/{card_id}", data={"quality": "4"}, follow_redirects=True)
    assert res_rev.status_code == 200

    # Custom Puzzle Studio creation & launch
    assert logged_in_client.get("/studio/").status_code == 200
    res_pub = logged_in_client.post(
        "/studio/",
        data={
            "title": "Cosmic Custom Pack",
            "game_slug": "word_search",
            "difficulty": "beginner",
            "description": "Space terms",
            "words": "ORBIT, COMET, NEBULA, GALAXY",
            "is_public": "on",
        },
        follow_redirects=True,
    )
    assert res_pub.status_code == 200
    assert b"Cosmic Custom Pack" in res_pub.data

    with app.app_context():
        puzzle = CustomPuzzle.query.filter_by(title="Cosmic Custom Pack").first()
        assert puzzle is not None
        pid = puzzle.id

    res_play = logged_in_client.get(f"/studio/play/{pid}", follow_redirects=True)
    assert res_play.status_code == 200

    # Tournaments browse, join, and detail
    assert logged_in_client.get("/tournaments/").status_code == 200
    with app.app_context():
        t = Tournament.query.first()
        tid = t.id

    res_join = logged_in_client.post(f"/tournaments/{tid}/join", follow_redirects=True)
    assert res_join.status_code == 200

    # German & Portuguese localization switching
    for lang in ("de", "pt", "fr", "es", "en"):
        assert logged_in_client.get(f"/locale/{lang}", follow_redirects=True).status_code == 200
