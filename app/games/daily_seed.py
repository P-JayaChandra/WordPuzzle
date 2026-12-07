"""Stable daily challenge seeds and reproducible puzzle selection."""
from __future__ import annotations

from datetime import date
from hashlib import sha256
from typing import Iterable, TypeVar

T = TypeVar("T")


def daily_seed(game_slug: str, challenge_date: date, secret_salt: str = "wordverse-daily-v1") -> int:
    if not game_slug or not game_slug.strip():
        raise ValueError("game slug is required")
    material = f"{secret_salt}|{challenge_date.isoformat()}|{game_slug.casefold().strip()}"
    return int.from_bytes(sha256(material.encode("utf-8")).digest()[:8], "big")


def choose_daily_item(items: Iterable[T], game_slug: str, challenge_date: date,
                      secret_salt: str = "wordverse-daily-v1") -> T:
    pool = list(items)
    if not pool:
        raise ValueError("cannot choose from an empty item collection")
    index = daily_seed(game_slug, challenge_date, secret_salt) % len(pool)
    return pool[index]


def daily_challenge_key(game_slug: str, challenge_date: date) -> str:
    seed = daily_seed(game_slug, challenge_date)
    return f"{challenge_date.isoformat()}:{game_slug.casefold()}:{seed:016x}"
