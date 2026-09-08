"""Opt-in integration coverage for a disposable local PostgreSQL database.

These tests intentionally read only TEST_POSTGRESQL_URL.  They never use the
application DATABASE_URL and skip in ordinary SQLite development.
"""

from __future__ import annotations

import os
import uuid

import pytest


TEST_POSTGRESQL_URL = os.getenv("TEST_POSTGRESQL_URL", "").strip()
if not TEST_POSTGRESQL_URL:
    pytest.skip(
        "TEST_POSTGRESQL_URL is required for disposable PostgreSQL integration tests.",
        allow_module_level=True,
    )

import database
from services import admin_repository
from services.database_backend import detect_database_backend
from services.database_compat import PostgreSQLConnectionPool, open_database_connection
from services.postgresql_schema import (
    POSTGRESQL_SCHEMA_VERSION,
    _VERSION_1_STATEMENTS,
    initialize_postgresql_schema,
)


def _connection():
    return open_database_connection("postgresql", database_url=TEST_POSTGRESQL_URL)


def _category(prefix):
    return f"{prefix}-{uuid.uuid4().hex}"[:64]


def _cleanup_category(category):
    connection = _connection()
    try:
        connection.execute(
            "DELETE FROM attachment_validation_events WHERE category = %s",
            (category,),
        )
        connection.commit()
    finally:
        connection.close()


def test_real_postgresql_connection_commit_rollback_and_safe_error():
    assert detect_database_backend(TEST_POSTGRESQL_URL) == "postgresql"
    connection = _connection()
    committed_category = _category("stage5-commit")
    rolled_back_category = _category("stage5-rollback")
    try:
        initialize_postgresql_schema(connection)
        connection.execute(
            """
            INSERT INTO attachment_validation_events
            (result, category, attachment_count)
            VALUES ('rejected', %s, %s)
            """,
            (committed_category, 1),
        )
        connection.commit()
        assert connection.execute(
            "SELECT COUNT(*) FROM attachment_validation_events WHERE category = %s",
            (committed_category,),
        ).fetchone()[0] == 1

        connection.execute("BEGIN")
        connection.execute(
            """
            INSERT INTO attachment_validation_events
            (result, category, attachment_count)
            VALUES ('rejected', %s, %s)
            """,
            (rolled_back_category, 1),
        )
        connection.rollback()
        assert connection.execute(
            "SELECT COUNT(*) FROM attachment_validation_events WHERE category = %s",
            (rolled_back_category,),
        ).fetchone()[0] == 0

        with pytest.raises(Exception) as error:
            connection.execute("SELECT * FROM stage5_missing_table")
        assert TEST_POSTGRESQL_URL not in str(error.value)
        connection.rollback()
    finally:
        connection.close()
        _cleanup_category(committed_category)
        _cleanup_category(rolled_back_category)


def test_real_postgresql_pool_lease_rolls_back_before_the_next_request():
    """A reused physical connection must not carry prior request state forward."""
    category = _category("stage5-pool-isolation")
    pool = PostgreSQLConnectionPool(TEST_POSTGRESQL_URL, max_size=1)
    first = pool.acquire()
    try:
        initialize_postgresql_schema(first)
        first.execute(
            """
            INSERT INTO attachment_validation_events
            (result, category, attachment_count)
            VALUES ('rejected', %s, %s)
            """,
            (category, 1),
        )
        # Deliberately do not commit: close() returns the lease and must reset it.
    finally:
        first.close()

    second = pool.acquire()
    try:
        assert second.execute(
            "SELECT COUNT(*) FROM attachment_validation_events WHERE category = %s",
            (category,),
        ).fetchone()[0] == 0
    finally:
        second.close()


