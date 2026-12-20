import json
import os
from pathlib import Path
import subprocess
import sys


def test_isolated_qa_launcher_overrides_hostile_database_environment(tmp_path):
    repository = Path(__file__).resolve().parents[1]
    launcher = repository / "scripts" / "start_isolated_qa.py"
    persistent_database = tmp_path / "must-not-change.sqlite3"
    persistent_database.write_bytes(b"sentinel-not-a-database")

    environment = os.environ.copy()
    secret_url = "postgresql://qa-secret:must-not-leak@127.0.0.1:5432/unsafe"
    environment.update({
        "DATABASE_URL": secret_url,
        "DATABASE_PATH": str(persistent_database),
        "SECRET_KEY": "must-not-leak",
        "OPENAI_API_KEY": "must-not-leak",
    })

    completed = subprocess.run(
        [
            sys.executable, str(launcher), "--verify-only", "--port", "5131",
            "--smart-title-response", "Python Installation Error",
        ],
        cwd=repository,
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    assert secret_url not in completed.stdout
    assert "must-not-leak" not in completed.stdout
    assert persistent_database.read_bytes() == b"sentinel-not-a-database"

    marker = next(
        line for line in completed.stdout.splitlines()
        if line.startswith("VEYRO_QA_ISOLATION=")
    )
    report = json.loads(marker.split("=", 1)[1])
    assert report["backend"] == "sqlite"
    assert report["database_is_temporary"] is True
    assert report["dotenv_disabled"] is True
    assert report["mock_provider_enabled"] is True
    assert report["controlled_smart_title"] is True
    assert report["outbound_network_blocked"] is True
    assert report["port"] == 5131
    assert not Path(report["database_path"]).exists()


def test_isolated_qa_launcher_rejects_original_server_port():
    repository = Path(__file__).resolve().parents[1]
    launcher = repository / "scripts" / "start_isolated_qa.py"
    completed = subprocess.run(
        [sys.executable, str(launcher), "--verify-only", "--port", "5000"],
        cwd=repository,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )

    assert completed.returncode == 2
    assert "VEYRO_QA_ABORTED=" in completed.stderr
