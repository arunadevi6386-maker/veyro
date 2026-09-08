"""Desktop sidebar preferences and direct-manipulation source contracts."""
import pathlib
import sqlite3
import uuid

import pytest

from app import app
from database import create_user, delete_user, get_user_by_email, _migrate_user_preferences
from services.postgresql_schema import initialize_postgresql_schema, POSTGRESQL_SCHEMA_VERSION
from tests.test_postgresql_schema import FakePostgreSQLConnection


ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture
def owners():
    users = []
    for _ in range(2):
        email = f"sidebar-{uuid.uuid4().hex}@example.com"
        create_user("Sidebar reviewer", email, "test-only-password")
        users.append(get_user_by_email(email)["id"])
    yield users
    for user in users:
        delete_user(user)


def login(client, owner):
    with client.session_transaction() as session:
        session["user_id"] = owner
        session["role"] = "user"


def test_sidebar_defaults_persist_and_remain_owner_scoped(owners):
    client = app.test_client()
    login(client, owners[0])
    defaults = client.get("/api/settings").json["preferences"]
    assert defaults["desktop_sidebar_mode"] == "normal"
    assert defaults["desktop_sidebar_width"] == 300

    changed = client.patch("/api/settings", json={
        "desktop_sidebar_mode": "hidden",
        "desktop_sidebar_width": 387,
    })
    assert changed.status_code == 200
    assert changed.json["preferences"]["desktop_sidebar_mode"] == "hidden"
    assert changed.json["preferences"]["desktop_sidebar_width"] == 387

    refreshed = app.test_client()
    login(refreshed, owners[0])
    assert refreshed.get("/api/settings").json == changed.json
    login(client, owners[1])
    assert client.get("/api/settings").json["preferences"] == defaults


@pytest.mark.parametrize("key,value", [
    ("desktop_sidebar_mode", value)
    for value in ("collapsed", "visible", "", True, 1, None, [], {})
] + [
    ("desktop_sidebar_width", value)
    for value in (71, 441, 72.0, "300", True, None, [], {})
])
def test_invalid_sidebar_preferences_are_rejected_atomically(owners, key, value):
    client = app.test_client()
    login(client, owners[0])
    before = client.get("/api/settings").json
    response = client.patch("/api/settings", json={"send_with_enter": False, key: value})
    assert response.status_code == 400
    assert client.get("/api/settings").json == before


@pytest.mark.parametrize("legacy", [False, True])
def test_sqlite_sidebar_preference_upgrade_is_idempotent(legacy):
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
        "SELECT desktop_sidebar_mode, desktop_sidebar_width FROM user_preferences"
    ).fetchone() == ("normal", 300)
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("UPDATE user_preferences SET desktop_sidebar_mode = 'collapsed'")
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("UPDATE user_preferences SET desktop_sidebar_width = 441")
    connection.close()


@pytest.mark.parametrize("installed_version", [None, 4])
def test_postgresql_sidebar_preference_upgrade_is_idempotent(installed_version):
    connection = FakePostgreSQLConnection()
    connection.schema_version = installed_version
    initialize_postgresql_schema(connection)
    initialize_postgresql_schema(connection)
    sql = "\n".join(statement for statement, _ in connection.statements)
    assert sql.count("ADD COLUMN IF NOT EXISTS desktop_sidebar_mode") == 1
    assert sql.count("ADD COLUMN IF NOT EXISTS desktop_sidebar_width") == 1
    assert "CHECK (desktop_sidebar_mode IN ('normal', 'hidden'))" in sql
    assert "CHECK (desktop_sidebar_width BETWEEN 72 AND 440)" in sql
    assert connection.schema_version == POSTGRESQL_SCHEMA_VERSION


