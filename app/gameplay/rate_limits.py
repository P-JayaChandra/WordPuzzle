"""Bounded in-memory rate-limit primitives for gameplay endpoints."""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from threading import Lock

@dataclass(frozen=True)
class LimitDecision:
    allowed: bool
    remaining: int
    retry_after_seconds: int

class SlidingWindowLimiter:
    def __init__(self, maximum: int, window_seconds: int, key_capacity: int = 10000) -> None:
        if maximum<1 or window_seconds<1 or key_capacity<1:
            raise ValueError("Limiter settings must be positive")
        self.maximum=maximum
        self.window=timedelta(seconds=window_seconds)
        self.key_capacity=key_capacity
        self._events: dict[str,deque[datetime]]={}
        self._lock=Lock()

    def check(self, key: str, now: datetime | None = None) -> LimitDecision:
        if not key:
            raise ValueError("Rate-limit key is required")
        current=now or datetime.now(timezone.utc)
        cutoff=current-self.window
        with self._lock:
            events=self._events.setdefault(key,deque())
            while events and events[0]<=cutoff:
                events.popleft()
            if len(events)>=self.maximum:
                retry=max(1,int((events[0]+self.window-current).total_seconds()))
                return LimitDecision(False,0,retry)
            events.append(current)
            if len(self._events)>self.key_capacity:
                oldest=next(iter(self._events))
                if oldest!=key:
                    self._events.pop(oldest,None)
            return LimitDecision(True,self.maximum-len(events),0)

    def forget(self, key: str) -> bool:
        with self._lock:
            return self._events.pop(key,None) is not None

    def clear_expired(self, now: datetime | None = None) -> int:
        current=now or datetime.now(timezone.utc)
        cutoff=current-self.window
        removed=0
        with self._lock:
            for key in list(self._events):
                events=self._events[key]
                while events and events[0]<=cutoff:
                    events.popleft()
                if not events:
                    del self._events[key]
                    removed+=1
        return removed
