"""Standalone SQLite database initialization and offline data seeding script."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app, seed_database


def main() -> None:
    env = os.environ.get("FLASK_ENV", "development")
    app = create_app(env)
    summary = seed_database(app, include_demo_users=True)
    print("WordVerse database initialized successfully:")
    for key, val in summary.items():
        print(f"  - {key}: {val}")


if __name__ == "__main__":
    main()