def test_v2_markup_contains_real_sidebar_edge_and_single_restore_control(owners):
    client = app.test_client()
    login(client, owners[0])
    response = client.get("/")
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    sidebar = page.split('<aside class="sidebar" id="sidebar">', 1)[1].split("</aside>", 1)[0]
    assert '<div class="sidebar-resize-edge" aria-hidden="true"></div>' in sidebar
    assert page.count('id="sidebarRestoreBtn"') == 1
    assert page.index("sidebar_polish.css") > page.index("scrollbars.css")
    for label in ("Collapse or expand sidebar", "New Chat", "Skills", "Appearance", "History"):
        assert f'aria-label="{label}"' in sidebar


def test_desktop_sidebar_resize_source_contract_and_cascade():
    script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
    base_styles = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "sidebar_polish.css").read_text(encoding="utf-8")
    sidebar_script = script.split("// DESKTOP SIDEBAR STATE", 1)[1].split(
        "// CLICK OUTSIDE SIDEBAR", 1
    )[0]

    assert 'sidebar?.querySelector(".sidebar-resize-edge")' in sidebar_script
    assert "event.button === 0" in sidebar_script
    assert "event.button === 2" not in sidebar_script
    assert "(event.buttons & 1) !== 1" in sidebar_script
    assert "sidebar.getBoundingClientRect().width" in sidebar_script
    assert "const deltaX = event.clientX - resize.startX" in sidebar_script
    assert "const rawWidth = resize.startWidth + deltaX" in sidebar_script
    assert "const MIN_VISIBLE_SIDEBAR_WIDTH = 72" in script
    assert "const SIDEBAR_COMPACT_MIN_WIDTH = 120" in script
    assert "const SIDEBAR_FULL_MIN_WIDTH = 220" in script
    assert "const DEFAULT_SIDEBAR_WIDTH = 300" in script
    assert "const MAX_SIDEBAR_WIDTH = 440" in script
    assert "const SIDEBAR_HIDE_OVERSHOOT_PX = 28" in script
    assert "resize.hideIntent = MIN_VISIBLE_SIDEBAR_WIDTH - rawWidth >= SIDEBAR_HIDE_OVERSHOOT_PX" in sidebar_script
    assert 'saveUserPreference("desktop_sidebar_width", finalWidth)' in sidebar_script
    assert 'saveUserPreference("desktop_sidebar_mode", "hidden")' in sidebar_script
    assert 'saveUserPreference("desktop_sidebar_mode", "normal")' in sidebar_script
    assert "resizeEdge.hasPointerCapture?.(pointerId)" in sidebar_script
    assert "resizeEdge.releasePointerCapture(pointerId)" in sidebar_script

    assert "width: var(--veyro-desktop-sidebar-width, 300px) !important" in styles
    assert "min-width: var(--veyro-desktop-sidebar-width, 300px)" in styles
    assert "flex: 0 0 var(--veyro-desktop-sidebar-width, 300px)" in styles
    assert "#sidebar.is-resizing" in styles
    assert "transition: none !important" in styles
    assert "width: 8px" in styles
    assert "height: 100%" in styles
    assert "right: 0" in styles
    assert "cursor: ew-resize" in styles
    assert "pointer-events: auto" in styles
    assert "touch-action: none" in styles
    assert ".sidebar-resize-edge," in styles
    assert "display: none !important" in styles.split("@media (max-width: 768px)", 1)[1]

    assert "width:var(--veyro-desktop-sidebar-width, 300px)" in base_styles
    assert "width: var(--veyro-desktop-sidebar-width, 72px) !important" in base_styles
    assert "#sidebar.collapsed {\n        width: 72px !important" not in base_styles