def test_real_postgresql_bootstrap_catalog_and_idempotency():
    connection = _connection()
    preserved_category = _category("stage5-preserve")
    try:
        first = initialize_postgresql_schema(connection)
        connection.execute(
            """
            INSERT INTO attachment_validation_events
            (result, category, attachment_count)
            VALUES ('rejected', %s, %s)
            """,
            (preserved_category, 3),
        )
        connection.commit()
        second = initialize_postgresql_schema(connection)

        assert first == second == {
            "connection_ready": True,
            "schema_version": POSTGRESQL_SCHEMA_VERSION,
            "full_application_sql_ready": True,
        }
        assert connection.execute(
            "SELECT schema_version FROM veyro_postgresql_schema_meta WHERE id = %s",
            (1,),
        ).fetchone()[0] == POSTGRESQL_SCHEMA_VERSION
        assert connection.execute(
            "SELECT COUNT(*) FROM attachment_validation_events WHERE category = %s",
            (preserved_category,),
        ).fetchone()[0] == 1

        columns = {
            row[0]: row
            for row in connection.execute(
                """
                SELECT column_name, is_nullable, column_default, is_identity
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = %s
                """,
                ("attachment_validation_events",),
            ).fetchall()
        }
        assert columns["id"][3] == "YES"
        assert columns["result"][1] == "NO"
        assert columns["category"][1] == "NO"
        assert columns["attachment_count"][1] == "NO"
        assert columns["attachment_count"][2] is not None
        assert columns["created_at"][1] == "NO"
        assert connection.execute(
            """
            SELECT 1 FROM pg_indexes
            WHERE schemaname = current_schema()
              AND tablename = %s
              AND indexname = %s
            """,
            ("attachment_validation_events", "idx_attachment_events_created_result"),
        ).fetchone()
        ddl = "\n".join(_VERSION_1_STATEMENTS).upper()
        assert "DROP " not in ddl
        assert "TRUNCATE " not in ddl
        assert "PRAGMA" not in ddl
    finally:
        connection.close()
        _cleanup_category(preserved_category)


def test_real_attachment_rejection_round_trip_returns_unique_ids(monkeypatch):
    captured_ids = []
    first_category = _category("stage5-event")
    second_category = _category("stage5-event")
    original_inserted_id_from_returning = admin_repository.inserted_id_from_returning

    def capture_inserted_id(cursor):
        value = original_inserted_id_from_returning(cursor)
        captured_ids.append(value)
        return value

    monkeypatch.setattr(database, "DATABASE_BACKEND", "postgresql")
    monkeypatch.setattr(database, "DATABASE_URL", TEST_POSTGRESQL_URL)
    monkeypatch.setattr(admin_repository, "inserted_id_from_returning", capture_inserted_id)
    try:
        connection = _connection()
        try:
            initialize_postgresql_schema(connection)
        finally:
            connection.close()

        admin_repository.record_attachment_rejection(first_category, 2)
        admin_repository.record_attachment_rejection(second_category, 4)
        assert len(captured_ids) == 2
        assert captured_ids[0] != captured_ids[1]

        connection = _connection()
        try:
            rows = connection.execute(
                """
                SELECT category, attachment_count, created_at
                FROM attachment_validation_events
                WHERE category IN (%s, %s)
                ORDER BY category
                """,
                (first_category, second_category),
            ).fetchall()
            assert {(row[0], row[1]) for row in rows} == {
                (first_category, 2),
                (second_category, 4),
            }
            assert all(row[2] is not None for row in rows)
        finally:
            connection.close()
    finally:
        _cleanup_category(first_category)
        _cleanup_category(second_category)


def test_real_postgresql_admin_health_summary_is_safe(monkeypatch):
    """The protected admin health summary must work with compatibility rows."""
    monkeypatch.setattr(database, "DATABASE_BACKEND", "postgresql")
    monkeypatch.setattr(database, "DATABASE_URL", TEST_POSTGRESQL_URL)

    from services.admin_analytics import system_health

    health = system_health()
    assert health["database"]["connected"] is True
    assert health["database"]["backend"] == "postgresql"
    assert health["database"]["schema"]["version"] >= 1
    assert health["runtime_window"]["scope"] == "single_process_bounded_window"
    assert TEST_POSTGRESQL_URL not in str(health)


def test_real_postgresql_topbar_preferences_are_owner_scoped(monkeypatch):
    monkeypatch.setattr(database, "DATABASE_BACKEND", "postgresql")
    monkeypatch.setattr(database, "DATABASE_URL", TEST_POSTGRESQL_URL)
    connection = _connection()
    try:
        initialize_postgresql_schema(connection)
    finally:
        connection.close()
    owners = []
    try:
        for _ in range(2):
            email = f"topbar-pg-{uuid.uuid4().hex}@example.com"
            database.create_user("Topbar PostgreSQL test", email, "test-only-password")
            owners.append(database.get_user_by_email(email)["id"])
        defaults = database.get_user_preferences(owners[1])
        assert defaults["desktop_topbar_mode"] == "normal"
        assert defaults["mobile_topbar_visible"] is True
        database.update_user_preferences(owners[0], {"desktop_topbar_mode": "hidden", "mobile_topbar_visible": False})
        changed = database.get_user_preferences(owners[0])
        assert changed["desktop_topbar_mode"] == "hidden"
        assert changed["mobile_topbar_visible"] is False
        assert database.get_user_preferences(owners[1]) == defaults
    finally:
        for owner in owners:
            database.delete_user(owner)
