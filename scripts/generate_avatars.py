"""Generate crisp local SVG avatars for WordVerse user profiles."""

from __future__ import annotations

from pathlib import Path

AVATARS_SPEC = [
    ("owl_scholar", "#4f46e5", "#7c3aed", "O", "M32 22 L44 14 L50 28 L56 14 L68 22 L66 56 Q50 72 34 56 Z"),
    ("cyber_fox", "#2563eb", "#06b6d4", "F", "M28 24 L42 36 L58 36 L72 24 L68 58 L50 74 L32 58 Z"),
    ("star_knight", "#4338ca", "#6366f1", "K", "M50 18 L60 38 L82 40 L65 54 L70 76 L50 64 L30 76 L35 54 L18 40 L40 38 Z"),
    ("ink_dragon", "#be185d", "#7c3aed", "D", "M26 62 Q30 22 50 20 Q72 22 74 58 L60 72 L40 72 Z"),
    ("astro_cat", "#0891b2", "#3b82f6", "C", "M30 24 L42 34 L58 34 L70 24 L74 54 Q50 76 26 54 Z"),
    ("rune_wizard", "#6d28d9", "#a855f7", "W", "M50 14 L68 48 L60 74 L40 74 L32 48 Z"),
    ("emerald_phoenix", "#059669", "#10b981", "P", "M22 44 Q50 12 78 44 Q62 72 50 78 Q38 72 22 44 Z"),
    ("golden_sphinx", "#d97706", "#f59e0b", "S", "M30 30 L50 18 L70 30 L74 62 L50 76 L26 62 Z"),
    ("nebula_wolf", "#0284c7", "#6366f1", "N", "M28 22 L44 38 L56 38 L72 22 L70 64 L50 76 L30 64 Z"),
    ("quartz_golem", "#7e22ce", "#3b82f6", "G", "M32 22 L68 22 L78 46 L64 74 L36 74 L22 46 Z"),
    ("sage_raven", "#334155", "#6366f1", "R", "M26 56 Q34 20 56 22 Q74 28 74 56 L50 74 Z"),
    ("prism_bot", "#0d9488", "#2563eb", "B", "M30 26 H70 V68 H30 Z"),
]


def build_svg(c1: str, c2: str, glyph: str, shape_path: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" role="img" aria-label="WordVerse Avatar">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#1e1b4b"/>
    </linearGradient>
    <linearGradient id="accent" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
  </defs>
  <rect width="100" height="100" rx="22" fill="url(#bg)"/>
  <circle cx="50" cy="50" r="42" fill="none" stroke="url(#accent)" stroke-width="2.5" opacity="0.55"/>
  <path d="{shape_path}" fill="url(#accent)" opacity="0.9"/>
  <circle cx="42" cy="48" r="3.5" fill="#f8fafc"/>
  <circle cx="58" cy="48" r="3.5" fill="#f8fafc"/>
  <text x="50" y="88" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11" font-weight="700" fill="#cbd5e1" letter-spacing="1">{glyph}</text>
</svg>
"""


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "app" / "static" / "img" / "avatars"
    out_dir.mkdir(parents=True, exist_ok=True)
    for key, c1, c2, glyph, path in AVATARS_SPEC:
        (out_dir / f"{key}.svg").write_text(build_svg(c1, c2, glyph, path), encoding="utf-8")
    print(f"Generated {len(AVATARS_SPEC)} SVG avatars in {out_dir}")


if __name__ == "__main__":
    main()
