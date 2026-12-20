"""Owner-scoped preferences and both safe schema upgrade paths."""
import pathlib
import sqlite3
import uuid

import pytest

from app import app
from database import create_user, get_user_by_email, delete_user, _migrate_user_preferences
from services.postgresql_schema import initialize_postgresql_schema, POSTGRESQL_SCHEMA_VERSION
from tests.test_postgresql_schema import FakePostgreSQLConnection

ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture
def owners():
    users = []
    for _ in range(2):
        email = f"topbar-{uuid.uuid4().hex}@example.com"
        create_user("Topbar reviewer", email, "test-only-password")
        users.append(get_user_by_email(email)["id"])
    yield users
    for user in users:
        delete_user(user)


def login(client, owner):
    with client.session_transaction() as session:
        session["user_id"] = owner
        session["role"] = "user"


def test_defaults_persistence_and_owner_boundary(owners):
    client = app.test_client()
    login(client, owners[0])
    defaults = client.get("/api/settings").json["preferences"]
    assert defaults["desktop_topbar_mode"] == "normal"
    assert defaults["mobile_topbar_visible"] is True
    for mode in ("compact", "hidden", "normal"):
        response = client.patch("/api/settings", json={"desktop_topbar_mode": mode, "mobile_topbar_visible": False})
        assert response.status_code == 200
        assert response.json["preferences"]["desktop_topbar_mode"] == mode
        assert response.json["preferences"]["mobile_topbar_visible"] is False
        refreshed_client = app.test_client()
        login(refreshed_client, owners[0])
        assert refreshed_client.get("/api/settings").json == response.json
    login(client, owners[1])
    assert client.get("/api/settings").json["preferences"] == defaults


def test_home_route_renders_topbar_resize_edge(owners):
    client = app.test_client()
    login(client, owners[0])

    response = client.get("/")

    assert response.status_code == 200
    assert b'class="topbar-resize-edge" aria-hidden="true"' in response.data
    topbar = response.data.split(b'<header class="topbar">', 1)[1].split(b"</header>", 1)[0]
    assert b'class="topbar-resize-edge" aria-hidden="true"' in topbar


@pytest.mark.parametrize("key,value", [
    ("desktop_topbar_mode", value) for value in ("visible", "NORMAL", "", True, 1, None, [], {})
] + [("mobile_topbar_visible", value) for value in ("false", "hidden", 0, 1, None, [], {})])
def test_invalid_values_rejected_atomically(owners, key, value):
    client = app.test_client()
    login(client, owners[0])
    before = client.get("/api/settings").json
    response = client.patch("/api/settings", json={"send_with_enter": False, key: value})
    assert response.status_code == 400
    assert client.get("/api/settings").json == before


