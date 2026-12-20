"""Start Veyro on loopback with a disposable, offline-only QA environment.

This module intentionally configures isolation before importing ``app`` or
``database``.  It is a local verification utility, not a production launcher.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
from pathlib import Path
import secrets
import socket
import sys
import tempfile


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5130
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
_BLOCKED_CONFIGURATION_KEYS = (
    "ADMIN_EMAIL",
    "ADMIN_PASSWORD",
    "BLUESMINDS_API_KEY",
    "BYTEZ_API_KEY",
    "CLOUDFLARE_ACCOUNT_ID",
    "CLOUDFLARE_AI_TOKEN",
    "CLOUDFLARE_API_TOKEN",
    "GEMINI_API_KEY",
    "GOOGLE_CLIENT_ID",
    "GOOGLE_CLIENT_SECRET",
    "NVIDIA_API_KEY",
    "OPENAI_API_KEY",
)


class QaIsolationError(RuntimeError):
    """Raised before application import when QA isolation is not provable."""


def _parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument(
        "--smart-title-response",
        default="",
        help=(
            "Use one controlled title response for offline Smart Title flow verification. "
            "This never changes normal Chat's deterministic mock response."
        ),
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Initialize and verify the isolated app without serving requests.",
    )
    return parser.parse_args(argv)


def _validate_listener(host, port):
    try:
        if not ipaddress.ip_address(host).is_loopback:
            raise QaIsolationError("QA host must be a numeric loopback address.")
    except ValueError as error:
        raise QaIsolationError("QA host must be a numeric loopback address.") from error
    if port == 5000 or not 1024 <= port <= 65535:
        raise QaIsolationError("QA port must be an unprivileged port other than 5000.")

    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        probe.bind((host, port))
    except OSError as error:
        raise QaIsolationError(f"QA port {port} is unavailable.") from error
    finally:
        probe.close()


def _configure_environment(database_path):
    # Explicit assignments, rather than setdefault(), prevent inherited shell
    # values from selecting PostgreSQL or a persistent SQLite database.
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    os.environ["DATABASE_URL"] = ""
    os.environ["DATABASE_PATH"] = str(database_path)
    os.environ["SECRET_KEY"] = secrets.token_urlsafe(32)
    os.environ["FLASK_DEBUG"] = "0"
    os.environ["VEYRO_POSTGRESQL_POOL_SIZE"] = ""

    # Use Veyro's existing deterministic provider boundary.  This makes local
    # Chat/title checks useful without any paid or external request.
    os.environ["VEYRO_LOAD_TEST_MODE"] = "1"
    os.environ["VEYRO_LOAD_TEST_ACK"] = "I_UNDERSTAND_MOCK_PROVIDER"
    os.environ["OPENROUTER_API_KEY"] = "qa-offline-no-network"
    for key in _BLOCKED_CONFIGURATION_KEYS:
        os.environ[key] = ""

    # python-dotenv versions differ in their environment-disable behavior.
    # Patch the loader before application modules import it so .env is ignored
    # even on versions that do not implement PYTHON_DOTENV_DISABLED.
    import dotenv

    dotenv.load_dotenv = lambda *args, **kwargs: False


def _install_outbound_network_guard():
    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex

    def blocked_connect(self, address):
        raise QaIsolationError("Outbound network access is disabled in isolated QA mode.")

    def blocked_connect_ex(self, address):
        raise QaIsolationError("Outbound network access is disabled in isolated QA mode.")

    socket.socket.connect = blocked_connect
    socket.socket.connect_ex = blocked_connect_ex
    return original_connect, original_connect_ex


def _verify_imported_configuration(database_path):
    import database

    actual_path = Path(database.DATABASE).resolve()
    expected_path = Path(database_path).resolve()
    if database.DATABASE_BACKEND != "sqlite":
        raise QaIsolationError("Application selected a non-SQLite QA backend.")
    if database.DATABASE_URL is not None:
        raise QaIsolationError("Application retained a database URL in QA mode.")
    if actual_path != expected_path or actual_path.parent != expected_path.parent:
        raise QaIsolationError("Application selected an unexpected SQLite path.")
    if os.environ.get("DATABASE_URL") != "":
        raise QaIsolationError("DATABASE_URL changed during application import.")
    return actual_path


def main(argv=None):
    args = _parse_args(argv)
    _validate_listener(args.host, args.port)
    controlled_title = " ".join(args.smart_title_response.strip().split())
    if controlled_title and (
        len(controlled_title) > 80
        or "<" in controlled_title
        or ">" in controlled_title
    ):
        raise QaIsolationError("Controlled Smart Title response is invalid.")

    repository_text = str(REPOSITORY_ROOT)
    if repository_text not in sys.path:
        sys.path.insert(0, repository_text)

    with tempfile.TemporaryDirectory(prefix="veyro-isolated-qa-") as root:
        root_path = Path(root).resolve()
        database_path = (root_path / "veyro-qa.sqlite3").resolve()
        if database_path.parent != root_path:
            raise QaIsolationError("Disposable database path escaped its temporary directory.")

        _configure_environment(database_path)
        _install_outbound_network_guard()

        # Import only after the environment and network boundaries are fixed.
        import app as app_module

        app = app_module.app
        if controlled_title:
            app_module._smart_title_completion = (
                lambda messages, **options: controlled_title
            )

        actual_path = _verify_imported_configuration(database_path)
        report = {
            "backend": "sqlite",
            "database_path": str(actual_path),
            "database_is_temporary": actual_path.parent == root_path,
            "dotenv_disabled": True,
            "mock_provider_enabled": True,
            "controlled_smart_title": bool(controlled_title),
            "outbound_network_blocked": True,
            "host": args.host,
            "port": args.port,
            "pid": os.getpid(),
        }
        print("VEYRO_QA_ISOLATION=" + json.dumps(report, sort_keys=True), flush=True)

        if args.verify_only:
            return 0

        from werkzeug.serving import make_server

        server = make_server(args.host, args.port, app, threaded=True)
        print(f"VEYRO_QA_URL=http://{args.host}:{args.port}", flush=True)
        server.serve_forever()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except QaIsolationError as error:
        print(f"VEYRO_QA_ABORTED={error}", file=sys.stderr)
        raise SystemExit(2)
