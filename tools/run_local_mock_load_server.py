"""Start a local-only deterministic-provider Veyro load target.

This wrapper intentionally loads repository dotenv values in its own process,
then selects the disposable PostgreSQL target.  It never prints connection
configuration and refuses to listen unless that target is ``veyro_test``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import dotenv_values


def main():
    root = Path(__file__).resolve().parents[1]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    values = dotenv_values(root / ".env")
    database_url = str(values.get("TEST_POSTGRESQL_URL") or "").strip()
    if not database_url:
        raise SystemExit("Disposable PostgreSQL configuration is unavailable.")

    os.environ.update({key: str(value) for key, value in values.items() if value is not None})
    os.environ["DATABASE_URL"] = database_url
    os.environ["VEYRO_LOAD_TEST_MODE"] = "1"
    os.environ["VEYRO_LOAD_TEST_ACK"] = "I_UNDERSTAND_MOCK_PROVIDER"
    os.environ.setdefault("PORT", "8000")

    from database import connect_db

    connection = connect_db()
    try:
        if connection.execute("SELECT current_database()").fetchone()[0] != "veyro_test":
            raise SystemExit("Load target is not the disposable database.")
    finally:
        connection.close()

    from app import app

    app.run(host="127.0.0.1", port=int(os.environ["PORT"]), threaded=True, use_reloader=False)


if __name__ == "__main__":
    main()
