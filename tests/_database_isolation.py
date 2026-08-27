"""Shared temporary database activation for unittest entry points."""

import atexit
import os
import shutil
import tempfile

import database as database_module


_test_database_root = None


def activate_test_database():
    """Point database helpers at one disposable database for this process."""
    global _test_database_root
    if _test_database_root is not None:
        return
    _test_database_root = tempfile.mkdtemp(prefix="veyro-unittest-")
    database_module.DATABASE = os.path.join(_test_database_root, "chat_history.db")


@atexit.register
def _remove_test_database_root():
    if _test_database_root is not None:
        shutil.rmtree(_test_database_root, ignore_errors=True)
