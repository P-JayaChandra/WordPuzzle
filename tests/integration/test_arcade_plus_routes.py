def test_arcade_plus_page_is_available(client):
    response = client.get("/arcade-plus/")
    assert response.status_code == 200
    assert b"Arcade Plus" in response.data


def test_arcade_plus_start_rejects_unknown_game(client):
    response = client.post("/arcade-plus/api/start", json={"game": "not-a-game"})
    assert response.status_code == 400


def test_arcade_plus_start_and_hint(client):
    response = client.post("/arcade-plus/api/start", json={"game": "missing_vowels", "difficulty": "beginner"})
    assert response.status_code == 200
    assert response.json["ok"] is True
    hint = client.post("/arcade-plus/api/hint", json={})
    assert hint.status_code == 200
    assert hint.json["hint"]


def test_arcade_plus_answer_requires_active_round(client):
    response = client.post("/arcade-plus/api/answer", json={"answer": "hello"})
    assert response.status_code == 409
