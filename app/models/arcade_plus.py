"""Persistent server-side state for Arcade Plus rounds."""
from __future__ import annotations

from app.extensions import db
from app.models.user import utcnow


class ArcadePlusRound(db.Model):
    """Stores private puzzle answers on the server, never in the signed browser cookie."""

    __tablename__ = "arcade_plus_rounds"

    id = db.Column(db.Integer, primary_key=True)
    round_token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    state_json = db.Column(db.Text, nullable=False, default="{}")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)
