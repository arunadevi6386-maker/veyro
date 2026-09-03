#!/usr/bin/env python3
"""Explicit, local-only SQLite-to-PostgreSQL Veyro data migration utility."""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

# Direct `python tools/...` execution starts with `tools/` on sys.path; add
# only this repository root so the utility remains local and self-contained.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.database_compat import connect_postgresql
from services.postgresql_schema import POSTGRESQL_TABLE_ORDER, initialize_postgresql_schema


class MigrationError(RuntimeError):
    """Safe migration failure; caller output must never include target URL."""


def sqlite_table_columns(connection, table):
    return [row[1] for row in connection.execute(f'PRAGMA table_info("{table}")').fetchall()]


def source_counts(connection, tables=POSTGRESQL_TABLE_ORDER):
    existing = {
        row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
    }
    return {
        table: (connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0] if table in existing else 0)
        for table in tables
    }


def destination_counts(connection, tables=POSTGRESQL_TABLE_ORDER):
    return {table: connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0] for table in tables}


def copy_table(source, target, table, dry_run=False):
    columns = sqlite_table_columns(source, table)
    if not columns:
        return {"source": 0, "inserted": 0, "skipped": 0}
    rows = source.execute(f'SELECT {", ".join("\"" + name + "\"" for name in columns)} FROM "{table}"').fetchall()
    if dry_run:
        return {"source": len(rows), "inserted": 0, "skipped": 0}
    quoted = ", ".join('"' + name + '"' for name in columns)
    markers = ", ".join("%s" for _ in columns)
    statement = f'INSERT INTO "{table}" ({quoted}) VALUES ({markers}) ON CONFLICT DO NOTHING'
    inserted = 0
    for row in rows:
        cursor = target.execute(statement, tuple(row))
        inserted += max(0, cursor.rowcount or 0)
    return {"source": len(rows), "inserted": inserted, "skipped": len(rows) - inserted}


def synchronize_sequences(connection):
    """Advance every identity sequence after preserving SQLite integer IDs."""
    rows = connection.execute(
        """
        SELECT table_name, column_name
        FROM information_schema.columns
        WHERE table_schema = current_schema() AND is_identity = 'YES'
        ORDER BY table_name, ordinal_position
        """
    ).fetchall()
    synchronized = []
    for row in rows:
        # PostgreSQL compatibility rows are mappings that also support numeric
        # access. Iterating a mapping yields column names, so read values by
        # position instead of unpacking the row directly.
        table, column = row[0], row[1]
        qualified_table = '"' + str(table).replace('"', '""') + '"'
        qualified_column = '"' + str(column).replace('"', '""') + '"'
        sequence = connection.execute("SELECT pg_get_serial_sequence(%s, %s)", (table, column)).fetchone()[0]
        if sequence:
            connection.execute(
                f"SELECT setval(%s::regclass, COALESCE((SELECT MAX({qualified_column}) FROM {qualified_table}), 1), true)",
                (sequence,),
            )
            synchronized.append(f"{table}.{column}")
    return synchronized


def migrate(source_path, database_url, *, dry_run=True, acknowledge_target_empty=False, connector=None):
    source_file = Path(source_path).expanduser().resolve()
    if not source_file.is_file():
        raise MigrationError("SQLite source path does not exist.")
    if not database_url and not dry_run:
        raise MigrationError("PostgreSQL target is not configured.")
    source = sqlite3.connect(str(source_file))
    target = None
    started = time.monotonic()
    try:
        source.execute("PRAGMA foreign_keys = ON")
        counts_before = source_counts(source)
        if dry_run:
            return {
                "mode": "dry_run", "source_counts": counts_before,
                "destination_counts": None, "tables": {table: {"source": count, "inserted": 0, "skipped": 0} for table, count in counts_before.items()},
                "duration_ms": round((time.monotonic() - started) * 1000),
            }
        target = connect_postgresql(database_url, connector=connector)
        initialize_postgresql_schema(target)
        before = destination_counts(target)
        if any(before.values()) and not acknowledge_target_empty:
            raise MigrationError("Target contains data; rerun only with explicit acknowledgement after review.")
        target.execute("BEGIN")
        # SQLite's CURRENT_TIMESTAMP text is UTC but timezone-naive.  Pin the
        # migration transaction to UTC so PostgreSQL TIMESTAMPTZ columns retain
        # the same instant regardless of the server/session default timezone.
        target.execute("SET LOCAL TIME ZONE 'UTC'")
        table_results = {table: copy_table(source, target, table) for table in POSTGRESQL_TABLE_ORDER}
        sequences = synchronize_sequences(target)
        after = destination_counts(target)
        target.commit()
        mismatches = {
            table: {"source": result["source"], "destination": after[table]}
            for table, result in table_results.items() if result["source"] != after[table]
        }
        return {
            "mode": "apply", "source_counts": counts_before, "destination_counts": after,
            "tables": table_results, "mismatches": mismatches, "sequences": sequences,
            "duration_ms": round((time.monotonic() - started) * 1000),
        }
    except MigrationError:
        if target: target.rollback()
        raise
    except Exception as error:
        if target: target.rollback()
        raise MigrationError("SQLite-to-PostgreSQL migration failed; source data was not modified.") from error
    finally:
        source.close()
        if target: target.close()


def main():
    parser = argparse.ArgumentParser(description="Local-only Veyro SQLite-to-PostgreSQL migration")
    parser.add_argument("--source-sqlite", required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--acknowledge-target-data", action="store_true")
    args = parser.parse_args()
    if args.dry_run == args.apply:
        raise SystemExit("Choose exactly one of --dry-run or --apply.")
    result = migrate(
        args.source_sqlite, os.getenv("DATABASE_URL", ""), dry_run=args.dry_run,
        acknowledge_target_empty=args.acknowledge_target_data,
    )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