def test_sidebar_width_presentation_and_existing_collapsed_contract():
    script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "sidebar_polish.css").read_text(encoding="utf-8")
    sidebar_script = script.split("// DESKTOP SIDEBAR STATE", 1)[1].split(
        "// CLICK OUTSIDE SIDEBAR", 1
    )[0]

    assert "function updateSidebarWidthPresentation(width)" in sidebar_script
    assert '"sidebar-width-full"' in sidebar_script
    assert '"sidebar-width-compact"' in sidebar_script
    assert '"sidebar-width-collapsed"' in sidebar_script
    assert 'renderedWidth >= SIDEBAR_FULL_MIN_WIDTH' in sidebar_script
    assert 'renderedWidth >= SIDEBAR_COMPACT_MIN_WIDTH ? "compact" : "collapsed"' in sidebar_script
    assert 'sidebar.classList.toggle("collapsed", presentation === "collapsed")' in sidebar_script
    assert sidebar_script.count("updateSidebarWidthPresentation(") >= 3
    assert 'sidebar.classList.contains("collapsed")' in sidebar_script
    assert "lastExpandedSidebarWidth" in sidebar_script

    hidden_secondary = styles.split(
        "#sidebar:is(.sidebar-width-compact, .sidebar-width-collapsed) :is(", 1
    )[1].split("}", 1)[0]
    for selector in (".recent-section", ".sidebar-search-panel", "#searchBtn", ".sidebar-account-copy"):
        assert selector in hidden_secondary
    assert ".sidebar-settings-button" in hidden_secondary
    assert "display: none !important" in hidden_secondary

    compact_labels = styles.split(
        "#sidebar.sidebar-width-compact :is(.new-chat-btn span, .menu-item span) {", 1
    )[1].split("}", 1)[0]
    assert "display: inline-block !important" in compact_labels
    assert "max-width: 82px" in compact_labels
    assert "opacity: 1" in compact_labels

    collapsed_labels = styles.split(
        "#sidebar.sidebar-width-collapsed :is(.new-chat-btn span, .menu-item span) {", 1
    )[1].split("}", 1)[0]
    assert "max-width: 0" in collapsed_labels
    assert "opacity: 0" in collapsed_labels
    assert "display: none" not in collapsed_labels
    assert "transition: max-width 150ms ease, opacity 120ms ease" in styles
    assert "white-space: nowrap" in styles
    assert "overflow: hidden" in styles
    assert "text-overflow: ellipsis" in styles

    compact_nav = styles.split(
        "#sidebar.sidebar-width-compact .menu-item {", 1
    )[1].split("}", 1)[0]
    assert "height: 40px" in compact_nav
    assert "gap: 8px" in compact_nav
    assert "padding: 0 8px" in compact_nav

    compact_header = styles.split(
        "#sidebar.sidebar-width-compact .sidebar-header {", 1
    )[1].split("}", 1)[0]
    assert "height: 52px" in compact_header
    assert "min-height: 52px" in compact_header
    compact_new_chat = styles.split(
        "#sidebar.sidebar-width-compact .new-chat-btn {", 1
    )[1].split("}", 1)[0]
    assert "margin: 6px auto 10px" in compact_new_chat
    collapsed_header = styles.split(
        "#sidebar.sidebar-width-collapsed .sidebar-header {", 1
    )[1].split("}", 1)[0]
    assert "height:" not in collapsed_header

    icon_only = styles.split(
        "#sidebar.sidebar-width-collapsed :is(.new-chat-btn, .menu-item) > i {", 1
    )[1].split("}", 1)[0]
    assert "font-size: 15px" in icon_only

    compact_footer = styles.split(
        "#sidebar:is(.sidebar-width-compact, .sidebar-width-collapsed) .sidebar-footer {", 1
    )[1].split("}", 1)[0]
    assert "margin-top: auto" in compact_footer
    compact_profile = styles.split(
        "#sidebar:is(.sidebar-width-compact, .sidebar-width-collapsed) .sidebar-profile-button {", 1
    )[1].split("}", 1)[0]
    assert "width: 44px" in compact_profile
    assert "min-height: 44px" in compact_profile
    assert "justify-content: center" in compact_profile
    assert "#sidebar.sidebar-width-full .sidebar-settings-button" in styles


