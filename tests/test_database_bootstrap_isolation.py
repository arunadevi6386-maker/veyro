"""Regression coverage for the canonical disposable SQLite test bootstrap."""

import os
import shutil
import tempfile

import database as database_module
from tests._database_isolation import active_test_database_path, activate_test_database


def _tables(path):
    original_path = database_module.DATABASE
    original_backend = database_module.DATABASE_BACKEND
    original_url = database_module.DATABASE_URL
    try:
        database_module.DATABASE = path
        database_module.DATABASE_BACKEND = "sqlite"
        database_module.DATABASE_URL = None
        connection = database_module.connect_db()
        try:
            return {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                ).fetchall()
            }
        finally:
            connection.close()
    finally:
        database_module.DATABASE = original_path
        database_module.DATABASE_BACKEND = original_backend
        database_module.DATABASE_URL = original_url


def test_canonical_bootstrap_creates_foundational_ask_schema():
    path = activate_test_database()
    assert {"users", "conversations", "chats"} <= _tables(path)


def test_canonical_bootstrap_never_uses_the_local_default_database():
    path = os.path.abspath(active_test_database_path())
    assert os.path.basename(path) == "chat_history.db"
    assert os.path.dirname(path) != os.path.abspath(os.getcwd())


def test_two_disposable_sqlite_paths_do_not_share_data():
    root = tempfile.mkdtemp(prefix="veyro-bootstrap-isolation-")
    first_path = os.path.join(root, "first.db")
    second_path = os.path.join(root, "second.db")
    original_path = database_module.DATABASE
    original_backend = database_module.DATABASE_BACKEND
    original_url = database_module.DATABASE_URL
    try:
        for path in (first_path, second_path):
            database_module.DATABASE = path
            database_module.DATABASE_BACKEND = "sqlite"
            database_module.DATABASE_URL = None
            database_module.init_db()

        database_module.DATABASE = first_path
        database_module.create_user("first", "first@example.test", "test-password")
        database_module.DATABASE = second_path
        assert database_module.get_user_by_email("first@example.test") is None
        assert {"users", "conversations", "chats"} <= _tables(second_path)
    finally:
        database_module.DATABASE = original_path
        database_module.DATABASE_BACKEND = original_backend
        database_module.DATABASE_URL = original_url
        shutil.rmtree(root, ignore_errors=True)