@pytest.mark.parametrize("legacy", [False, True])
def test_sqlite_new_and_legacy_schema_upgrade_is_idempotent(legacy):
    connection = sqlite3.connect(":memory:")
    if legacy:
        connection.execute("CREATE TABLE user_preferences (user_id INTEGER PRIMARY KEY, send_with_enter INTEGER DEFAULT 1, confirm_chat_delete INTEGER DEFAULT 1, auto_scroll_latest INTEGER DEFAULT 1, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        connection.execute("INSERT INTO user_preferences (user_id, send_with_enter) VALUES (1, 0)")
    for _ in range(2):
        _migrate_user_preferences(connection.cursor(), connection)
    if not legacy:
        connection.execute("INSERT INTO user_preferences (user_id, send_with_enter) VALUES (1, 0)")
    assert connection.execute("SELECT desktop_topbar_mode, mobile_topbar_visible, desktop_sidebar_mode, desktop_sidebar_width, send_with_enter FROM user_preferences").fetchone() == ("normal", 1, "normal", 300, 0)
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("UPDATE user_preferences SET desktop_topbar_mode = 'invalid'")
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("UPDATE user_preferences SET mobile_topbar_visible = 2")
    connection.close()


@pytest.mark.parametrize("installed_version", [None, 2])
def test_postgresql_fresh_and_existing_upgrade(installed_version):
    connection = FakePostgreSQLConnection()
    connection.schema_version = installed_version
    initialize_postgresql_schema(connection)
    initialize_postgresql_schema(connection)
    sql = "\n".join(statement for statement, _ in connection.statements)
    assert sql.count("ADD COLUMN IF NOT EXISTS desktop_topbar_mode") == 1
    assert sql.count("ADD COLUMN IF NOT EXISTS mobile_topbar_visible") == 1
    assert "CHECK (desktop_topbar_mode IN ('normal', 'compact', 'hidden'))" in sql
    assert "CHECK (mobile_topbar_visible IN (0,1))" in sql
    assert sql.count("ADD COLUMN IF NOT EXISTS desktop_sidebar_mode") == 1
    assert sql.count("ADD COLUMN IF NOT EXISTS desktop_sidebar_width") == 1
    assert connection.schema_version == POSTGRESQL_SCHEMA_VERSION


def test_polish_has_no_viewport_or_layout_animation_dependencies():
    motion = (ROOT / "static/icon_motion.js").read_text(encoding="utf-8")
    script = (ROOT / "static/script_v2.js").read_text(encoding="utf-8").split("// Top bar presentation uses", 1)[1]
    css = (ROOT / "static/topbar_polish.css").read_text(encoding="utf-8")
    for forbidden in ("visualViewport", "--veyro-vv", "syncMobileVisibleFrame", "scheduleMobileViewportSync", "requestAnimationFrame", "localStorage"):
        assert forbidden not in script + css + motion
    assert "preventDefault" not in motion
    assert "iterations: 1" in motion
    assert "prefers-reduced-motion: reduce" in motion
    assert "function durationFor(icon, control)" in motion
    assert 'if (kind === "arrow" || kind === "restore") return 420' in motion
    assert 'if (kind === "search" || kind === "new-chat") return 470' in motion
    assert 'if (kind === "send" || kind === "edit") return 490' in motion
    assert 'if (kind === "settings") return 500' in motion
    assert 'if (kind === "theme" || kind === "history") return 510' in motion
    assert "duration: durationFor(icon, control)" in motion
    assert "duration: 380" not in motion
    assert "cubic-bezier(0.2, 0.72, 0.25, 1)" in motion
    frames = motion.split("const frames =", 1)[1].split("const animation =", 1)[0]
    for forbidden in ("top:", "left:", "width:", "height:", "padding:", "margin:"):
        assert forbidden not in frames


def test_topbar_restore_animation_finishes_visible_and_reduced_motion_stays_visible():
    css = (ROOT / "static" / "topbar_polish.css").read_text(encoding="utf-8")
    restore = css.split(".topbar.is-restoring {", 1)[1].split("}", 1)[0]
    animation = css.split("@keyframes veyro-topbar-restore", 1)[1].split(
        ".topbar-access {", 1
    )[0]
    reduced = css.split("@media (prefers-reduced-motion: reduce)", 1)[1]

    assert "animation: veyro-topbar-restore 220ms" in restore
    assert "opacity: 0" not in restore
    assert "from {" in animation and "opacity: 0" in animation
    assert "to {" in animation and "opacity: 1" in animation
    assert ".topbar.is-restoring { animation: none; opacity: 1; transform: none; }" in reduced


def test_desktop_topbar_resize_uses_bottom_edge_left_drag_and_hide_overshoot():
    template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
    script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
    base_styles = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "topbar_polish.css").read_text(encoding="utf-8")
    topbar_script = script.split("// Top bar presentation uses", 1)[1]

    assert 'id="topbarDisplayBtn"' not in template
    assert "topbarDisplayBtn" not in script
    assert "topbar-display-btn" not in styles
    assert 'class="sidebar-restore-brand" aria-hidden="true">Veyro</span>' in template
    topbar_restore = template.split('id="topbarRestoreBtn"', 1)[1].split("</button>", 1)[0]
    assert 'class="topbar-hidden-brand" aria-hidden="true">Veyro</span>' in topbar_restore
    assert 'class="topbar-resize-edge" aria-hidden="true"' in template
    assert template.index('class="topbar-resize-edge"') > template.index('class="top-right"')
    assert "const resizeEdge = document.querySelector(\".topbar-resize-edge\")" in topbar_script
    topbar_markup = template.split('<!-- Top Bar -->', 1)[1].split('<p id="topbarSaveError"', 1)[0]
    assert "fa-minus" not in topbar_markup
    assert "topbarDisplayBtn" not in template
    assert "topbar-display-btn" not in template
    assert "event.button === 0" in script
    assert "(event.buttons & 1) !== 1" in script
    assert "event.button === 2" not in topbar_script
    assert "(event.buttons & 2)" not in topbar_script
    assert "contextmenu" not in topbar_script
    assert "querySelector(\".topbar-resize-edge\")" in topbar_script
    assert "const MIN_VISIBLE_HEIGHT = 32" in script
    assert "const MAX_TOPBAR_HEIGHT = 96" in script
    assert "const HIDE_OVERSHOOT_PX = 28" in script
    assert "resize.rawHeight = rawHeight" in topbar_script
    assert "const delta = event.clientY - resize.startY" in topbar_script
    assert "const rawHeight = resize.startHeight + delta" in topbar_script
    assert "bar.getBoundingClientRect().height || 48" in topbar_script
    assert "resize.height = Math.min(MAX_TOPBAR_HEIGHT, Math.max(MIN_VISIBLE_HEIGHT, rawHeight))" in script
    assert "resize.hideIntent = MIN_VISIBLE_HEIGHT - rawHeight >= HIDE_OVERSHOOT_PX" in script
    assert "resize.rawHeight <= MIN_VISIBLE_HEIGHT - HIDE_OVERSHOOT_PX" in script
    assert "closeThreshold" not in script
    assert "--veyro-desktop-topbar-height" in script
    assert "--veyro-live-topbar-height" not in script
    assert "--veyro-live-topbar-height" not in styles
    assert 'saveUserPreference("desktop_topbar_height", finalHeight)' in script
    assert "function updateHiddenTopbarRestoreState()" in script
    assert "const topbarRestoreBrandVisible = restoreVisible && !sidebarHasVisibleBrand" in topbar_script
    assert "const sidebarRestoreBrandVisible = sidebarRestoreVisible && !topbarRestoreBrandVisible" in topbar_script
    assert "MutationObserver(updateHiddenTopbarRestoreState)" in script
    assert "cursor: ns-resize" in styles
    assert "pointer-events: auto" in styles
    assert "touch-action: none" in styles
    assert "background: transparent" in styles
    assert ".topbar-resize-edge { display: none; }" in styles
    assert "position:relative" in base_styles
    themed_topbar = base_styles.split("/* Compact internal app header", 1)[1].split("/* Dark-mode surfaces", 1)[0]
    assert "height: var(--veyro-desktop-topbar-height, 48px)" in themed_topbar
    assert "min-height: var(--veyro-desktop-topbar-height, 48px)" in themed_topbar
    assert "height: 60px" not in themed_topbar
    assert "resizeEdge.hasPointerCapture?.(pointerId)" in topbar_script
    assert "resizeEdge.releasePointerCapture(pointerId)" in topbar_script
    assert "bar.hasPointerCapture?.(pointerId)" not in topbar_script


