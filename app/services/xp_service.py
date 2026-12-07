"""XP progression curve, level calculation, rank titles, and scoring multipliers."""

from __future__ import annotations

from dataclasses import dataclass

DIFFICULTY_MULTIPLIERS: dict[str, float] = {
    "beginner": 1.0,
    "intermediate": 1.35,
    "advanced": 1.75,
    "expert": 2.25,
}

MODE_MULTIPLIERS: dict[str, float] = {
    "practice": 1.0,
    "timed": 1.2,
    "daily": 1.5,
    "weekly": 1.75,
}

RANK_TITLES: tuple[tuple[int, str], ...] = (
    (1, "Word Novice"),
    (3, "Letter Scout"),
    (5, "Lexicon Apprentice"),
    (8, "Puzzle Tactician"),
    (12, "Syntax Scholar"),
    (16, "Cipher Adept"),
    (22, "Master Linguist"),
    (30, "Grand Lexicographer"),
    (40, "WordVerse Sovereign"),
)


@dataclass(frozen=True)
class LevelProgress:
    level: int
    rank_title: str
    current_xp: int
    current_level_floor_xp: int
    next_level_xp: int
    xp_into_level: int
    xp_needed_for_next: int
    progress_percent: float


class XPService:
    """Computes XP rewards, level thresholds, and rank progression."""

    @staticmethod
    def xp_required_for_level(level: int) -> int:
        """Cumulative XP needed to reach `level` (level 1 starts at 0 XP)."""
        if level <= 1:
            return 0
        # Smooth quadratic progression: 150, 400, 750, 1200, ...
        n = level - 1
        return int(100 * n + 50 * n * (n + 1) // 2)

    @classmethod
    def level_for_xp(cls, total_xp: int) -> int:
        """Return integer level >= 1 for a given cumulative XP total."""
        xp = max(0, int(total_xp))
        level = 1
        while cls.xp_required_for_level(level + 1) <= xp and level < 200:
            level += 1
        return level

    @staticmethod
    def rank_title_for_level(level: int) -> str:
        """Return the highest unlocked rank title for `level`."""
        chosen = RANK_TITLES[0][1]
        for min_lvl, title in RANK_TITLES:
            if level >= min_lvl:
                chosen = title
        return chosen

    @classmethod
    def get_progress(cls, total_xp: int) -> LevelProgress:
        """Return detailed level and progress bar metrics for a user's XP."""
        xp = max(0, int(total_xp))
        lvl = cls.level_for_xp(xp)
        floor_xp = cls.xp_required_for_level(lvl)
        next_xp = cls.xp_required_for_level(lvl + 1)
        span = max(1, next_xp - floor_xp)
        into = xp - floor_xp
        pct = round(min(100.0, max(0.0, (into / span) * 100.0)), 1)
        return LevelProgress(
            level=lvl,
            rank_title=cls.rank_title_for_level(lvl),
            current_xp=xp,
            current_level_floor_xp=floor_xp,
            next_level_xp=next_xp,
            xp_into_level=into,
            xp_needed_for_next=max(0, next_xp - xp),
            progress_percent=pct,
        )

    @staticmethod
    def calculate_xp_reward(
        base_xp: int,
        score: int,
        won: bool,
        difficulty: str,
        mode: str,
        hints_used: int = 0,
        streak_count: int = 0,
    ) -> int:
        """Calculate XP earned for a completed round."""
        diff_mult = DIFFICULTY_MULTIPLIERS.get(difficulty, 1.0)
        mode_mult = MODE_MULTIPLIERS.get(mode, 1.0)
        if not won:
            # Participation XP encourages learning without inflating rankings
            return max(10, int(round((base_xp * 0.25 + score * 0.03) * diff_mult)))

        no_hint_bonus = 20 if hints_used == 0 else 0
        streak_bonus = min(60, max(0, streak_count) * 5)
        raw = (base_xp + score * 0.12 + no_hint_bonus + streak_bonus) * diff_mult * mode_mult
        return max(25, int(round(raw)))
