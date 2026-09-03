#!/usr/bin/env python3
"""Start local WSL Gunicorn with the repository dotenv loaded explicitly.

This wrapper intentionally selects only the local application PostgreSQL
database and forces Veyro's gated deterministic provider.  It never prints a
dotenv value and exists because external worker shells do not reliably inherit
the VS Code terminal environment.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import dotenv_values, load_dotenv


ROOT = Path(__file__).resolve().parents[1]
DOTENV_PATH = ROOT / ".env"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main():
    values = dotenv_values(DOTENV_PATH)
    database_url = values.get("DATABASE_URL")
    if not database_url:
        raise SystemExit("Local dotenv DATABASE_URL is required.")

    # Load normal local configuration without allowing an inherited shell URL
    # to choose a different database.  The application target is checked below.
    load_dotenv(DOTENV_PATH, override=False)
    os.environ["DATABASE_URL"] = database_url
    os.environ["VEYRO_LOAD_TEST_MODE"] = "1"
    os.environ["VEYRO_LOAD_TEST_ACK"] = "I_UNDERSTAND_MOCK_PROVIDER"
    # Two workers with eight threads each need no more than one idle-or-active
    # lease per thread in a process.  This avoids repeated WSL-to-Windows
    # PostgreSQL handshakes without permitting unbounded connection growth.
    os.environ.setdefault("VEYRO_POSTGRESQL_POOL_SIZE", "16")

    from services.database_backend import detect_database_backend
    from services.database_compat import connect_postgresql

    if detect_database_backend(database_url) != "postgresql":
        raise SystemExit("Local load target must use PostgreSQL.")
    connection = connect_postgresql(database_url)
    try:
        target = connection.execute("SELECT current_database()").fetchone()[0]
    finally:
        connection.close()
    if target != "veyro_local":
        raise SystemExit("Local load target is not the approved application database.")

    print("Local mock Gunicorn target verified: PostgreSQL application database.")
    os.chdir(ROOT)
    os.execvp(
        sys.executable,
        [sys.executable, "-m", "gunicorn", "--config", "gunicorn.conf.py", "app:app"],
    )


if __name__ == "__main__":
    main()
