"""WordVerse CLI management utility."""

from __future__ import annotations

import argparse
import json

from app import create_app, seed_database
from app.models import Achievement, Game, GameScore, User, Word
from app.services import LeaderboardService


def main() -> None:
    parser = argparse.ArgumentParser(description="WordVerse management CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-db", help="Initialize SQLite schema and seed offline datasets")
    sub.add_parser("stats", help="Print current SQLite record counts")
    sub.add_parser("refresh-leaderboards", help="Recompute materialized leaderboard snapshots")

    args = parser.parse_args()
    app = create_app()

    if args.command == "init-db":
        res = seed_database(app, include_demo_users=True)
        print(json.dumps(res, indent=2))
    elif args.command == "stats":
        with app.app_context():
            print(
                json.dumps(
                    {
                        "users": User.query.count(),
                        "words": Word.query.count(),
                        "games": Game.query.count(),
                        "achievements": Achievement.query.count(),
                        "scores": GameScore.query.count(),
                    },
                    indent=2,
                )
            )
    elif args.command == "refresh-leaderboards":
        with app.app_context():
            count = 0
            for period in ("global", "weekly", "monthly"):
                for metric in ("xp", "score", "win_rate", "streak"):
                    count += LeaderboardService.refresh_snapshot(period=period, metric=metric)
            print(f"Refreshed {count} materialized leaderboard entries.")


if __name__ == "__main__":
    main()
