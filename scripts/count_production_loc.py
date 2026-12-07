"""Count production application LOC, excluding generated code and test assets.

Usage:
    python scripts/count_production_loc.py
"""
from __future__ import annotations
from pathlib import Path

EXTENSIONS = {".py", ".html", ".htm", ".js", ".css"}
EXCLUDED = {".git", ".venv", "venv", "env", "node_modules", "__pycache__", "generated_catalog", "vendor", "dist", "build"}

def is_excluded(path: Path) -> bool:
    return any(part in EXCLUDED for part in path.parts)

def count_lines(path: Path) -> int:
    extension = path.suffix.lower()
    total = 0
    in_html_comment = False
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line:
            continue
        if extension == ".py" and line.startswith("#"):
            continue
        if extension in {".js", ".css"} and (line.startswith("//") or line.startswith("/*") or line.startswith("*")):
            continue
        if extension in {".html", ".htm"} and "<!--" in line:
            in_html_comment = True
        if extension in {".html", ".htm"} and in_html_comment:
            if "-->" in line:
                in_html_comment = False
            continue
        total += 1
    return total

def main() -> None:
    app = Path(__file__).resolve().parents[1] / "app"
    files = [item for item in app.rglob("*") if item.is_file() and item.suffix.lower() in EXTENSIONS and not is_excluded(item)]
    total = sum(count_lines(item) for item in files)
    print(f"Production application LOC: {total:,}")
    print(f"Production source files:    {len(files):,}")
    print("Generated catalog, tests, scripts, dependencies and caches are excluded.")

if __name__ == "__main__":
    main()
