"""Stage A PostgreSQL contracts use fakes or SQLite only; no server is required."""

import sqlite3

from services.database_compat import PostgreSQLConnectionAdapter, postgresql_sql
from services import postgresql_schema
from services.postgresql_schema import POSTGRESQL_SCHEMA_VERSION, POSTGRESQL_TABLE_ORDER
from tools.migrate_sqlite_to_postgresql import migrate


def test_postgresql_sql_translates_only_bind_markers_and_observed_sqlite_constructs():
    assert postgresql_sql("SELECT '?' AS literal, value FROM records WHERE id = ?") == "SELECT '?' AS literal, value FROM records WHERE id = %s"
    assert postgresql_sql("INSERT OR IGNORE INTO records (name) VALUES (?)") == "INSERT INTO records (name) VALUES (%s) ON CONFLICT DO NOTHING"
    assert postgresql_sql("BEGIN IMMEDIATE") == "BEGIN"
    assert postgresql_sql("SELECT datetime('now', ?), date(created_at), date(?)") == "SELECT (CURRENT_TIMESTAMP + %s::interval), (created_at)::date, (%s)::date"


def test_postgresql_adapter_translates_execute_and_exposes_connection_scoped_last_id():
    class Cursor:
        rowcount = 1
        def execute(self, sql, params=None): self.executed = (sql, params)
        def fetchone(self): return (41,)

    class Connection:
        def __init__(self): self.cursor = Cursor(); self.calls = []
        def execute(self, sql, params=None):
            self.calls.append((sql, params))
            return self.cursor

    raw = Connection()
    adapter = PostgreSQLConnectionAdapter(raw)
    cursor = adapter.execute("INSERT OR IGNORE INTO records (name) VALUES (?)", ("Veyro",))
    assert raw.calls[0] == ("INSERT INTO records (name) VALUES (%s) ON CONFLICT DO NOTHING", ("Veyro",))
    assert cursor.lastrowid == 41


def test_postgresql_schema_declares_every_runtime_table_and_no_sqlite_ddl():
    statements = tuple(
        statement
        for version in range(1, POSTGRESQL_SCHEMA_VERSION + 1)
        for statement in getattr(postgresql_schema, f"_VERSION_{version}_STATEMENTS")
    )
    ddl = "\n".join(statements).upper()
    for table in POSTGRESQL_TABLE_ORDER:
        assert f"CREATE TABLE IF NOT EXISTS {table}".upper() in ddl
    for forbidden in ("AUTOINCREMENT", "PRAGMA", "INSERT OR IGNORE", "BEGIN IMMEDIATE", "SQLITE_MASTER"):
        assert forbidden not in ddl


def test_sqlite_to_postgresql_dry_run_preserves_source_and_reports_counts(tmp_path):
    source_path = tmp_path / "source.db"
    source = sqlite3.connect(source_path)
    try:
        source.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT)")
        source.execute("INSERT INTO users (id, username) VALUES (7, 'owner')")
        source.commit()
    finally:
        source.close()

    result = migrate(source_path, "", dry_run=True)
    assert result["mode"] == "dry_run"
    assert result["source_counts"]["users"] == 1
    assert result["tables"]["users"] == {"source": 1, "inserted": 0, "skipped": 0}
    source = sqlite3.connect(source_path)
    try:
        assert source.execute("SELECT username FROM users WHERE id = 7").fetchone()[0] == "owner"
    finally:
        source.close()
