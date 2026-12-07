"""Start WordVerse locally in a background thread and verify live HTTP responses."""

from __future__ import annotations

import re
import sys
import threading
import time
import urllib.request
from pathlib import Path

from werkzeug.serving import make_server

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app, seed_database


def main() -> None:
    app = create_app("development")
    seed_database(app, include_demo_users=True)

    server = make_server("127.0.0.1", 5055, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    time.sleep(0.4)

    try:
        base = "http://127.0.0.1:5055"
        for route in ("/", "/games", "/about", "/help", "/leaderboard/", "/achievements/", "/auth/login", "/auth/register"):
            with urllib.request.urlopen(base + route, timeout=5) as resp:
                assert resp.status == 200, f"Unexpected status {resp.status} for {route}"
                body = resp.read().decode("utf-8", errors="replace")
                assert "WordVerse" in body
                print(f"GET {route} -> {resp.status} OK ({len(body)} bytes)")

        # Check static vendored assets and custom CSS/JS load
        for asset in (
            "/static/vendor/bootstrap/bootstrap.min.css",
            "/static/css/theme.css",
            "/static/css/games.css",
            "/static/js/sound.js",
            "/static/js/game_shell.js",
            "/static/img/avatars/owl_scholar.svg",
        ):
            with urllib.request.urlopen(base + asset, timeout=5) as resp:
                assert resp.status == 200, f"Asset failed: {asset}"
        print("All static assets & avatars verified 200 OK.")
    finally:
        server.shutdown()
        thread.join(timeout=2)


if __name__ == "__main__":
    main()