def test_sidebar_restore_and_dual_hidden_chrome_contract():
    template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
    script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "sidebar_polish.css").read_text(encoding="utf-8")
    topbar_styles = (ROOT / "static" / "topbar_polish.css").read_text(encoding="utf-8")
    sidebar_script = script.split("// DESKTOP SIDEBAR STATE", 1)[1].split(
        "// CLICK OUTSIDE SIDEBAR", 1
    )[0]

    hide_branch = sidebar_script.split("if (shouldHide) {", 1)[1].split("return;", 1)[0]
    assert 'saveUserPreference("desktop_sidebar_mode", "hidden")' in hide_branch
    assert "desktop_sidebar_width" not in hide_branch
    assert 'sidebarRestoreBtn?.addEventListener("click"' in sidebar_script
    assert "desktop_sidebar_width" not in sidebar_script.split(
        'sidebarRestoreBtn?.addEventListener("click"', 1
    )[1].split("});", 1)[0]
    assert 'data-desktop-sidebar-mode="hidden"' in styles
    assert "padding-left: 82px" in styles
    assert 'aria-label="Open sidebar" title="Open sidebar"' in template
    assert 'class="sidebar-restore-brand" aria-hidden="true">Veyro</span>' in template
    both_hidden = styles.split(
        'html[data-desktop-sidebar-mode="hidden"][data-desktop-topbar-mode="hidden"] .sidebar-restore:not([hidden]) {', 1
    )[1].split("}", 1)[0]
    assert "top: 12px" in both_hidden
    assert "right: auto" in both_hidden
    assert "left: 10px" in both_hidden
    assert "margin-left: 54px" not in styles
    assert "margin: 12px 12px 0 0" in topbar_styles
    assert template.count('id="topbarRestoreBtn"') == 1
    assert template.count('id="sidebarRestoreBtn"') == 1
    topbar_restore = template.split('id="topbarRestoreBtn"', 1)[1].split("</button>", 1)[0]
    assert 'aria-label="Open top bar" title="Open top bar"' in topbar_restore
    assert 'class="topbar-hidden-brand" aria-hidden="true">Veyro</span>' in topbar_restore

    topbar_script = script.split("// Top bar presentation uses", 1)[1]
    sidebar_restore_handler = sidebar_script.split(
        'sidebarRestoreBtn?.addEventListener("click"', 1
    )[1].split("});", 1)[0]
    topbar_restore_handler = topbar_script.split(
        'document.getElementById("topbarRestoreBtn")?.addEventListener("click"', 1
    )[1].split("});", 1)[0]
    assert 'saveUserPreference("desktop_sidebar_mode", "normal")' in sidebar_restore_handler
    assert "desktop_topbar" not in sidebar_restore_handler
    assert 'saveUserPreference("desktop_topbar_mode", "normal")' in topbar_restore_handler
    assert "desktop_sidebar" not in topbar_restore_handler
    assert "const sidebarHasVisibleBrand" in topbar_script
    assert "sidebarWidth >= SIDEBAR_FULL_MIN_WIDTH" in topbar_script
    assert "const topbarRestoreBrandVisible = restoreVisible && !sidebarHasVisibleBrand" in topbar_script
    assert "const sidebarRestoreBrandVisible = sidebarRestoreVisible && !topbarRestoreBrandVisible" in topbar_script
    assert 'restore.classList.toggle("is-icon-only", !topbarRestoreBrandVisible)' in topbar_script
    assert 'sidebarRestoreBtn.classList.toggle("is-icon-only", !sidebarRestoreBrandVisible)' in topbar_script
    assert "min-width: 64px" in styles
    assert "height: 28px" in styles
    assert ".sidebar-restore.is-icon-only" in styles
    assert "width: 30px" in styles
    assert "gap: 6px" in topbar_styles
    assert "padding: 0 10px" in topbar_styles
    assert "const delta = event.clientY - resize.startY" in topbar_script
    assert "const rawHeight = resize.startHeight + delta" in topbar_script
