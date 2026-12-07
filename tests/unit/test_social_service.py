"""Business-rule tests for the WordVerse social community services."""
import pytest

from app.extensions import db
from app.models import Friendship, User, WordClub, WordClubMember, WordClubPost, SocialActivity
from app.auth.security import provision_user_records
from app.services.social_service import SocialError, SocialService


def make_user(username):
    return provision_user_records(
        username=username,
        email=f"{username}@wordverse.local",
        password="TestPassword123",
        display_name=f"{username.title()} Player",
        role="player",
        security_q1="First school?",
        security_a1="school",
    )


def test_friend_request_is_pending_until_accepted(app, player_user):
    with app.app_context():
        other = make_user("social_two")
        request = SocialService.request_friend(player_user, other.id)
        assert request.status == "pending"
        assert not SocialService.are_friends(player_user, other.id)
        SocialService.respond_friend(other.id, request.id, True)
        assert SocialService.are_friends(player_user, other.id)
        assert SocialService.are_friends(other.id, player_user.id)


def test_self_friend_request_is_rejected(app, player_user):
    with app.app_context(), pytest.raises(SocialError):
        SocialService.request_friend(player_user, player_user)


def test_duplicate_friend_request_is_rejected(app, player_user):
    with app.app_context():
        other = make_user("social_three")
        SocialService.request_friend(player_user, other.id)
        with pytest.raises(SocialError):
            SocialService.request_friend(player_user, other.id)


def test_reverse_friend_request_auto_accepts(app, player_user):
    with app.app_context():
        other = make_user("social_four")
        SocialService.request_friend(other.id, player_user)
        SocialService.request_friend(player_user, other.id)
        assert SocialService.are_friends(player_user, other.id)


def test_only_recipient_can_accept_request(app, player_user):
    with app.app_context():
        other = make_user("social_five")
        request = SocialService.request_friend(player_user, other.id)
        with pytest.raises(SocialError):
            SocialService.respond_friend(player_user, request.id, True)


def test_declining_friend_request_removes_it(app, player_user):
    with app.app_context():
        other = make_user("social_six")
        request = SocialService.request_friend(player_user, other.id)
        SocialService.respond_friend(other.id, request.id, False)
        assert Friendship.query.filter_by(id=request.id).first() is None


def test_remove_friend_deletes_both_directions(app, player_user):
    with app.app_context():
        other = make_user("social_seven")
        SocialService.request_friend(player_user, other.id)
        request = SocialService.incoming_requests(other.id)[0]
        SocialService.respond_friend(other.id, request.id, True)
        assert SocialService.remove_friend(player_user, other.id) == 2
        assert not SocialService.are_friends(player_user, other.id)


def test_player_search_uses_partial_username_and_display_name(app, player_user):
    with app.app_context():
        make_user("puzzle_fan")
        found = SocialService.search_players(player_user, "puzzle")
        assert any(item.username == "puzzle_fan" for item in found)
        assert SocialService.search_players(player_user, "x") == []


def test_activity_feed_respects_visibility(app, player_user):
    with app.app_context():
        other = make_user("feed_friend")
        SocialService.record_activity(other.id, "public_win", "Won a public puzzle", visibility="public")
        SocialService.record_activity(other.id, "private_note", "Private note", visibility="private")
        feed = SocialService.activity_feed(player_user)
        messages = {item.message for item in feed}
        assert "Won a public puzzle" in messages
        assert "Private note" not in messages


def test_friend_activity_is_visible_after_connection(app, player_user):
    with app.app_context():
        other = make_user("feed_pal")
        SocialService.request_friend(player_user, other.id)
        SocialService.respond_friend(other.id, SocialService.incoming_requests(other.id)[0].id, True)
        SocialService.record_activity(other.id, "game_win", "Solved today's puzzle")
        assert any(item.message == "Solved today's puzzle" for item in SocialService.activity_feed(player_user))


def test_club_creation_makes_owner_member(app, player_user):
    with app.app_context():
        club = SocialService.create_club(player_user, "Puzzle People", "Daily puzzle fans")
        membership = WordClubMember.query.filter_by(club_id=club.id, user_id=player_user).first()
        assert membership and membership.role == "owner"
        assert club.slug == "puzzle-people"


def test_club_names_get_unique_slugs(app, player_user):
    with app.app_context():
        make_user("club_second")
        first = SocialService.create_club(player_user, "Word Wizards")
        second_user = User.query.filter_by(username="club_second").first()
        second = SocialService.create_club(second_user.id, "Word Wizards")
        assert first.slug != second.slug


def test_public_club_join_and_leave(app, player_user):
    with app.app_context():
        other = make_user("club_joiner")
        club = SocialService.create_club(player_user, "Public Puzzlers")
        SocialService.join_club(other.id, club.id)
        assert WordClubMember.query.filter_by(club_id=club.id, user_id=other.id).first()
        SocialService.leave_club(other.id, club.id)
        assert not WordClubMember.query.filter_by(club_id=club.id, user_id=other.id).first()


def test_private_club_requires_valid_code(app, player_user):
    with app.app_context():
        other = make_user("club_guest")
        club = SocialService.create_club(player_user, "Secret Solvers", visibility="private")
        with pytest.raises(SocialError):
            SocialService.join_club(other.id, club.id, "WRONG")
        SocialService.join_club(other.id, club.id, club.join_code)
        assert WordClubMember.query.filter_by(club_id=club.id, user_id=other.id).first()


def test_club_owner_cannot_leave_without_transfer(app, player_user):
    with app.app_context():
        club = SocialService.create_club(player_user, "Owner Club")
        with pytest.raises(SocialError):
            SocialService.leave_club(player_user, club.id)


def test_non_member_cannot_post(app, player_user):
    with app.app_context():
        other = make_user("post_guest")
        club = SocialService.create_club(player_user, "Post Club")
        with pytest.raises(SocialError):
            SocialService.create_post(other.id, club.id, "Hello")


def test_club_posts_are_bounded_and_persisted(app, player_user):
    with app.app_context():
        club = SocialService.create_club(player_user, "Club Wall")
        post = SocialService.create_post(player_user, club.id, "Welcome everyone!")
        assert post.body == "Welcome everyone!"
        with pytest.raises(SocialError):
            SocialService.create_post(player_user, club.id, "x" * 701)


def test_invalid_activity_visibility_is_rejected(app, player_user):
    with app.app_context(), pytest.raises(SocialError):
        SocialService.record_activity(player_user, "test", "Test", visibility="everyone")


def test_club_member_limit_is_enforced(app, player_user):
    with app.app_context():
        one = make_user("limit_one")
        two = make_user("limit_two")
        club = SocialService.create_club(player_user, "Tiny Club", member_limit=2)
        SocialService.join_club(one.id, club.id)
        with pytest.raises(SocialError):
            SocialService.join_club(two.id, club.id)
