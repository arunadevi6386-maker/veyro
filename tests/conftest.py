"""Suite-wide test configuration that runs before application imports."""

import os

from tests._database_isolation import activate_test_database


# Unit tests mock provider calls and must not require a live credential merely
# to construct the SDK client during application import.
os.environ.setdefault("OPENROUTER_API_KEY", "test-only-no-network")


# This must remain at module scope: pytest imports conftest before collecting
# test modules, whereas a fixture would run too late for app.py's import-time
# database bootstrap.
activate_test_database()
