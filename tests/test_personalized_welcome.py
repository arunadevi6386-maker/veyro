import json
import html
import os
import re
import shutil
import subprocess
import uuid
from pathlib import Path
from unittest.mock import patch

import pytest

from app import app
from database import create_user, delete_user, get_user_by_email
from services.admin_repository import mark_login_success
from services.welcome_experience import consume_welcome, queue_welcome


PASSWORD = "Welcome-test-123!"
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def created_users():
    user_ids = []
    yield user_ids
    for user_id in user_ids:
        delete_user(user_id)


def create_test_user(created_users, name="Returning Person", email=None, returning=True):
    email = email or f"welcome-{uuid.uuid4().hex}@example.test"
    create_user(name, email, PASSWORD)
    user = get_user_by_email(email)
    created_users.append(user["id"])
    if returning:
        mark_login_success(user["id"])
    return user


def login(client, email):
    response = client.post("/login", data={"email": email, "password": PASSWORD})
    assert response.status_code == 200
    assert response.get_json()["success"] is True
    return response


def test_first_local_login_uses_authenticated_name_once(created_users):
    client = app.test_client()
    suffix = uuid.uuid4().hex
    email = f"first-{suffix}@example.test"
    name = "Sujeet Test"

    with patch("app.get_setting", return_value=True), patch("app.enforce_limit", return_value=None):
        registered = client.post("/register", data={
            "username": name,
            "email": email,
            "password": PASSWORD,
            "terms_consent": "true",
        })
    assert registered.get_json()["success"] is True
    user = get_user_by_email(email)
    created_users.append(user["id"])

    login(client, email)
    first_home = client.get("/").get_data(as_text=True)
    refreshed_home = client.get("/").get_data(as_text=True)

    assert 'data-welcome-kind="first"' in first_home
    assert 'data-display-name="Sujeet Test"' in first_home
    assert "data-welcome-kind" not in refreshed_home


def test_returning_login_and_logout_login_are_returning(created_users):
    user = create_test_user(created_users, "Asha Rao")
    client = app.test_client()

    login(client, user["email"])
    first_session_home = client.get("/").get_data(as_text=True)
    assert 'data-welcome-kind="returning"' in first_session_home
    assert 'data-display-name="Asha Rao"' in first_session_home

    client.get("/logout")
    login(client, user["email"])
    second_session_home = client.get("/").get_data(as_text=True)
    assert 'data-welcome-kind="returning"' in second_session_home


def test_first_login_state_cannot_cross_users(created_users):
    client = app.test_client()
    first_email = f"first-{uuid.uuid4().hex}@example.test"
    with patch("app.get_setting", return_value=True), patch("app.enforce_limit", return_value=None):
        response = client.post("/register", data={
            "username": "First Account",
            "email": first_email,
            "password": PASSWORD,
            "terms_consent": "true",
        })
    assert response.get_json()["success"] is True
    created_users.append(get_user_by_email(first_email)["id"])

    second_user = create_test_user(created_users, "Second Account")
    login(client, second_user["email"])
    home = client.get("/").get_data(as_text=True)

    assert 'data-welcome-kind="returning"' in home
    assert 'data-display-name="Second Account"' in home
    assert "First Account" not in home


def test_pending_welcome_is_user_bound_and_missing_names_are_graceful():
    session_data = {}
    queue_welcome(session_data, 41, "returning")

    assert consume_welcome(session_data, 42, {"display_name": "Wrong User"}) is None
    assert session_data == {}

    queue_welcome(session_data, 41, "returning")
    result = consume_welcome(session_data, 41, {"display_name": "\x00   "})
    assert result == {"kind": "returning", "display_name": ""}


def test_display_name_is_html_escaped_and_client_uses_text_content(created_users):
    unsafe_name = '<img src=x onerror="alert(1)">'
    user = create_test_user(created_users, unsafe_name)
    client = app.test_client()
    login(client, user["email"])

    home = client.get("/").get_data(as_text=True)
    script = (ROOT / "static" / "personalized_welcome.js").read_text(encoding="utf-8")

    assert unsafe_name not in home
    assert "&lt;img src=x" in home
    assert "heading.textContent = homepageGreeting" in script
    assert "innerHTML" not in script