def test_hidden_desktop_topbar_restore_occupies_top_right_main_chrome_space():
    styles = (ROOT / "static" / "topbar_polish.css").read_text(encoding="utf-8")
    desktop = styles.split("@media (min-width: 769px) {", 1)[1].split("@media (max-width: 768px)", 1)[0]
    restore_rule = desktop.split(
        'html[data-desktop-topbar-mode="hidden"] .topbar-restore:not([hidden]) {', 1
    )[1].split("}", 1)[0]

    assert "position: relative" in restore_rule
    assert "top: auto" in restore_rule
    assert "right: auto" in restore_rule
    assert "left: auto" in restore_rule
    assert "align-self: flex-end" in restore_rule
    assert "flex: 0 0 auto" in restore_rule
    assert "margin: 12px 12px 0 0" in restore_rule
    assert "margin-right: 48px" not in desktop
    assert "#chat" not in desktop
    assert ".message" not in desktop


def test_mobile_hidden_topbar_uses_one_compact_sidebar_brand_control():
    template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
    script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
    styles = (ROOT / "static" / "topbar_polish.css").read_text(encoding="utf-8")
    topbar = template.split('<header class="topbar">', 1)[1].split("</header>", 1)[0]
    hidden_control = template.split('id="hiddenTopbarMenuBtn"', 1)[1].split("</button>", 1)[0]
    mobile = styles.split("@media (max-width: 768px)", 1)[1]
    hidden_rule = mobile.split(".topbar-mobile-menu {", 1)[1].split("}", 1)[0]
    topbar_script = script.split("// Top bar presentation uses", 1)[1]

    assert 'id="mobileMenuBtn"' in topbar
    assert 'id="sidebarBrandName">Veyro</strong>' in template
    assert "Veyro" not in topbar
    assert 'aria-label="Open sidebar" title="Open sidebar"' in hidden_control
    assert 'class="topbar-mobile-brand" aria-hidden="true">Veyro</span>' in hidden_control
    assert hidden_control.count("Veyro") == 1
    assert "width: auto;" in hidden_rule
    assert "height: 36px;" in hidden_rule
    assert "border-radius: 10px;" in hidden_rule
    assert "width: 40px;" not in hidden_rule
    assert 'html[data-mobile-topbar-visible="false"] .topbar { display: none !important; }' in styles
    assert "menu.hidden = !mobile || !hidden;" in topbar_script
    handler = topbar_script.split(
        'document.getElementById("hiddenTopbarMenuBtn")?.addEventListener("click"', 1
    )[1].split("});", 1)[0]
    assert "openMobileSidebar();" in handler
