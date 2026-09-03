"""Unit tests for the Stage 2 compatibility boundary; no PostgreSQL server."""

import sqlite3

import pytest

import database
from services.database_compat import (
    CompatibilityRow,
    DatabaseCompatibilityError,
    PostgreSQLConnectionUnavailable,
    PostgreSQLConnectionPool,
    PostgreSQLDriverUnavailable,
    connect_postgresql,
    inserted_id_from_returning,
    load_postgresql_driver,
    open_database_connection,
    postgresql_compat_row,
    write_transaction,
)


def test_sqlite_connection_keeps_foreign_keys_and_row_behavior(tmp_path):
    connection = open_database_connection(
        "sqlite", database_path=str(tmp_path / "veyro.db"), sqlite_busy_timeout_seconds=1
    )
    try:
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        connection.execute("CREATE TABLE records (id INTEGER PRIMARY KEY, name TEXT)")
        connection.execute("INSERT INTO records (name) VALUES (?)", ("Veyro",))
        connection.row_factory = sqlite3.Row
        row = connection.execute("SELECT id, name FROM records").fetchone()
        assert row[0] == 1
        assert row["name"] == "Veyro"
        assert dict(row) == {"id": 1, "name": "Veyro"}
    finally:
        connection.close()


def test_sqlite_connection_does_not_load_postgresql_driver(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "services.database_compat.importlib.import_module",
        lambda _name: pytest.fail("PostgreSQL driver was loaded for SQLite"),
    )
    connection = open_database_connection("sqlite", database_path=str(tmp_path / "veyro.db"))
    connection.close()


def test_postgresql_driver_loading_is_lazy_and_safe(monkeypatch):
    def missing_driver(_name):
        raise ImportError("driver unavailable")

    monkeypatch.setattr("services.database_compat.importlib.import_module", missing_driver)
    with pytest.raises(PostgreSQLDriverUnavailable) as error:
        load_postgresql_driver()
    assert "driver unavailable" not in str(error.value)


def test_postgresql_connection_error_hides_connection_diagnostics():
    database_url = "postgresql://example.invalid/veyro"
    diagnostic = "connector diagnostic that must not reach callers"

    def unavailable_connector(*_args, **_kwargs):
        raise RuntimeError(diagnostic)

    with pytest.raises(PostgreSQLConnectionUnavailable) as error:
        connect_postgresql(database_url, connector=unavailable_connector)
    assert diagnostic not in str(error.value)


def test_postgresql_pool_returns_a_clean_exclusive_lease(monkeypatch):
    created = []

    class RawConnection:
        def __init__(self):
            self.rollbacks = 0
            self.closed = False

        def rollback(self):
            self.rollbacks += 1

        def close(self):
            self.closed = True

    class Driver:
        @staticmethod
        def connect(*_args, **_kwargs):
            connection = RawConnection()
            created.append(connection)
            return connection

    monkeypatch.setattr("services.database_compat.load_postgresql_driver", lambda: Driver())
    pool = PostgreSQLConnectionPool("postgresql://example.invalid/veyro", max_size=1)

    first = pool.acquire()
    first.close()
    second = pool.acquire()

    assert len(created) == 1
    assert first._connection is second._connection
    assert created[0].rollbacks == 1
    assert created[0].closed is False
    second.close()


def test_postgresql_mock_receives_no_sqlite_pragma():
    calls = []

    class FakeConnection:
        def execute(self, *args, **kwargs):
            calls.append((args, kwargs))

    def fake_connector(*_args, **_kwargs):
        return FakeConnection()

    connection = open_database_connection(
        "postgresql",
        database_url="postgresql://example.invalid/veyro",
        postgresql_connector=fake_connector,
    )
    assert calls == []
    connection.execute("SELECT 1")
    assert calls == [(("SELECT 1",), {})]


def test_postgresql_row_factory_supports_mapping_and_numeric_access():
    class Column:
        name = "id"

    class Cursor:
        description = (Column(), "name")

    row = postgresql_compat_row(Cursor())((7, "Veyro"))
    assert isinstance(row, CompatibilityRow)
    assert row[0] == 7
    assert row["name"] == "Veyro"
    assert dict(row) == {"id": 7, "name": "Veyro"}


def test_transactions_keep_sqlite_locking_and_use_plain_postgresql_begin():
    class FakeConnection:
        def __init__(self):
            self.statements = []
            self.commits = 0

        def execute(self, statement):
            self.statements.append(statement)

        def commit(self):
            self.commits += 1

        def rollback(self):
            pytest.fail("unexpected rollback")

    sqlite_connection = FakeConnection()
    with write_transaction(sqlite_connection, "sqlite"):
        pass
    postgresql_connection = FakeConnection()
    with write_transaction(postgresql_connection, "postgresql"):
        pass

    assert sqlite_connection.statements == ["BEGIN IMMEDIATE"]
    assert postgresql_connection.statements == ["BEGIN"]
    assert sqlite_connection.commits == postgresql_connection.commits == 1


