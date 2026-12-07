"""Friend, activity-feed, and club workflows for the WordVerse community hub.

All operations are database-backed and work without email providers, API keys,
websocket infrastructure, or third-party social services.
"""
from __future__ import annotations

import json
import re
import secrets
from typing import Any

from sqlalchemy import and_, or_

from app.extensions import db
from app.models import (
    Friendship, SocialActivity, User, UserProfile, WordClub, WordClubMember, WordClubPost,
)
from app.models.user import utcnow
from app.services.notification_service import NotificationService


class SocialError(ValueError):
    """Raised when a community operation violates a business rule."""


class SocialService:
    """Coordinates social relationships and community content."""

    @staticmethod
    def _friendship_between(user_a: int, user_b: int):
        return Friendship.query.filter(
            or_(
                and_(Friendship.user_id == user_a, Friendship.friend_id == user_b),
                and_(Friendship.user_id == user_b, Friendship.friend_id == user_a),
            )
        ).first()

    @staticmethod
    def are_friends(user_a: int, user_b: int) -> bool:
        if user_a == user_b:
            return False
        link = SocialService._friendship_between(user_a, user_b)
        return bool(link and link.status == "accepted")

    @staticmethod
    def request_friend(actor_id: int, target_id: int) -> Friendship:
        if actor_id == target_id:
            raise SocialError("You cannot send a friend request to yourself.")
        target = db.session.get(User, target_id)
        if target is None or not target.is_active_account:
            raise SocialError("That player is not available.")
        existing = SocialService._friendship_between(actor_id, target_id)
        if existing:
            if existing.status == "accepted":
                raise SocialError("You are already friends.")
            if existing.user_id == target_id:
                # The target already requested the current player; accept it.
                existing.status = "accepted"
                db.session.add(Friendship(user_id=actor_id, friend_id=target_id, status="accepted"))
                db.session.commit()
                NotificationService.push(target_id, "Friend request accepted", "You are now connected.", "social")
                return existing
            raise SocialError("A friend request is already pending.")
        request = Friendship(user_id=actor_id, friend_id=target_id, status="pending")
        db.session.add(request)
        db.session.commit()
        NotificationService.push(target_id, "New friend request", "A player would like to connect with you.", "social")
        return request

    @staticmethod
    def respond_friend(actor_id: int, request_id: int, accept: bool) -> None:
        request = db.session.get(Friendship, request_id)
        if request is None or request.friend_id != actor_id or request.status != "pending":
            raise SocialError("That friend request is no longer available.")
        sender_id = request.user_id
        if accept:
            request.status = "accepted"
            reverse = Friendship.query.filter_by(
                user_id=actor_id, friend_id=sender_id
            ).first()
            if reverse is None:
                db.session.add(Friendship(user_id=actor_id, friend_id=sender_id, status="accepted"))
            NotificationService.push(sender_id, "Friend request accepted", "You are now connected.", "social")
        else:
            db.session.delete(request)
            NotificationService.push(sender_id, "Friend request declined", "Your friend request was declined.", "social")
        db.session.commit()

    @staticmethod
    def remove_friend(actor_id: int, friend_id: int) -> int:
        links = Friendship.query.filter(
            or_(
                and_(Friendship.user_id == actor_id, Friendship.friend_id == friend_id),
                and_(Friendship.user_id == friend_id, Friendship.friend_id == actor_id),
            )
        ).all()
        for link in links:
            db.session.delete(link)
        db.session.commit()
        return len(links)

    @staticmethod
    def friend_ids(user_id: int) -> set[int]:
        links = Friendship.query.filter(
            Friendship.status == "accepted",
            or_(Friendship.user_id == user_id, Friendship.friend_id == user_id),
        ).all()
        return {
            link.friend_id if link.user_id == user_id else link.user_id
            for link in links
        }

    @staticmethod
    def search_players(actor_id: int, term: str, limit: int = 20) -> list[User]:
        cleaned = (term or "").strip()[:40]
        if len(cleaned) < 2:
            return []
        pattern = f"%{cleaned}%"
        return (
            User.query.filter(
                User.id != actor_id,
                User.is_active_account.is_(True),
                or_(User.username.ilike(pattern), User.profile.has(UserProfile.display_name.ilike(pattern))),
            )
            .order_by(User.username.asc())
            .limit(max(1, min(50, limit)))
            .all()
        )

    @staticmethod
    def incoming_requests(user_id: int) -> list[Friendship]:
        return Friendship.query.filter_by(friend_id=user_id, status="pending").order_by(
            Friendship.created_at.desc()
        ).limit(50).all()

    @staticmethod
    def outgoing_requests(user_id: int) -> list[Friendship]:
        return Friendship.query.filter_by(user_id=user_id, status="pending").order_by(
            Friendship.created_at.desc()
        ).limit(50).all()

    @staticmethod
    def record_activity(
        actor_id: int,
        event_type: str,
        message: str,
        payload: dict[str, Any] | None = None,
        visibility: str = "friends",
    ) -> SocialActivity:
        if visibility not in {"private", "friends", "public"}:
            raise SocialError("Invalid activity visibility.")
        event = SocialActivity(
            actor_id=actor_id,
            event_type=re.sub(r"[^a-z0-9_]", "", event_type.lower())[:40] or "update",
            message=(message or "Player activity")[:240],
            payload_json=json.dumps(payload or {}, separators=(",", ":")),
            visibility=visibility,
        )
        db.session.add(event)
        db.session.commit()
        return event

    @staticmethod
    def activity_feed(user_id: int, limit: int = 40) -> list[SocialActivity]:
        friends = SocialService.friend_ids(user_id)
        visible = [SocialActivity.actor_id == user_id, SocialActivity.visibility == "public"]
        if friends:
            visible.append(
                and_(SocialActivity.actor_id.in_(friends), SocialActivity.visibility == "friends")
            )
        return (
            SocialActivity.query.filter(or_(*visible))
            .order_by(SocialActivity.created_at.desc(), SocialActivity.id.desc())
            .limit(max(1, min(100, limit)))
            .all()
        )

    @staticmethod
    def create_club(
        owner_id: int, name: str, description: str = "",
        visibility: str = "public", member_limit: int = 50,
    ) -> WordClub:
        name = re.sub(r"\s+", " ", (name or "")).strip()
        description = (description or "").strip()
        if len(name) < 3 or len(name) > 60:
            raise SocialError("Club names must contain 3–60 characters.")
        if visibility not in {"public", "private"}:
            raise SocialError("Choose public or private visibility.")
        member_limit = max(2, min(500, int(member_limit)))
        slug_base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:55] or "club"
        slug = slug_base
        suffix = 2
        while WordClub.query.filter_by(slug=slug).first():
            slug = f"{slug_base}-{suffix}"
            suffix += 1
        club = WordClub(
            owner_id=owner_id,
            name=name,
            slug=slug,
            description=description[:350],
            join_code=secrets.token_hex(4).upper(),
            visibility=visibility,
            member_limit=member_limit,
        )
        db.session.add(club)
        db.session.flush()
        db.session.add(WordClubMember(club_id=club.id, user_id=owner_id, role="owner"))
        db.session.commit()
        SocialService.record_activity(owner_id, "club_created", f"created the {name} club", {"club": slug})
        return club

    @staticmethod
    def join_club(user_id: int, club_id: int, join_code: str | None = None) -> WordClub:
        club = db.session.get(WordClub, club_id)
        if club is None:
            raise SocialError("Club not found.")
        membership = WordClubMember.query.filter_by(club_id=club_id, user_id=user_id).first()
        if membership:
            raise SocialError("You are already a member of this club.")
        if club.visibility == "private" and (join_code or "").strip().upper() != club.join_code:
            raise SocialError("A valid private club code is required.")
        if len(club.members) >= club.member_limit:
            raise SocialError("This club has reached its member limit.")
        db.session.add(WordClubMember(club_id=club_id, user_id=user_id))
        db.session.commit()
        SocialService.record_activity(user_id, "club_joined", f"joined the {club.name} club", {"club": club.slug})
        NotificationService.push(club.owner_id, "New club member", "A player joined your club.", "social")
        return club

    @staticmethod
    def leave_club(user_id: int, club_id: int) -> None:
        club = db.session.get(WordClub, club_id)
        membership = WordClubMember.query.filter_by(club_id=club_id, user_id=user_id).first()
        if club is None or membership is None:
            raise SocialError("You are not a member of this club.")
        if membership.role == "owner":
            raise SocialError("The club owner must transfer ownership or delete the club.")
        db.session.delete(membership)
        db.session.commit()

    @staticmethod
    def create_post(user_id: int, club_id: int, body: str) -> WordClubPost:
        membership = WordClubMember.query.filter_by(club_id=club_id, user_id=user_id).first()
        if membership is None:
            raise SocialError("Join this club before posting.")
        cleaned = (body or "").strip()
        if not cleaned or len(cleaned) > 700:
            raise SocialError("Posts must contain 1–700 characters.")
        post = WordClubPost(club_id=club_id, author_id=user_id, body=cleaned)
        db.session.add(post)
        db.session.commit()
        return post

    @staticmethod
    def list_clubs(user_id: int, limit: int = 60) -> list[WordClub]:
        return (
            WordClub.query.filter(
                or_(
                    WordClub.visibility == "public",
                    WordClub.members.any(WordClubMember.user_id == user_id),
                )
            )
            .order_by(WordClub.created_at.desc())
            .limit(max(1, min(100, limit)))
            .all()
        )

    @staticmethod
    def club_for_member(user_id: int, club_id: int) -> WordClub:
        club = db.session.get(WordClub, club_id)
        if club is None or not WordClubMember.query.filter_by(club_id=club_id, user_id=user_id).first():
            raise SocialError("Club not found or you are not a member.")
        return club
