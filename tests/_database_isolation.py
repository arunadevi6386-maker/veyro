"""Canonical disposable SQLite bootstrap for the test suite.

Pytest loads ``tests.conftest`` before it imports test modules.  Activating the
database from there therefore ensures the Flask application's module-level
``init_db()`` call can never target a developer's ``chat_history.db``.
"""

import atexit
import importlib
import os
import shutil
import tempfile
from pathlib import Path

from services.nvidia_models import NVIDIA_NEMOTRON_35_LIGHTNING_MODEL_ID


_test_database_root = None
_test_database_path = None
database_module = None


def activate_test_database():
    """Configure and initialize the process-local disposable SQLite database.

    This is deliberately idempotent because a number of legacy unittest files
    still call it at module import time.  The schema is always created through
    the application's real ``init_db`` path, not hand-written test DDL.
    """
    global _test_database_root, _test_database_path, database_module
    if _test_database_root is not None:
        return _test_database_path
    _test_database_root = tempfile.mkdtemp(prefix="veyro-unittest-")
    _test_database_path = os.path.join(_test_database_root, "chat_history.db")

    # Establish the backend boundary before importing database.py.  Several
    # application modules load dotenv at import time, so changing module
    # globals after an early import is not a sufficient isolation guarantee.
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    os.environ["DATABASE_URL"] = ""
    os.environ["DATABASE_PATH"] = _test_database_path
    database_module = importlib.import_module("database")

    # Retain explicit module-level assertions for legacy tests that reload or
    # monkeypatch database.py after the suite bootstrap.
    database_module.DATABASE_BACKEND = "sqlite"
    database_module.DATABASE_URL = None
    database_module.DATABASE = _test_database_path
    configured_path = Path(database_module.DATABASE).resolve()
    expected_path = Path(_test_database_path).resolve()
    if (
        database_module.DATABASE_BACKEND != "sqlite"
        or database_module.DATABASE_URL is not None
        or configured_path != expected_path
        or configured_path.parent != Path(_test_database_root).resolve()
    ):
        raise RuntimeError("Disposable SQLite isolation could not be proven before test initialization.")
    database_module.init_db()
    return _test_database_path


def active_test_database_path():
    """Return the active disposable path, initializing it if required."""
    return activate_test_database()


def seed_nvidia_lightning_canary_readiness(actor_user_id, env):
    """Seed only the previously verified Lightning readiness in the test DB.

    This is intentionally a test/canary fixture, never application runtime
    behavior.  It preserves the router's normal credential, provider-routing,
    live-verification, health, and explicit user-routing gates by using the
    same repository APIs as the admin workflow.
    """
    path = Path(activate_test_database()).resolve()
    root = Path(_test_database_root).resolve()
    configured_path = Path(database_module.DATABASE).resolve()
    if (
        database_module.DATABASE_BACKEND != "sqlite"
        or configured_path != path
        or configured_path.parent != root
    ):
        raise RuntimeError(
            "NVIDIA canary readiness may only be seeded in the active disposable SQLite database."
        )

    from services.admin_repository import update_ai_model_readiness
    from services.model_readiness import HEALTHY, set_user_routing

    model_key = "nvidia_nemotron_35_lightning"
    # ``live_verified`` represents the established model-capability checkpoint,
    # not a claim about the replacement credential.  The canary itself remains
    # responsible for verifying that replacement key.
    update_ai_model_readiness(
        model_key,
        health_state=HEALTHY,
        live_verified=True,
        updated_by=actor_user_id,
    )
    status = set_user_routing(model_key, True, actor_user_id, env=env)
    if status["model_id"] != NVIDIA_NEMOTRON_35_LIGHTNING_MODEL_ID:
        raise RuntimeError("Unexpected NVIDIA model readiness target.")
    return status


@atexit.register
def _remove_test_database_root():
    if _test_database_root is not None:
        shutil.rmtree(_test_database_root, ignore_errors=True)
