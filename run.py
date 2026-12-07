"""Application entry point for running WordVerse locally."""

from __future__ import annotations

import os
from pathlib import Path

from app import create_app, seed_database

app = create_app()

# Auto-seed on first startup if database file is absent or empty
with app.app_context():
    db_path = Path(app.config["INSTANCE_DIR"]) / "wordverse.db"
    if not db_path.exists():
        seed_database(app, include_demo_users=True)

if __name__ == "__main__":
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    port = int(os.environ.get("FLASK_PORT", "5000"))
    app.run(host=host, port=port, debug=app.config.get("DEBUG", False))
