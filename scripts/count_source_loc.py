"""Count first-party source lines without counting blank/comment-only lines.

Usage:
    python scripts/count_source_loc.py
    python scripts/count_source_loc.py --root .
"""
from __future__ import annotations

import argparse
from pathlib import Path

SOURCE_EXTENSIONS = {".py", ".html", ".htm", ".js", ".css"}
EXCLUDED_PARTS = {
    ".git", ".venv", "venv", "env", "node_modules", "__pycache__",
    ".pytest_cache", "vendor", "dist", "build",
}


def is_excluded(path: Path) -> bool:
    return any(part in EXCLUDED_PARTS for part in path.parts)


def count_code_lines(path: Path) -> int:
    extension = path.suffix.lower()
    count = 0
    in_html_comment = False
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if extension == ".py" and stripped.startswith("#"):
            continue
        if extension in {".js", ".css"} and (
            stripped.startswith("//") or stripped.startswith("/*") or stripped.startswith("*")
        ):
            continue
        if extension in {".html", ".htm"} and "<!--" in stripped:
            in_html_comment = True
        if extension in {".html", ".htm"} and in_html_comment:
            if "-->" in stripped:
                in_html_comment = False
            continue
        count += 1
    return count


def collect(folder: Path, extensions: set[str]) -> tuple[int, int]:
    files = [
        path for path in folder.rglob("*")
        if path.is_file() and path.suffix.lower() in extensions and not is_excluded(path)
    ]
    return len(files), sum(count_code_lines(path) for path in files)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    project = args.root.resolve()
    app_files, app_lines = collect(project / "app", SOURCE_EXTENSIONS)
    test_files, test_lines = collect(project / "tests", {".py"})
    script_files, script_lines = collect(project / "scripts", {".py"})
    print(f"Application source: {app_lines:,} lines in {app_files} files")
    print(f"Tests:              {test_lines:,} lines in {test_files} files")
    print(f"Scripts:            {script_lines:,} lines in {script_files} files")
    print(f"Total first-party:  {app_lines + test_lines + script_lines:,} lines")
    print("Blank lines, comment-only lines, caches, dependencies, and vendor assets are excluded.")


if __name__ == "__main__":
    main()
