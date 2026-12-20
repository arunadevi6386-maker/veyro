"""Compact composer preference, SSR, and single-DOM presentation contracts."""

import pathlib
import sqlite3
import uuid

import pytest

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import create_user, delete_user, get_user_by_email, _migrate_user_preferences
from services.postgresql_schema import initialize_postgresql_schema, POSTGRESQL_SCHEMA_VERSION
from tests.test_postgresql_schema import FakePostgreSQLConnection


ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture
def owners():
    user_ids = []
    for _ in range(2):
        email = f"composer-{uuid.uuid4().hex}@example.com"
        create_user("Composer reviewer", email, "test-only-password")
        user_ids.append(get_user_by_email(email)["id"])
    yield user_ids
    for user_id in user_ids:
        delete_user(user_id)


def login(client, user_id):
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["role"] = "user"


def test_composer_mode_defaults_persists_and_remains_owner_scoped(owners):
    client = app.test_client()
    login(client, owners[0])
    defaults = client.get("/api/settings").json["preferences"]
    assert defaults["composer_mode"] == "normal"

    changed = client.patch("/api/settings", json={"composer_mode": "compact"})
    assert changed.status_code == 200
    assert changed.json["preferences"]["composer_mode"] == "compact"

    refreshed = app.test_client()
    login(refreshed, owners[0])
    assert refreshed.get("/api/settings").json == changed.json
    login(client, owners[1])
    assert client.get("/api/settings").json["preferences"] == defaults


@pytest.mark.parametrize("value", ["dense", "COMPACT", "", True, 1, None, [], {}])
def test_invalid_composer_modes_are_rejected_atomically(owners, value):
    client = app.test_client()
    login(client, owners[0])
    before = client.get("/api/settings").json
    response = client.patch(
        "/api/settings",
        json={"send_with_enter": False, "composer_mode": value},
    )
    assert response.status_code == 400
    assert client.get("/api/settings").json == before


@pytest.mark.parametrize("legacy", [False, True])
def test_sqlite_composer_preference_upgrade_is_idempotent(legacy):
    connection = sqlite3.connect(":memory:")
    if legacy:
        connection.execute(
            "CREATE TABLE user_preferences (user_id INTEGER PRIMARY KEY, "
            "send_with_enter INTEGER DEFAULT 1, confirm_chat_delete INTEGER DEFAULT 1, "
            "auto_scroll_latest INTEGER DEFAULT 1, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
        )
        connection.execute("INSERT INTO user_preferences (user_id) VALUES (1)")
    for _ in range(2):
        _migrate_user_preferences(connection.cursor(), connection)
    if not legacy:
        connection.execute("INSERT INTO user_preferences (user_id) VALUES (1)")
    assert connection.execute(
        "SELECT composer_mode FROM user_preferences WHERE user_id = 1"
    ).fetchone() == ("normal",)
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("UPDATE user_preferences SET composer_mode = 'dense'")
    connection.close()


def test_postgresql_composer_preference_upgrade_is_idempotent():
    connection = FakePostgreSQLConnection()
    connection.schema_version = 5
    initialize_postgresql_schema(connection)
    initialize_postgresql_schema(connection)
    sql = "\n".join(statement for statement, _ in connection.statements)
    assert sql.count("ADD COLUMN IF NOT EXISTS composer_mode") == 1
    assert "CHECK (composer_mode IN ('normal', 'compact'))" in sql
    assert connection.schema_version == POSTGRESQL_SCHEMA_VERSION


def test_saved_composer_mode_is_server_rendered_without_a_normal_mode_flash(owners):
    client = app.test_client()
    login(client, owners[0])
    normal_page = client.get("/").get_data(as_text=True)
    assert 'data-composer-mode="normal"' in normal_page.split("<head>", 1)[0]

    assert client.patch("/api/settings", json={"composer_mode": "compact"}).status_code == 200
    compact_page = client.get("/").get_data(as_text=True)
    root_markup = compact_page.split("<head>", 1)[0]
    assert 'data-composer-mode="compact"' in root_markup
    assert compact_page.index("composer_compact.css") < compact_page.index("</head>")


def test_interface_settings_group_layout_preferences_into_three_cards():
    template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
    script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
    interface = template.split('id="settingsInterfaceSection"', 1)[1].split(
        'id="settingsAccountSection"', 1
    )[0]

    assert 'data-settings-section="interface"' in template
    assert 'data-settings-panel="interface"' in template
    assert interface.count('class="interface-settings-card"') == 3
    for heading in ("Top Bar", "Sidebar", "Composer"):
        assert f">{heading}</h4>" in interface
    for value in ("normal", "compact"):
        assert f'data-interface-setting="composer_mode" data-interface-value="{value}"' in interface
    assert 'role="group" aria-label="Composer style"' in interface
    assert 'settingsTabs.some(tab => tab.dataset.settingsSection === section)' in script
    assert 'saveUserPreference(key, value, control);' in script


def test_compact_mode_reuses_one_composer_and_keeps_required_controls():
    template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "composer_compact.css").read_text(encoding="utf-8")
    composer = template.split('<footer class="bottom">', 1)[1].split("</footer>", 1)[0]

    for control_id in (
        "message",
        "attachBtn",
        "responseModeControl",
        "visionBtn",
        "micBtn",
        "sendBtn",
    ):
        assert template.count(f'id="{control_id}"') == 1
        assert f'id="{control_id}"' in composer
    assert template.count('<footer class="bottom">') == 1
    assert 'html[data-composer-mode="compact"] .bottom .input-box' in styles
    assert 'html[data-composer-mode="compact"] .bottom .input-toolbar' in styles
    assert "display: contents;" in styles
    assert 'html[data-composer-mode="compact"] .bottom #attachBtn .composer-tools-glyph' in styles
    assert 'class="composer-tools-glyph-h"' in composer
    assert 'class="composer-tools-glyph-v"' in composer
    assert '.composer-tools-glyph-h' in styles
    assert '.composer-tools-glyph-v' in styles
    assert "background: currentColor;" in styles
    assert 'html[data-composer-mode="compact"] .bottom #pluginBtn' in styles


def test_compact_css_has_phone_fit_required_controls_and_reduced_motion_contracts():
    styles = (ROOT / "static" / "composer_compact.css").read_text(encoding="utf-8")
    mobile = styles.split("@media (max-width: 768px)", 1)[1]
    responsive = styles.split("@container compact-composer (max-width: 520px)", 1)[1].split(
        "@media (max-width: 360px)", 1
    )[0]
    reduced = styles.split("@media (prefers-reduced-motion: reduce)", 1)[1]
    compact_box = styles.split('html[data-composer-mode="compact"] .bottom .input-box {', 1)[1].split("}", 1)[0]

    assert 'html[data-composer-mode="compact"] .bottom #visionBtn' in mobile
    assert "display: flex !important;" in mobile
    for control in (".tool-btn", ".send-btn", ".model-btn"):
        assert control in mobile
    assert "flex-direction: row;" in compact_box
    assert "min-height: 0 !important;" in compact_box
    assert "height: auto !important;" in compact_box
    assert "container-type: inline-size;" in compact_box
    assert 'html[data-composer-mode="compact"] .bottom #message' in responsive
    assert "flex: 0 0 100%;" in responsive
    assert "justify-content: flex-end;" in responsive
    assert "height: 40px;" in mobile
    assert "min-height: 40px;" in mobile
    assert "max-height: 88px;" in mobile
    compact_styles = styles.split('html[data-composer-mode="compact"] .bottom {', 1)[1]
    assert "flex: 1 0 100%;" not in compact_styles
    assert "transition: none !important;" in reduced
