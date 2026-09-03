"""Database backend selection helpers.

SQLite remains the local/default backend. PostgreSQL is selected only when a
supported DATABASE_URL is explicitly configured.
"""

from __future__ import annotations

import os
from urllib.parse import urlsplit


POSTGRESQL_SCHEMES = frozenset({"postgres", "postgresql"})


def detect_database_backend(database_url=None):
    """Return ``postgresql`` only for an explicit PostgreSQL URL."""
    value = (
        os.getenv("DATABASE_URL", "")
        if database_url is None
        else str(database_url)
    ).strip()

    if not value:
        return "sqlite"

    try:
        scheme = urlsplit(value).scheme.lower()
    except (TypeError, ValueError):
        return "sqlite"

    if scheme in POSTGRESQL_SCHEMES:
        return "postgresql"

    return "sqlite"


def configured_database_url():
    """Return the configured PostgreSQL URL without inventing a fallback."""
    value = os.getenv("DATABASE_URL", "").strip()
    return value or None