def test_time_aware_first_and_returning_greetings(tmp_path):
    expected = [
        "Welcome to Veyro, Sujeet.",
        "Good morning, Sujeet.",
        "Good afternoon, Sujeet.",
        "Good evening, Sujeet.",
    ]
    node = shutil.which("node")
    if node:
        script_path = json.dumps(str(ROOT / "static" / "personalized_welcome.js"))
        expression = (
            f"require({script_path});"
            "console.log(JSON.stringify(["
            "globalThis.VeyroPersonalWelcome.greetingFor('first','Sujeet',9),"
            "globalThis.VeyroPersonalWelcome.greetingFor('returning','Sujeet',9),"
            "globalThis.VeyroPersonalWelcome.greetingFor('returning','Sujeet',13),"
            "globalThis.VeyroPersonalWelcome.greetingFor('returning','Sujeet',21)"
            "]));"
        )
        result = subprocess.run(
            [node, "-e", expression], check=True, capture_output=True,
            text=True, timeout=10,
        )
        actual = json.loads(result.stdout)
    else:
        chrome_candidates = [
            Path(os.environ.get("PROGRAMFILES", "")) / "Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("PROGRAMFILES(X86)", "")) / "Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("PROGRAMFILES", "")) / "Microsoft/Edge/Application/msedge.exe",
            Path(os.environ.get("PROGRAMFILES(X86)", "")) / "Microsoft/Edge/Application/msedge.exe",
        ]
        browser = next((candidate for candidate in chrome_candidates if candidate.is_file()), None)
        if browser is None:
            pytest.skip("No JavaScript runtime is available for the client helper test.")
        helper_uri = (ROOT / "static" / "personalized_welcome.js").as_uri()
        harness = tmp_path / "welcome-time-test.html"
        harness.write_text(
            "<!doctype html><div id='result'></div>"
            f"<script src='{helper_uri}'></script>"
            "<script>document.getElementById('result').textContent=JSON.stringify(["
            "VeyroPersonalWelcome.greetingFor('first','Sujeet',9),"
            "VeyroPersonalWelcome.greetingFor('returning','Sujeet',9),"
            "VeyroPersonalWelcome.greetingFor('returning','Sujeet',13),"
            "VeyroPersonalWelcome.greetingFor('returning','Sujeet',21)]);</script>",
            encoding="utf-8",
        )
        result = subprocess.run(
            [str(browser), "--headless=new", "--disable-gpu", "--no-first-run",
             f"--user-data-dir={tmp_path / 'browser-profile'}", "--dump-dom", harness.as_uri()],
            check=True, capture_output=True, text=True, timeout=20,
        )
        match = re.search(r'<div id="result">(.*?)</div>', result.stdout)
        assert match is not None
        actual = json.loads(html.unescape(match.group(1)))
    assert actual == expected


def test_homepage_greeting_uses_only_the_first_name():
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is required for the focused homepage greeting helper test.")
    script_path = json.dumps(str(ROOT / "static" / "personalized_welcome.js"))
    expression = (
        f"require({script_path});"
        "console.log(JSON.stringify(["
        "globalThis.VeyroPersonalWelcome.homepageGreeting('Sujeet Bajpai'),"
        "globalThis.VeyroPersonalWelcome.homepageGreeting('   '),"
        "globalThis.VeyroPersonalWelcome.firstName('Asha Rao')"
        "]));"
    )
    result = subprocess.run(
        [node, "-e", expression], check=True, capture_output=True,
        text=True, timeout=10,
    )
    assert json.loads(result.stdout) == ["Hello, Sujeet!", "Hello!", "Asha"]


def test_responsive_theme_reduced_motion_and_nonblocking_contracts():
    css = (ROOT / "static" / "personalized_welcome.css").read_text(encoding="utf-8")
    script = (ROOT / "static" / "personalized_welcome.js").read_text(encoding="utf-8")
    template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")

    assert "@media (max-width: 768px)" in css
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert "var(--surface-muted" in css
    assert "fetch(" not in script
    assert ".focus(" not in script
    assert "position: fixed" not in css
    assert 'id="voiceModeOverlay"' in template
    assert 'id="message"' in template
