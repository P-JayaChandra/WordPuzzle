"""In-app notification center service."""

from __future__ import annotations

from app.extensions import db
from app.models import UserNotification


class NotificationService:
    """Manages persistent user notifications without external push services."""

    @staticmethod
    def push(user_id: int, title: str, body: str, category: str = "info") -> UserNotification:
        item = UserNotification(
            user_id=user_id,
            title=title[:120],
            body=body[:300],
            category=category[:30],
            is_read=False,
        )
        db.session.add(item)
        db.session.commit()
        return item

    @staticmethod
    def unread_count(user_id: int) -> int:
        return UserNotification.query.filter_by(user_id=user_id, is_read=False).count()

    @staticmethod
    def list_for_user(user_id: int, limit: int = 40) -> list[UserNotification]:
        return (
            UserNotification.query.filter_by(user_id=user_id)
            .order_by(UserNotification.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def mark_all_read(user_id: int) -> int:
        updated = UserNotification.query.filter_by(user_id=user_id, is_read=False).update(
            {"is_read": True}, synchronize_session=False
        )
        db.session.commit()
        return int(updated)
