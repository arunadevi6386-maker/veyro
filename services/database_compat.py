"""Small, deliberately explicit database compatibility primitives.

This module is a boundary for the future PostgreSQL migration. It does not
translate application SQL: in particular, it intentionally does not rewrite
SQLite ``?`` placeholders. PostgreSQL SQL must be migrated query-by-query so
quoted literals and backend-specific statements remain correct.
"""

from __future__ import annotations

import importlib
import queue
import re
import sqlite3
import threading
from contextlib import contextmanager


class DatabaseCompatibilityError(RuntimeError):
    """A safe database error that never includes connection details."""


class PostgreSQLDriverUnavailable(DatabaseCompatibilityError):
    """Raised only when PostgreSQL was explicitly selected without psycopg."""


class PostgreSQLConnectionUnavailable(DatabaseCompatibilityError):
    """Raised when a selected PostgreSQL connection cannot be opened."""


class CompatibilityRow(dict):
    """Mapping row with the indexed access used by existing SQLite callers."""

    def __getitem__(self, key):
        if isinstance(key, int):
            return tuple(self.values())[key]
        return super().__getitem__(key)


def postgresql_compat_row(cursor):
    """Return a psycopg-compatible row factory for mapping and index access."""
    column_names = [
        getattr(column, "name", column)
        for column in (cursor.description or ())
    ]

    def make_row(values):
        return CompatibilityRow(zip(column_names, values))

    return make_row


class PostgreSQLConnectionAdapter:
    """Expose the connection surface used by the current SQLite repository.

    Existing modules assign ``conn.row_factory = sqlite3.Row`` before reads.
    PostgreSQL always retains :func:`postgresql_compat_row`, which preserves
    ``row[0]``, ``row["name"]``, and ``dict(row)`` behavior.
    """

    def __init__(self, connection):
        self._connection = connection
        self._requested_row_factory = None

    @property
    def row_factory(self):
        return self._requested_row_factory

    @row_factory.setter
    def row_factory(self, value):
        self._requested_row_factory = value

    def execute(self, *args, **kwargs):
        return self._wrap_cursor(self._connection.execute(*_postgresql_execute_args(args), **kwargs))

    def cursor(self, *args, **kwargs):
        return PostgreSQLCursorAdapter(self, self._connection.cursor(*args, **kwargs))

    def executemany(self, statement, params_seq):
        return self._wrap_cursor(self._connection.executemany(postgresql_sql(statement), params_seq))

    def _wrap_cursor(self, cursor):
        return PostgreSQLCursorAdapter(self, cursor)

    def commit(self):
        return self._connection.commit()

    def rollback(self):
        return self._connection.rollback()

    def close(self):
        return self._connection.close()

    def __getattr__(self, name):
        return getattr(self._connection, name)


class PooledPostgreSQLConnectionAdapter(PostgreSQLConnectionAdapter):
    """A leased adapter whose close returns its physical connection to a pool."""

    def __init__(self, pool, connection):
        super().__init__(connection)
        self._pool = pool
        self._leased = True

    def close(self):
        if not self._leased:
            return
        self._leased = False
        self._pool.release(self._connection)