def test_returning_id_requires_an_explicit_returned_row():
    class Cursor:
        def fetchone(self):
            return (9,)

    assert inserted_id_from_returning(Cursor()) == 9


def test_invalid_backend_fails_without_attempting_a_connection():
    with pytest.raises(DatabaseCompatibilityError, match="Unsupported database backend"):
        open_database_connection("unsupported")


# Stage 3 connection and query tests use mocks only; no PostgreSQL server is used.
def test_database_connect_db_keeps_sqlite_foreign_keys_and_busy_timeout(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_BACKEND", "sqlite")
    monkeypatch.setattr(database, "DATABASE_URL", None)
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "veyro.db"))
    monkeypatch.setattr(database, "SQLITE_BUSY_TIMEOUT_SECONDS", 2)

    connection = database.connect_db()
    try:
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert connection.execute("PRAGMA busy_timeout").fetchone()[0] == 2000
    finally:
        connection.close()


def test_database_connect_db_routes_explicit_postgresql_to_compat_factory(monkeypatch):
    calls = []
    expected_connection = object()

    def fake_open_database_connection(*args, **kwargs):
        calls.append((args, kwargs))
        return expected_connection

    monkeypatch.setattr(database, "DATABASE_BACKEND", "postgresql")
    monkeypatch.setattr(database, "DATABASE_URL", "postgresql://example.invalid/veyro")
    monkeypatch.setattr(database, "open_database_connection", fake_open_database_connection)

    assert database.connect_db() is expected_connection
    assert calls == [
        (
            ("postgresql",),
            {
                "database_path": database.DATABASE,
                "database_url": "postgresql://example.invalid/veyro",
                "sqlite_busy_timeout_seconds": database.SQLITE_BUSY_TIMEOUT_SECONDS,
            },
        )
    ]


def test_explicit_postgresql_failure_does_not_fall_back_to_sqlite(monkeypatch):
    def unavailable(*_args, **_kwargs):
        raise PostgreSQLConnectionUnavailable("PostgreSQL database connection is unavailable.")

    monkeypatch.setattr(database, "DATABASE_BACKEND", "postgresql")
    monkeypatch.setattr(database, "DATABASE_URL", "postgresql://example.invalid/veyro")
    monkeypatch.setattr(database, "open_database_connection", unavailable)

    with pytest.raises(PostgreSQLConnectionUnavailable):
        database.connect_db()


def test_selected_postgresql_with_missing_driver_fails_safely(monkeypatch):
    def missing_driver(_name):
        raise ImportError("driver unavailable")

    monkeypatch.setattr("services.database_compat.importlib.import_module", missing_driver)
    with pytest.raises(PostgreSQLDriverUnavailable) as error:
        open_database_connection(
            "postgresql", database_url="postgresql://example.invalid/veyro"
        )
    assert "example.invalid" not in str(error.value)


def test_postgresql_readiness_is_explicitly_application_ready_after_schema_completion(monkeypatch):
    initialized = []

    class Connection:
        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    connection = Connection()
    monkeypatch.setattr(database, "DATABASE_BACKEND", "postgresql")
    monkeypatch.setattr(database, "connect_db", lambda: connection)
    monkeypatch.setattr(
        database,
        "initialize_postgresql_schema",
        lambda value: initialized.append(value),
    )
    monkeypatch.setattr("services.admin_repository.migrate_admin_schema", lambda: None)
    assert database.database_backend_readiness() == {
        "backend": "postgresql",
        "connection_layer_configured": True,
        "application_ready": True,
        "reason": "PostgreSQL schema initialization is required before serving requests.",
    }
    database.init_db()
    assert initialized == [connection]
    assert connection.closed is True


@pytest.mark.parametrize(
    ("backend", "expected_sql"),
    [
        ("sqlite", database.SQLITE_CONVERSATION_TITLE_QUERY),
        ("postgresql", database.POSTGRESQL_CONVERSATION_TITLE_QUERY),
    ],
)
def test_get_conversation_title_uses_explicit_dialect_sql(monkeypatch, backend, expected_sql):
    row = CompatibilityRow({"title": "New Chat"})

    class Cursor:
        def __init__(self):
            self.executed = None

        def execute(self, sql, params):
            self.executed = (sql, params)

        def fetchone(self):
            return row

    class Connection:
        def __init__(self):
            self.cursor_instance = Cursor()
            self.closed = False

        def cursor(self):
            return self.cursor_instance

        def close(self):
            self.closed = True

    connection = Connection()
    monkeypatch.setattr(database, "DATABASE_BACKEND", backend)
    monkeypatch.setattr(database, "connect_db", lambda: connection)

    assert database.get_conversation_title(42) == "New Chat"
    assert row[0] == "New Chat"
    assert row["title"] == "New Chat"
    assert dict(row) == {"title": "New Chat"}
    assert connection.cursor_instance.executed == (expected_sql, (42,))
    assert connection.closed is True
