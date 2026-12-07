"""Local SVG avatar catalog and helper utilities."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AvatarItem:
    key: str
    label: str
    filename: str
    accent: str


AVATAR_CATALOG: tuple[AvatarItem, ...] = (
    AvatarItem("owl_scholar", "Owl Scholar", "owl_scholar.svg", "#7c3aed"),
    AvatarItem("cyber_fox", "Cyber Fox", "cyber_fox.svg", "#3b82f6"),
    AvatarItem("star_knight", "Star Knight", "star_knight.svg", "#6366f1"),
    AvatarItem("ink_dragon", "Ink Dragon", "ink_dragon.svg", "#ec4899"),
    AvatarItem("astro_cat", "Astro Cat", "astro_cat.svg", "#06b6d4"),
    AvatarItem("rune_wizard", "Rune Wizard", "rune_wizard.svg", "#8b5cf6"),
    AvatarItem("emerald_phoenix", "Emerald Phoenix", "emerald_phoenix.svg", "#10b981"),
    AvatarItem("golden_sphinx", "Golden Sphinx", "golden_sphinx.svg", "#f59e0b"),
    AvatarItem("nebula_wolf", "Nebula Wolf", "nebula_wolf.svg", "#0ea5e9"),
    AvatarItem("quartz_golem", "Quartz Golem", "quartz_golem.svg", "#a855f7"),
    AvatarItem("sage_raven", "Sage Raven", "sage_raven.svg", "#64748b"),
    AvatarItem("prism_bot", "Prism Bot", "prism_bot.svg", "#14b8a6"),
)

AVATAR_KEYS: frozenset[str] = frozenset(item.key for item in AVATAR_CATALOG)


def get_avatar(key: str | None) -> AvatarItem:
    """Return the AvatarItem matching key, falling back to owl_scholar."""
    for item in AVATAR_CATALOG:
        if item.key == key:
            return item
    return AVATAR_CATALOG[0]


def is_valid_avatar(key: str | None) -> bool:
    """Return True if the avatar key exists in the local catalog."""
    return bool(key and key in AVATAR_KEYS)