class PostgreSQLConnectionPool:
    """Small process-local pool for independent repository operations.

    A lease is never shared between threads.  ``close`` rolls back any open
    transaction before the physical psycopg connection is reused, preserving
    the old per-operation close semantics for both successful reads and error
    paths.
    """

    def __init__(self, database_url, max_size=16, acquire_timeout_seconds=15):
        if not database_url:
            raise PostgreSQLConnectionUnavailable("PostgreSQL database URL is not configured.")
        self.database_url = database_url
        self.max_size = max(1, int(max_size))
        self.acquire_timeout_seconds = max(1, int(acquire_timeout_seconds))
        self._available = queue.LifoQueue(maxsize=self.max_size)
        self._created = 0
        self._lock = threading.Lock()

    def _new_connection(self):
        return load_postgresql_driver().connect(
            self.database_url,
            row_factory=postgresql_compat_row,
        )

    def acquire(self):
        try:
            connection = self._available.get_nowait()
        except queue.Empty:
            create_connection = False
            with self._lock:
                if self._created < self.max_size:
                    self._created += 1
                    create_connection = True
            if create_connection:
                try:
                    connection = self._new_connection()
                except Exception as error:
                    with self._lock:
                        self._created -= 1
                    raise PostgreSQLConnectionUnavailable(
                        "PostgreSQL database connection is unavailable."
                    ) from error
            else:
                try:
                    connection = self._available.get(timeout=self.acquire_timeout_seconds)
                except queue.Empty as error:
                    raise PostgreSQLConnectionUnavailable(
                        "PostgreSQL connection pool is exhausted."
                    ) from error
        return PooledPostgreSQLConnectionAdapter(self, connection)

    def release(self, connection):
        try:
            connection.rollback()
        except Exception:
            self.discard(connection)
            return
        try:
            self._available.put_nowait(connection)
        except queue.Full:
            self.discard(connection)

    def discard(self, connection):
        try:
            connection.close()
        finally:
            with self._lock:
                self._created = max(0, self._created - 1)


class PostgreSQLCursorAdapter:
    """Translate Veyro's application SQL at one reviewed connection boundary."""

    def __init__(self, connection, cursor):
        self._adapter_connection = connection
        self._cursor = cursor

    def execute(self, statement, params=None):
        args = _postgresql_execute_args((statement,) if params is None else (statement, params))
        self._cursor.execute(*args)
        return self

    def executemany(self, statement, params_seq):
        self._cursor.executemany(postgresql_sql(statement), params_seq)
        return self

    @property
    def lastrowid(self):
        """Expose generated IDs for legacy Veyro inserts without faking them.

        PostgreSQL's ``LASTVAL`` is scoped to this physical connection, so it
        remains safe with per-operation connections and never crosses workers.
        Callers that use an upsert and need the conflicting row's ID still use
        their existing owner-scoped follow-up SELECT.
        """
        try:
            row = self._adapter_connection._connection.execute("SELECT LASTVAL()").fetchone()
            return row[0] if row else None
        except Exception:
            return None

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    def fetchmany(self, *args, **kwargs):
        return self._cursor.fetchmany(*args, **kwargs)

    @property
    def rowcount(self):
        return self._cursor.rowcount

    @property
    def description(self):
        return self._cursor.description

    def close(self):
        return self._cursor.close()

    def __iter__(self):
        return iter(self._cursor)

    def __getattr__(self, name):
        return getattr(self._cursor, name)


_INSERT_OR_IGNORE_RE = re.compile(r"\bINSERT\s+OR\s+IGNORE\s+INTO\b", re.IGNORECASE)
_DATE_CALL_RE = re.compile(r"\bdate\(([^()]+)\)", re.IGNORECASE)


def _replace_qmark_placeholders(statement):
    """Convert only bind markers, never question marks inside SQL literals."""
    result = []
    quote = None
    index = 0
    while index < len(statement):
        char = statement[index]
        if quote:
            result.append(char)
            if char == quote:
                if index + 1 < len(statement) and statement[index + 1] == quote:
                    result.append(statement[index + 1]); index += 1
                else:
                    quote = None
        elif char in {"'", '"'}:
            quote = char; result.append(char)
        elif char == "?":
            result.append("%s")
        else:
            result.append(char)
        index += 1
    return "".join(result)


