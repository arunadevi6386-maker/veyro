"""Suite-wide test configuration that runs before application imports."""

import os
import threading
import uuid

import pytest
from werkzeug.serving import make_server

# These values must be fixed before importing the database bootstrap or any
# application module.  dotenv is disabled for tests so a developer's .env can
# never replace the disposable SQLite target or inject live provider keys.
os.environ["PYTHON_DOTENV_DISABLED"] = "1"
os.environ["DATABASE_URL"] = ""
os.environ["SECRET_KEY"] = "pytest-only-session-secret"
os.environ["OPENROUTER_API_KEY"] = "test-only-no-network"
# Smart-title logic has dedicated mocked-provider tests. Existing request tests
# must never gain an unplanned asynchronous provider call or consume their
# normal-chat mock responses.
os.environ["VEYRO_DISABLE_SMART_TITLE_BACKGROUND"] = "1"

from tests._database_isolation import activate_test_database


# This must remain at module scope: pytest imports conftest before collecting
# test modules, whereas a fixture would run too late for app.py's import-time
# database bootstrap.
activate_test_database()


@pytest.fixture(scope="module")
def browser():
    """Shared real-browser fixture for every browser regression module."""
    api = pytest.importorskip("playwright.sync_api")
    with api.sync_playwright() as playwright:
        executable = os.environ.get("VEYRO_TEST_BROWSER_EXECUTABLE")
        instance = playwright.chromium.launch(headless=True, executable_path=executable)
        yield instance
        instance.close()


@pytest.fixture(scope="module")
def server_url():
    from app import app

    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join(timeout=5)


@pytest.fixture
def browser_owner():
    from database import create_user, delete_user, get_user_by_email

    email = f"browser-{uuid.uuid4().hex}@example.com"
    create_user("Browser reviewer", email, "test-only-password")
    owner = get_user_by_email(email)["id"]
    yield owner
    delete_user(owner)


@pytest.fixture
def ui(browser, server_url, browser_owner):
    """Authenticated page plus its Flask client and collected page errors."""
    from app import app

    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = browser_owner
        session["role"] = "user"
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    cookie = client.get_cookie(app.config["SESSION_COOKIE_NAME"])
    context.add_cookies([{
        "name": app.config["SESSION_COOKIE_NAME"],
        "value": cookie.value,
        "url": server_url,
    }])
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(server_url)
    page.wait_for_function("document.documentElement.dataset.desktopTopbarMode === 'normal'")
    page.wait_for_function("typeof userPreferences !== 'undefined' && !savingSettings.size")
    yield page, client, errors
    context.close()
