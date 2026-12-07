"""Date-seeded daily arcade rotation with no external service dependency."""
from __future__ import annotations

from datetime import date
import hashlib

from app.advanced_games.engine import GAME_CATALOG, create_round


def daily_game_name(day: date | None = None) -> str:
    """Select a stable daily game based on the calendar date."""
    day = day or date.today()
    names = sorted(GAME_CATALOG)
    digest = hashlib.sha256(day.isoformat().encode("ascii")).digest()
    return names[int.from_bytes(digest[:4], "big") % len(names)]


def daily_round(day: date | None = None, difficulty: str = "intermediate") -> dict:
    """Return the same daily puzzle for every player on a given date."""
    day = day or date.today()
    game = daily_game_name(day)
    seed_text = f"wordverse-arcade:{day.isoformat()}:{game}"
    seed = int.from_bytes(hashlib.sha256(seed_text.encode("ascii")).digest()[:8], "big")
    return create_round(game, difficulty, seed=seed)


def daily_identifier(day: date | None = None) -> str:
    """A short stable identifier suitable for storing a daily completion."""
    day = day or date.today()
    return hashlib.sha256(f"wv-arcade-{day.isoformat()}".encode("ascii")).hexdigest()[:16]