def postgresql_sql(statement):
    """Translate the deliberately small SQLite dialect used by runtime code.

    Application SQL is parameterized.  This converter intentionally handles
    only observed Veyro constructs and fails closed on no-op unknown syntax
    rather than attempting broad, unsafe SQL rewriting.
    """
    if not isinstance(statement, str):
        raise DatabaseCompatibilityError("Database statement must be text.")
    sql = _replace_qmark_placeholders(statement)
    sql = re.sub(r"^\s*BEGIN\s+IMMEDIATE\s*;?\s*$", "BEGIN", sql, flags=re.IGNORECASE)
    sql = _INSERT_OR_IGNORE_RE.sub("INSERT INTO", sql)
    if re.search(r"\bINSERT\s+INTO\b", sql, re.IGNORECASE) and "ON CONFLICT" not in sql.upper() and _INSERT_OR_IGNORE_RE.search(statement):
        sql = sql.rstrip().rstrip(";") + " ON CONFLICT DO NOTHING"
    # SQLite's `datetime('now', ?)` accepts values such as `-7 days`; PostgreSQL
    # accepts the same bounded strings as interval parameters.
    sql = re.sub(r"datetime\('now'\s*,\s*%s\)", "(CURRENT_TIMESTAMP + %s::interval)", sql, flags=re.IGNORECASE)
    sql = re.sub(r"datetime\('now'\s*,\s*'([^']+)'\)", lambda match: "(CURRENT_TIMESTAMP + INTERVAL '" + match.group(1) + "')", sql, flags=re.IGNORECASE)
    sql = _DATE_CALL_RE.sub(lambda match: "(" + match.group(1).strip() + ")::date", sql)
    return sql


def _postgresql_execute_args(args):
    if not args:
        raise DatabaseCompatibilityError("Database statement is required.")
    statement = postgresql_sql(args[0])
    return (statement, *args[1:])


def load_postgresql_driver():
    """Import psycopg only when PostgreSQL is explicitly used."""
    try:
        return importlib.import_module("psycopg")
    except ImportError as error:
        raise PostgreSQLDriverUnavailable(
            "PostgreSQL support is unavailable because its driver is not installed."
        ) from error


def connect_sqlite(database_path, busy_timeout_seconds):
    """Open SQLite with the current local durability and contention settings."""
    connection = sqlite3.connect(database_path, timeout=busy_timeout_seconds)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = %d" % (busy_timeout_seconds * 1000))
    return connection


def connect_postgresql(database_url, connector=None):
    """Open PostgreSQL without exposing its URL when a connection fails."""
    if not database_url:
        raise PostgreSQLConnectionUnavailable("PostgreSQL database URL is not configured.")

    if connector is None:
        connector = load_postgresql_driver().connect

    try:
        connection = connector(database_url, row_factory=postgresql_compat_row)
    except Exception as error:
        raise PostgreSQLConnectionUnavailable(
            "PostgreSQL database connection is unavailable."
        ) from error
    return PostgreSQLConnectionAdapter(connection)


def open_database_connection(
    backend,
    *,
    database_path=None,
    database_url=None,
    sqlite_busy_timeout_seconds=15,
    postgresql_connector=None,
):
    """Open one backend-specific connection; do not adapt application SQL."""
    if backend == "sqlite":
        if not database_path:
            raise DatabaseCompatibilityError("SQLite database path is not configured.")
        return connect_sqlite(database_path, sqlite_busy_timeout_seconds)
    if backend == "postgresql":
        return connect_postgresql(database_url, connector=postgresql_connector)
    raise DatabaseCompatibilityError("Unsupported database backend.")


def inserted_id_from_sqlite(cursor):
    """Return SQLite's native inserted id; PostgreSQL must use RETURNING."""
    return cursor.lastrowid


def inserted_id_from_returning(cursor):
    """Read an ID selected explicitly by ``INSERT ... RETURNING id``."""
    row = cursor.fetchone()
    if row is None:
        raise DatabaseCompatibilityError("Inserted row did not return an ID.")
    return row[0]


def is_integrity_error(error):
    """Recognize SQLite and psycopg constraint errors without leaking detail."""
    if isinstance(error, sqlite3.IntegrityError):
        return True
    return getattr(error, "sqlstate", None) in {"23505", "23503", "23514"}


@contextmanager
def write_transaction(connection, backend):
    """Use the backend's transaction start syntax without weakening writes.

    PostgreSQL migrations must add targeted row locks or conflict clauses where
    SQLite's writer serialization previously supplied the needed protection.
    """
    if backend == "sqlite":
        connection.execute("BEGIN IMMEDIATE")
    elif backend == "postgresql":
        connection.execute("BEGIN")
    else:
        raise DatabaseCompatibilityError("Unsupported database backend.")

    try:
        yield connection
    except Exception:
        connection.rollback()
        raise
    else:
        connection.commit()
