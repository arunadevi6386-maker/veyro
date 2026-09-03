#!/usr/bin/env python3
"""Run the full local suite with the disposable PostgreSQL target loaded safely."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from dotenv import dotenv_values


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main():
    values = dotenv_values(ROOT / ".env")
    test_url = values.get("TEST_POSTGRESQL_URL")
    if not test_url:
        raise SystemExit("Local dotenv TEST_POSTGRESQL_URL is required.")
    os.environ["TEST_POSTGRESQL_URL"] = test_url
    # This suite exercises its regular SQLite isolation by default; the
    # disposable URL is used only by the explicit PostgreSQL integration file.
    os.environ.pop("VEYRO_POSTGRESQL_POOL_SIZE", None)
    os.chdir(ROOT)
    arguments = sys.argv[1:] or ["-q"]
    if "-q" not in arguments:
        arguments.append("-q")
    raise SystemExit(pytest.main(arguments))


if __name__ == "__main__":
    main()
