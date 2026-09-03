"""Gunicorn remains configurable without invalid environment values breaking boot."""

import os
import runpy
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def _config(environment):
    with patch.dict(os.environ, environment, clear=True):
        return runpy.run_path(str(ROOT / "gunicorn.conf.py"))


def test_procfile_explicitly_loads_gunicorn_configuration():
    assert "gunicorn -c gunicorn.conf.py app:app" in (ROOT / "Procfile").read_text(encoding="utf-8")


def test_hosted_startup_uses_configured_sqlite_path_without_database_url(tmp_path):
    database_path = tmp_path / "railway-volume" / "chat_history.db"
    code = (
        "import os, app, database; "
        "assert database.DATABASE_BACKEND == 'sqlite'; "
        "assert database.DATABASE == os.environ['DATABASE_PATH']; "
        "response = app.app.test_client().get('/health'); "
        "assert response.status_code == 200"
    )
    environment = dict(
        os.environ,
        SECRET_KEY="test-hosted-sqlite-secret",
        RAILWAY_ENVIRONMENT="production",
        DATABASE_URL="",
        DATABASE_PATH=str(database_path),
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert database_path.exists()


def test_gthread_defaults_and_environment_configuration_are_safe():
    defaults = _config({})
    assert defaults["worker_class"] == "gthread"
    assert (defaults["workers"], defaults["threads"], defaults["timeout"]) == (2, 4, 30)
    configured = _config({"PORT": "9911", "WEB_CONCURRENCY": "5", "GUNICORN_THREADS": "7", "GUNICORN_TIMEOUT": "18"})
    assert configured["bind"] == "0.0.0.0:9911"
    assert (configured["workers"], configured["threads"], configured["timeout"]) == (5, 7, 18)
    invalid = _config({"WEB_CONCURRENCY": "nope", "GUNICORN_THREADS": "0", "GUNICORN_TIMEOUT": "bad"})
    assert (invalid["workers"], invalid["threads"], invalid["timeout"]) == (2, 1, 30)


def test_all_provider_waits_stay_below_a_configured_worker_timeout():
    code = (
        "import services.ai as ai; "
        "assert max(ai.OPENROUTER_TIMEOUT_SECONDS, ai.GEMINI_TIMEOUT_SECONDS, "
        "ai.NVIDIA_READ_TIMEOUT_SECONDS, ai.CLOUDFLARE_TIMEOUT_SECONDS) < ai.GUNICORN_WORKER_TIMEOUT_SECONDS"
    )
    environment = dict(os.environ, GUNICORN_TIMEOUT="9")
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=environment, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
