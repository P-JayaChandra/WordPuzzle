"""Integration coverage for the authenticated offline Puzzle Lab endpoints."""


def test_puzzle_lab_page_requires_login(client):
    response = client.get("/puzzle-lab/")
    assert response.status_code in (302, 401)


def test_puzzle_lab_page_and_analyzer(logged_in_client):
    page = logged_in_client.get("/puzzle-lab/")
    assert page.status_code == 200
    assert b"Puzzle Lab" in page.data

    response = logged_in_client.get("/puzzle-lab/api/analyze?word=APPLE")
    assert response.status_code in (200, 404)
    if response.status_code == 200:
        payload = response.get_json()
        assert payload["ok"] is True
        assert payload["profile"]["word"] == "APPLE"


def test_puzzle_lab_solves_a_known_ladder(logged_in_client):
    response = logged_in_client.get("/puzzle-lab/api/ladder?start=RADIO&goal=RATIO")
    assert response.status_code == 200
    assert response.get_json()["path"] == ["RADIO", "RATIO"]


def test_puzzle_lab_rejects_invalid_inputs(logged_in_client):
    response = logged_in_client.get("/puzzle-lab/api/ladder?start=CAT&goal=TOOLONG")
    assert response.status_code == 400
    assert response.get_json()["ok"] is False

    response = logged_in_client.get("/puzzle-lab/api/rack?letters=bad%20rack")
    assert response.status_code == 400


def test_puzzle_lab_rack_and_daily_pack(logged_in_client):
    rack = logged_in_client.get("/puzzle-lab/api/rack?letters=PLANETS")
    assert rack.status_code == 200
    assert rack.get_json()["ok"] is True

    daily = logged_in_client.get("/puzzle-lab/api/daily")
    assert daily.status_code in (200, 503)
    if daily.status_code == 200:
        assert len(daily.get_json()["pack"]["challenges"]) == 4
