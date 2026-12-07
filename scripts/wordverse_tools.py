"""Command-line helpers for offline WordVerse content operations."""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.content.pack_manager import inspect_archive, parse_manifest
from app.content.puzzle_validation import (
    validate_anagram, validate_multiple_choice, validate_word_search,
)
from app.games.daily_seed import daily_challenge_key, daily_seed


VALIDATORS = {
    "anagram": validate_anagram,
    "word_search": validate_word_search,
    "multiple_choice": validate_multiple_choice,
}


def command_daily_seed(args: argparse.Namespace) -> int:
    challenge_date = date.fromisoformat(args.date)
    print(json.dumps({
        "game": args.game,
        "date": challenge_date.isoformat(),
        "seed": daily_seed(args.game, challenge_date),
        "key": daily_challenge_key(args.game, challenge_date),
    }, indent=2))
    return 0


def command_validate_puzzle(args: argparse.Namespace) -> int:
    payload = json.loads(Path(args.file).read_text(encoding="utf-8"))
    report = VALIDATORS[args.kind](payload)
    output = {
        "valid": report.valid,
        "errors": [issue.__dict__ for issue in report.errors],
        "warnings": [issue.__dict__ for issue in report.warnings],
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0 if report.valid else 2


def command_inspect_pack(args: argparse.Namespace) -> int:
    result = inspect_archive(args.archive, args.max_files, args.max_bytes)
    print(json.dumps(result, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    seed = commands.add_parser("daily-seed", help="Generate a deterministic daily challenge key")
    seed.add_argument("--game", required=True)
    seed.add_argument("--date", required=True, help="YYYY-MM-DD")
    seed.set_defaults(handler=command_daily_seed)

    puzzle = commands.add_parser("validate-puzzle", help="Validate a local puzzle JSON file")
    puzzle.add_argument("--kind", choices=sorted(VALIDATORS), required=True)
    puzzle.add_argument("--file", required=True)
    puzzle.set_defaults(handler=command_validate_puzzle)

    pack = commands.add_parser("inspect-pack", help="Inspect a ZIP pack without extracting it")
    pack.add_argument("--archive", required=True)
    pack.add_argument("--max-files", type=int, default=500)
    pack.add_argument("--max-bytes", type=int, default=20_000_000)
    pack.set_defaults(handler=command_inspect_pack)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "max_files", 1) <= 0 or getattr(args, "max_bytes", 1) <= 0:
        parser.error("archive limits must be positive")
    try:
        return args.handler(args)
    except (OSError, ValueError, json.JSONDecodeError, KeyError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
