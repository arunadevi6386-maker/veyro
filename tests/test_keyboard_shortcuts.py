import uuid
from pathlib import Path

import pytest

from services.keyboard_shortcuts import (
    BINDING_OPTIONS,
    SHORTCUT_REGISTRY,
    default_bindings,
    get_keyboard_shortcut_preferences,
    update_keyboard_shortcut_preferences,
)


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def keyboard_users():
    from database import create_user, delete_user, get_user_by_email

    user_ids = []
    for label in ("primary", "secondary"):
        email = f"keyboard-{label}-{uuid.uuid4().hex}@example.com"
        create_user(f"Keyboard {label}", email, "keyboard-test-password")
        user_ids.append(get_user_by_email(email)["id"])
    yield user_ids
    for user_id in user_ids:
        delete_user(user_id)


@pytest.fixture
def keyboard_client(keyboard_users):
    from app import app

    client = app.test_client()
    with client.session_transaction() as browser_session:
        browser_session["user_id"] = keyboard_users[0]
        browser_session["role"] = "user"
    return client


def test_registry_has_unique_declarative_actions_and_handlers():
    assert len(SHORTCUT_REGISTRY) == 8
    assert len({item["id"] for item in SHORTCUT_REGISTRY}) == len(SHORTCUT_REGISTRY)
    assert all(item["handler"] for item in SHORTCUT_REGISTRY)
    assert all(item["availability"] == "available" for item in SHORTCUT_REGISTRY)
    assert default_bindings()["command_menu"] == "mod+k"
    assert default_bindings()["close_active"] == "escape"


def test_curated_bindings_exclude_common_browser_and_devtools_conflicts():
    unsafe = {"mod+l", "mod+t", "mod+w", "mod+r", "mod+s", "mod+p", "mod+o", "mod+shift+i"}
    assert unsafe.isdisjoint(BINDING_OPTIONS)
    assert all(binding.startswith("mod+") for binding in BINDING_OPTIONS)


def test_new_users_default_to_keyboard_shortcuts_enabled(keyboard_users):
    preferences = get_keyboard_shortcut_preferences(keyboard_users[0])
    assert preferences["enabled"] is True
    assert preferences["bindings"] == default_bindings()


def test_enabled_preference_persists(keyboard_users):
    update_keyboard_shortcut_preferences(keyboard_users[0], {"enabled": False})
    assert get_keyboard_shortcut_preferences(keyboard_users[0])["enabled"] is False
    update_keyboard_shortcut_preferences(keyboard_users[0], {"enabled": True})
    assert get_keyboard_shortcut_preferences(keyboard_users[0])["enabled"] is True


def test_preferences_are_isolated_per_user(keyboard_users):
    update_keyboard_shortcut_preferences(
        keyboard_users[0],
        {"enabled": False, "bindings": {"new_chat": "mod+shift+k"}},
    )
    primary = get_keyboard_shortcut_preferences(keyboard_users[0])
    secondary = get_keyboard_shortcut_preferences(keyboard_users[1])
    assert primary["enabled"] is False
    assert primary["bindings"]["new_chat"] == "mod+shift+k"
    assert secondary["enabled"] is True
    assert secondary["bindings"]["new_chat"] == "mod+alt+n"


def test_custom_mapping_persists_and_restore_defaults_works(keyboard_users):
    updated = update_keyboard_shortcut_preferences(
        keyboard_users[0], {"bindings": {"new_chat": "mod+shift+k"}}
    )
    assert updated["bindings"]["new_chat"] == "mod+shift+k"
    restored = update_keyboard_shortcut_preferences(
        keyboard_users[0], {"restore_defaults": True}
    )
    assert restored["bindings"] == default_bindings()


def test_duplicate_active_binding_is_rejected(keyboard_client):
    response = keyboard_client.patch(
        "/api/keyboard-shortcuts",
        json={"bindings": {"new_chat": "mod+k"}},
    )
    assert response.status_code == 409
    assert response.get_json()["error_code"] == "binding_conflict"


def test_unsafe_or_unknown_binding_is_rejected(keyboard_client):
    response = keyboard_client.patch(
        "/api/keyboard-shortcuts",
        json={"bindings": {"new_chat": "mod+l"}},
    )
    assert response.status_code == 400
    assert response.get_json()["error_code"] == "unsafe_or_invalid_binding"


def test_keyboard_shortcut_api_requires_authentication():
    from app import app

    response = app.test_client().get("/api/keyboard-shortcuts")
    assert response.status_code == 401
    assert response.get_json()["error_code"] == "unauthorized"


def test_keyboard_shortcut_api_returns_registry_options_and_preferences(keyboard_client):
    response = keyboard_client.get("/api/keyboard-shortcuts")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["preferences"]["enabled"] is True
    assert len(payload["registry"]) == 8
    assert "mod+k" in payload["binding_options"]


def test_keyboard_settings_are_inside_existing_settings_interface(keyboard_client):
    response = keyboard_client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'id="settingsKeyboardTab"' in html
    assert 'id="settingsKeyboardSection"' in html
    assert 'id="keyboardShortcutsEnabled"' in html
    assert 'id="tryCommandMenu"' in html
    assert 'id="keyboardShortcutList"' in html
    assert 'id="restoreKeyboardDefaults"' in html


def test_global_command_menu_assets_load_on_chat_and_automation_pages(keyboard_client):
    chat = keyboard_client.get("/").get_data(as_text=True)
    shortcuts = keyboard_client.get("/shortcuts").get_data(as_text=True)
    for page in (chat, shortcuts):
        assert "keyboard_shortcuts.css" in page
        assert "keyboard_shortcuts.js" in page


