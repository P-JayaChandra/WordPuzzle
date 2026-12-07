"""Validated action replay for debugging and deterministic round reconstruction."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Sequence
import json

@dataclass(frozen=True)
class ReplayAction:
    sequence: int
    action_type: str
    payload: Mapping[str, Any]
    recorded_at: str

class ReplayLog:
    def __init__(self, max_actions: int = 5000) -> None:
        self.max_actions = max_actions
        self._actions: list[ReplayAction] = []

    def record(self, action_type: str, payload: Mapping[str, Any]) -> ReplayAction:
        if not action_type:
            raise ValueError("action_type is required")
        if len(self._actions) >= self.max_actions:
            raise OverflowError("Replay action limit reached")
        action = ReplayAction(len(self._actions) + 1, action_type, dict(payload), datetime.now(timezone.utc).isoformat())
        self._actions.append(action)
        return action

    def actions(self) -> tuple[ReplayAction, ...]:
        return tuple(self._actions)

    def export_json(self) -> str:
        return json.dumps([{"sequence": a.sequence, "action_type": a.action_type, "payload": dict(a.payload), "recorded_at": a.recorded_at} for a in self._actions], sort_keys=True)

    @classmethod
    def from_json(cls, raw: str, max_actions: int = 5000) -> "ReplayLog":
        data = json.loads(raw)
        if not isinstance(data, list) or len(data) > max_actions:
            raise ValueError("Invalid replay document")
        log = cls(max_actions)
        for index, row in enumerate(data, start=1):
            if row.get("sequence") != index or not isinstance(row.get("payload"), dict):
                raise ValueError("Replay sequence is malformed")
            log._actions.append(ReplayAction(index, str(row["action_type"]), row["payload"], str(row["recorded_at"])))
        return log

    def apply(self, initial: Any, handlers: Mapping[str, Callable[[Any, Mapping[str, Any]], Any]]) -> Any:
        state = initial
        for action in self._actions:
            handler = handlers.get(action.action_type)
            if handler is None:
                raise KeyError(f"No replay handler for {action.action_type}")
            state = handler(state, action.payload)
        return state

def replay_digest(actions: Sequence[ReplayAction]) -> str:
    import hashlib
    normalized = [(a.sequence, a.action_type, dict(a.payload)) for a in actions]
    return hashlib.sha256(json.dumps(normalized, sort_keys=True, default=str).encode()).hexdigest()
