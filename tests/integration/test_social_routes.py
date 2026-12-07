"""HTTP-level coverage for the authenticated community hub."""
from app.auth.security import provision_user_records


def create_other_user(app):
    with app.app_context():
        return provision_user_records(
            username="route_friend",
            email="route_friend@wordverse.local",
            password="TestPassword123",
            display_name="Route Friend",
            role="player",
            security_q1="First school?",
            security_a1="school",
        ).id


def test_community_requires_login(client):
    response = client.get("/community/")
    assert response.status_code in (302, 401)


def test_community_page_renders_for_logged_in_player(logged_in_client):
    response = logged_in_client.get("/community/")
    assert response.status_code == 200
    assert b"Your word-loving community" in response.data


def test_friend_request_route_creates_pending_request(logged_in_client, app):
    from app.models import Friendship
    target_id = create_other_user(app)
    response = logged_in_client.post(f"/community/friends/request/{target_id}", follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        assert Friendship.query.filter_by(friend_id=target_id, status="pending").count() == 1


def test_club_create_route_redirects_to_new_club(logged_in_client):
    response = logged_in_client.post(
        "/community/clubs/create",
        data={"name": "Test Community", "description": "A test club", "visibility": "public", "member_limit": "30"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Test Community" in response.data


def test_invalid_club_post_does_not_publish(logged_in_client, app):
    from app.models import WordClubPost
    response = logged_in_client.post(
        "/community/clubs/create",
        data={"name": "Another Club", "visibility": "public"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    with app.app_context():
        assert WordClubPost.query.count() == 0