def test_client_registry_has_single_global_listener_and_ime_guard():
    script = (ROOT / "static" / "keyboard_shortcuts.js").read_text(encoding="utf-8")
    automation_script = (ROOT / "static" / "shortcuts.js").read_text(encoding="utf-8")
    assert 'document.addEventListener("keydown", handleGlobalKeydown, true)' in script
    assert "event.isComposing || event.keyCode === 229" in script
    assert "event.repeat" in script
    assert "stopImmediatePropagation" in script
    assert 'event.key.toLowerCase()==="k"' not in automation_script


def test_command_menu_supports_keyboard_mouse_empty_state_and_focus_restore():
    script = (ROOT / "static" / "keyboard_shortcuts.js").read_text(encoding="utf-8")
    assert 'event.key === "ArrowDown"' in script
    assert 'event.key === "ArrowUp"' in script
    assert 'event.key === "Enter"' in script
    assert 'event.key === "Escape"' in script
    assert 'button.addEventListener("click", () => executeCommand(index))' in script
    assert "No matching commands" in script
    assert "state.previousFocus.focus" in script


def test_command_menu_is_hard_closed_during_initialization():
    script = (ROOT / "static" / "keyboard_shortcuts.js").read_text(encoding="utf-8")
    css = (ROOT / "static" / "keyboard_shortcuts.css").read_text(encoding="utf-8")
    initialise_scope = script.split("async function initialise()", 1)[1].split(
        "window.VeyroCommandMenu", 1
    )[0]
    assert ".veyro-command-menu[hidden]" in css
    assert "display:none !important" in css
    assert "menu.hidden = true" in script
    assert 'menu.setAttribute("aria-hidden", "true")' in script
    assert "menu.inert = true" in script
    assert "injectCommandMenu();" in initialise_scope
    assert "closeCommandMenu({ restoreFocus:false });" in initialise_scope
    assert "openCommandMenu(" not in initialise_scope


def test_command_menu_visibility_and_logical_state_cannot_drift():
    script = (ROOT / "static" / "keyboard_shortcuts.js").read_text(encoding="utf-8")
    assert "function isCommandMenuVisible()" in script
    assert "function setCommandMenuVisibility(visible)" in script
    assert "menu.hidden = !visible" in script
    assert "menu.inert = !visible" in script
    assert 'menu.setAttribute("aria-hidden", String(!visible))' in script
    assert "const wasOpen = state.menuOpen || isCommandMenuVisible()" in script
    assert "if (state.menuOpen || isCommandMenuVisible())" in script


def test_failed_initialization_never_leaves_a_blocking_overlay():
    script = (ROOT / "static" / "keyboard_shortcuts.js").read_text(encoding="utf-8")
    assert "Commands could not load" in script
    assert "Press Escape or click outside to close" in script
    assert '$("[data-command-close]", menu).addEventListener("click", () => closeCommandMenu())' in script
    catch_scope = script.split("async function initialise()", 1)[1].split(
        "window.VeyroCommandMenu", 1
    )[0]
    assert "catch (_)" in catch_scope
    assert "closeCommandMenu({ restoreFocus:false });" in catch_scope


def test_keyboard_shortcut_script_is_idempotent_to_prevent_duplicate_listeners():
    script = (ROOT / "static" / "keyboard_shortcuts.js").read_text(encoding="utf-8")
    assert "if (window.__veyroKeyboardShortcutsInitialized) return" in script
    assert "window.__veyroKeyboardShortcutsInitialized = true" in script
    assert script.count('document.addEventListener("keydown", handleGlobalKeydown, true)') == 1


def test_command_menu_integrates_owner_scoped_chats_and_shortcuts():
    script = (ROOT / "static" / "keyboard_shortcuts.js").read_text(encoding="utf-8")
    assert "/api/conversations/search?q=" in script
    assert 'api("/api/shortcuts/bootstrap")' in script
    assert "/shortcuts?run=template&id=" in script
    assert "/shortcuts?run=shortcut&id=" in script


def test_input_safety_builder_safety_and_sensitive_dialog_guards_exist():
    script = (ROOT / "static" / "keyboard_shortcuts.js").read_text(encoding="utf-8")
    assert "if (!(event.ctrlKey || event.metaKey)) return null" in script
    assert "isBuilderOpen()" in script
    assert "sensitiveDialogOpen()" in script
    assert "voiceModeActive()" in script
    assert 'action.id !== "command_menu"' in script
    assert "Close Voice Mode before navigating" in script
    assert "if (!handler) return" in script
    assert "event.preventDefault();" in script


def test_styles_cover_themes_mobile_focus_and_reduced_motion():
    css = (ROOT / "static" / "keyboard_shortcuts.css").read_text(encoding="utf-8")
    assert 'html[data-theme="light"] .veyro-command-palette' in css
    assert 'html[data-theme="glass"] .veyro-command-palette' in css
    assert 'html[data-theme="monochrome"] .veyro-command-palette' in css
    assert "@media (max-width:720px)" in css
    assert "@media (prefers-reduced-motion:reduce)" in css
    assert "veyro-command-result.is-selected" in css


def test_existing_settings_router_accepts_keyboard_section():
    template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
    script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
    assert 'aria-controls="settingsKeyboardSection" id="settingsKeyboardTab" data-settings-section="keyboard"' in template
    assert 'settingsTabs.some(tab => tab.dataset.settingsSection === section)' in script
