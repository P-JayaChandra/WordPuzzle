"""Deterministic game-session lifecycle and transition validation."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Mapping
import copy
import uuid

class SessionStatus(str, Enum):
    CREATED = "created"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ABANDONED = "abandoned"

_ALLOWED = {
    SessionStatus.CREATED: {SessionStatus.ACTIVE, SessionStatus.ABANDONED},
    SessionStatus.ACTIVE: {SessionStatus.PAUSED, SessionStatus.COMPLETED, SessionStatus.ABANDONED},
    SessionStatus.PAUSED: {SessionStatus.ACTIVE, SessionStatus.ABANDONED},
    SessionStatus.COMPLETED: set(),
    SessionStatus.ABANDONED: set(),
}

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

@dataclass(frozen=True)
class SessionTransition:
    previous: SessionStatus
    current: SessionStatus
    occurred_at: datetime
    reason: str = ""

@dataclass
class GameSession:
    player_id: str
    game_id: str
    puzzle_id: str
    metadata: dict[str, Any] = field(default_factory=dict)
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: SessionStatus = SessionStatus.CREATED
    created_at: datetime = field(default_factory=utc_now)
    started_at: datetime | None = None
    ended_at: datetime | None = None
    transitions: list[SessionTransition] = field(default_factory=list)
    state: dict[str, Any] = field(default_factory=dict)

    def transition(self, target: SessionStatus, reason: str = "", at: datetime | None = None) -> SessionTransition:
        if target not in _ALLOWED[self.status]:
            raise ValueError(f"Invalid session transition: {self.status.value} -> {target.value}")
        moment = at or utc_now()
        previous = self.status
        self.status = target
        if target is SessionStatus.ACTIVE and self.started_at is None:
            self.started_at = moment
        if target in {SessionStatus.COMPLETED, SessionStatus.ABANDONED}:
            self.ended_at = moment
        item = SessionTransition(previous, target, moment, reason[:240])
        self.transitions.append(item)
        return item

    def update_state(self, changes: Mapping[str, Any], expected_status: SessionStatus = SessionStatus.ACTIVE) -> None:
        if self.status is not expected_status:
            raise RuntimeError("Session is not in an editable state")
        if not isinstance(changes, Mapping):
            raise TypeError("changes must be a mapping")
        self.state.update(copy.deepcopy(dict(changes)))

    @property
    def elapsed_seconds(self) -> float:
        end = self.ended_at or utc_now()
        start = self.started_at
        if start is None:
            return 0.0
        return max(0.0, (end - start).total_seconds())

    def snapshot(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "player_id": self.player_id,
            "game_id": self.game_id,
            "puzzle_id": self.puzzle_id,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "elapsed_seconds": round(self.elapsed_seconds, 3),
            "metadata": copy.deepcopy(self.metadata),
            "state": copy.deepcopy(self.state),
            "transitions": [
                {"from": x.previous.value, "to": x.current.value, "at": x.occurred_at.isoformat(), "reason": x.reason}
                for x in self.transitions
            ],
        }

class SessionRegistry:
    def __init__(self) -> None:
        self._sessions: dict[str, GameSession] = {}

    def create(self, player_id: str, game_id: str, puzzle_id: str, metadata: Mapping[str, Any] | None = None) -> GameSession:
        if not player_id or not game_id or not puzzle_id:
            raise ValueError("player_id, game_id and puzzle_id are required")
        session = GameSession(player_id, game_id, puzzle_id, dict(metadata or {}))
        self._sessions[session.session_id] = session
        return session

    def get(self, session_id: str) -> GameSession | None:
        return self._sessions.get(session_id)

    def active_for_player(self, player_id: str) -> list[GameSession]:
        return [s for s in self._sessions.values() if s.player_id == player_id and s.status in {SessionStatus.ACTIVE, SessionStatus.PAUSED}]

    def remove_expired(self, before: datetime) -> int:
        stale = [key for key, value in self._sessions.items() if value.created_at < before and value.status in {SessionStatus.COMPLETED, SessionStatus.ABANDONED}]
        for key in stale:
            del self._sessions[key]
        return len(stale)
