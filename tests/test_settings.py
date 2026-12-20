import pathlib
import sqlite3
import unittest
import uuid

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import (
    connect_db,
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
    _migrate_user_preferences,
)


ROOT = pathlib.Path(__file__).resolve().parents[1]


class SettingsApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:12]
        self.user_a = self._create_user(f"settings-a-{suffix}@example.com")
        self.user_b = self._create_user(f"settings-b-{suffix}@example.com")
        self.conversation_a = create_conversation(self.user_a, "Settings")

    def tearDown(self):
        for user_id in (self.user_a, self.user_b):
            try:
                delete_user(user_id)
            except Exception:
                pass

    def _create_user(self, email):
        create_user(email.split("@", 1)[0], email, "test-pass-123")
        return get_user_by_email(email)["id"]

    def _login(self, user_id):
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = user_id
            session_data["role"] = "user"
            session_data["conversation_id"] = self.conversation_a

    def test_authenticated_defaults_are_created_and_persisted(self):
        self._login(self.user_a)
        first = self.client.get("/api/settings")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.get_json()["preferences"], {
            "send_with_enter": True,
            "confirm_chat_delete": True,
            "auto_scroll_latest": True,
            "think_enabled": False,
            "deep_research_enabled": False,
            "text_size": "default",
            "icon_size": "default",
            "response_style": "default",
            "desktop_topbar_mode": "normal",
            "mobile_topbar_visible": True,
            "desktop_topbar_height": 48,
            "desktop_sidebar_mode": "normal",
            "desktop_sidebar_width": 300,
            "composer_mode": "normal",
            "voice_profile": "female",
            "voice_fallback_mode": "browser",
        })
        second = self.client.get("/api/settings")
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.get_json(), first.get_json())

    def test_settings_requires_authentication(self):
        self.assertEqual(self.client.get("/api/settings").status_code, 401)
        self.assertEqual(
            self.client.patch("/api/settings", json={"send_with_enter": False}).status_code,
            401,
        )

    def test_voice_profile_persists_and_is_user_scoped(self):
        self._login(self.user_a)
        changed = self.client.patch("/api/settings", json={"voice_profile": "male"})
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(changed.get_json()["preferences"]["voice_profile"], "male")
        self.assertEqual(self.client.get("/api/settings").get_json()["preferences"]["voice_profile"], "male")
        self._login(self.user_b)
        self.assertEqual(self.client.get("/api/settings").get_json()["preferences"]["voice_profile"], "female")
        invalid = self.client.patch("/api/settings", json={"voice_profile": "robot"})
        self.assertEqual(invalid.status_code, 400)

    def test_voice_fallback_mode_persists_and_is_user_scoped(self):
        self._login(self.user_a)
        changed = self.client.patch("/api/settings", json={"voice_fallback_mode": "text_only"})
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(changed.get_json()["preferences"]["voice_fallback_mode"], "text_only")
        self.assertEqual(
            self.client.get("/api/settings").get_json()["preferences"]["voice_fallback_mode"],
            "text_only",
        )
        self._login(self.user_b)
        self.assertEqual(
            self.client.get("/api/settings").get_json()["preferences"]["voice_fallback_mode"],
            "browser",
        )
        invalid = self.client.patch("/api/settings", json={"voice_fallback_mode": "automatic"})
        self.assertEqual(invalid.status_code, 400)

    def test_legacy_sqlite_preferences_gain_a_constrained_voice_default(self):
        connection = sqlite3.connect(":memory:")
        connection.execute(
            "CREATE TABLE user_preferences (user_id INTEGER PRIMARY KEY, "
            "send_with_enter INTEGER DEFAULT 1, confirm_chat_delete INTEGER DEFAULT 1, "
            "auto_scroll_latest INTEGER DEFAULT 1, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
        )
        connection.execute("INSERT INTO user_preferences (user_id) VALUES (1)")
        _migrate_user_preferences(connection.cursor(), connection)
        _migrate_user_preferences(connection.cursor(), connection)
        self.assertEqual(
            connection.execute(
                "SELECT voice_profile, voice_fallback_mode FROM user_preferences"
            ).fetchone(),
            ("female", "browser"),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute("UPDATE user_preferences SET voice_profile = 'robot'")
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute("UPDATE user_preferences SET voice_fallback_mode = 'automatic'")
        connection.close()

    def test_supported_boolean_updates_are_persistent_and_user_scoped(self):
        self._login(self.user_a)
        changed = self.client.patch("/api/settings", json={
            "send_with_enter": False,
            "auto_scroll_latest": False,
        })
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(changed.get_json()["preferences"], {
            "send_with_enter": False,
            "confirm_chat_delete": True,
            "auto_scroll_latest": False,
            "think_enabled": False,
            "deep_research_enabled": False,
            "text_size": "default",
            "icon_size": "default",
            "response_style": "default",
            "desktop_topbar_mode": "normal",
            "mobile_topbar_visible": True,
            "desktop_topbar_height": 48,
            "desktop_sidebar_mode": "normal",
            "desktop_sidebar_width": 300,
            "composer_mode": "normal",
            "voice_profile": "female",
            "voice_fallback_mode": "browser",
        })
        self.assertEqual(
            self.client.get("/api/settings").get_json()["preferences"],
            changed.get_json()["preferences"],
        )

        self._login(self.user_b)
        self.assertEqual(self.client.get("/api/settings").get_json()["preferences"], {
            "send_with_enter": True,
            "confirm_chat_delete": True,
            "auto_scroll_latest": True,
            "think_enabled": False,
            "deep_research_enabled": False,
            "text_size": "default",
            "icon_size": "default",
            "response_style": "default",
            "desktop_topbar_mode": "normal",
            "mobile_topbar_visible": True,
            "desktop_topbar_height": 48,
            "desktop_sidebar_mode": "normal",
            "desktop_sidebar_width": 300,
            "composer_mode": "normal",
            "voice_profile": "female",
            "voice_fallback_mode": "browser",
        })

    def test_settings_rejects_unknown_fields_wrong_types_and_client_user_ids(self):
        self._login(self.user_a)
        for payload in (
            {"unknown": True},
            {"send_with_enter": "false"},
            {"confirm_chat_delete": 0},
            {"user_id": self.user_b, "auto_scroll_latest": False},
            {},
        ):
            response = self.client.patch("/api/settings", json=payload)
            self.assertEqual(response.status_code, 400)

    def test_settings_panel_contains_legal_links_but_sidebar_does_not(self):
        self._login(self.user_a)
        page = self.client.get("/").get_data(as_text=True)
        sidebar = page.split("<aside", 1)[1].split("</aside>", 1)[0]
        settings_panel = page.split('id="settingsPanel"', 1)[1]

        self.assertIn('id="settingsBtn"', sidebar)
        self.assertIn('id="accountProfileBtn"', sidebar)
        self.assertIn('class="sidebar-account-avatar"', sidebar)
        self.assertIn(f"settings-a-", sidebar)
        self.assertIn('aria-label="Open Settings"', sidebar)
        self.assertNotIn('href="/logout"', sidebar)
        self.assertNotIn('href="/privacy"', sidebar)
        self.assertNotIn('href="/acceptable-use"', sidebar)
        for route in ("/privacy", "/acceptable-use", "/terms"):
            self.assertIn(f'href="{route}?from=settings"', settings_panel)
        self.assertIn('href="/logout"', settings_panel)
        for route in ("/privacy", "/acceptable-use", "/terms"):
            self.assertEqual(self.client.get(route).status_code, 200)
        self.assertIn('id="settingsAccountSection"', settings_panel)
        self.assertNotIn('user_id', settings_panel)

    def test_settings_voice_selector_uses_the_authoritative_preference_pipeline(self):
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        for profile in ("female", "male"):
            self.assertIn(f'data-voice-setting="{profile}"', template)
        self.assertIn('data-voice-profile="{{ user_preferences.voice_profile }}"', template)
        self.assertIn('saveUserPreference("voice_profile", value, control)', script)
        self.assertIn('voice_profile: "female"', script)
        for fallback in ("browser", "text_only"):
            self.assertIn(f'data-voice-fallback-setting="{fallback}"', template)
        self.assertIn('data-voice-fallback-mode="{{ user_preferences.voice_fallback_mode }}"', template)
        self.assertIn('saveUserPreference("voice_fallback_mode", value, control)', script)
        self.assertIn('voice_fallback_mode: "browser"', script)
        self.assertNotIn('localStorage.setItem("veyro-voice', script)


class SettingsFrontendContractTests(unittest.TestCase):
    def test_settings_workspace_has_real_sections_and_one_copy_of_each_control(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")

        self.assertIn('class="settings-nav"', template)
        for section in (
            "general", "appearance", "interface", "typewriter", "keyboard",
            "account", "subscription", "limits", "privacy",
        ):
            self.assertEqual(template.count(f'data-settings-section="{section}"'), 1)
            self.assertEqual(template.count(f'data-settings-panel="{section}"'), 1)
        self.assertGreater(
            template.index('id="settingsAppearanceSection"'),
            template.index('id="settingsPanel"'),
        )
        self.assertIn('id="appearancePanel"', template)
        self.assertIn('id="appearancePanelContent"', template)
        self.assertEqual(template.count('data-size-setting="text_size"'), 3)
        self.assertEqual(template.count('data-size-setting="icon_size"'), 3)
        self.assertEqual(template.count('id="accentColorPicker"'), 1)
        self.assertIn('function selectSettingsSection(section', script)
        self.assertIn('panel.hidden = panel.dataset.settingsPanel !== nextSection', script)
        self.assertIn('settingsPanel.dataset.activeSection', script)
        self.assertIn('document.getElementById("appearancePanel")', script)
        self.assertIn("function restoreAppearanceSectionToSettings()", script)
        self.assertIn("appearancePanelContent.appendChild(settingsAppearanceSection)", script)
        self.assertIn('savingSettings.has(key)', script)
        self.assertIn('userPreferences[key] = previous', script)
        self.assertIn('grid-template-columns: 168px minmax(0, 1fr);', css)
        self.assertIn('grid-template-columns: repeat(2, minmax(0, 1fr));', css)
        self.assertIn('env(safe-area-inset-bottom)', css)

    def test_settings_workspace_keeps_response_and_account_boundaries_honest(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")

        response_popover = template.split('id="responseModePopover"', 1)[1].split('</footer>', 1)[0]
        self.assertIn('id="thinkToggle"', response_popover)
        self.assertIn('id="deepResearchToggle"', response_popover)
        self.assertIn('id="settingsAccountSection"', template)
        self.assertIn('id="settingsPrivacySection"', template)
        self.assertIn('id="openSubscriptionFromSettings"', template)
        self.assertIn('id="openSubscriptionFromAccount"', template)
        for route in ("/privacy", "/acceptable-use", "/terms"):
            self.assertIn(f'href="{route}?from=settings"', template)
        self.assertIn('href="/logout"', template)
        self.assertIn('openSettingsPanel("appearance")', script)
        self.assertIn('id="responseStyleTrigger"', template)
        self.assertIn('role="listbox"', template)
        self.assertNotIn('<select id="responseStyleSetting"', template)
        self.assertIn("function chooseResponseStyle(value)", script)
        self.assertIn("function setResponseStyleOpen(open", script)
        self.assertIn("function toggleResponseStyleSelect()", script)
        self.assertIn("setResponseStyleOpen(!isResponseStyleOpen());", script)
        self.assertIn(".veyro-select-options[hidden]", css)
        self.assertIn('selectSettingsSection(initialSection);', script)
        self.assertIn('openSettingsPanel("limits")', script)

    def test_composer_delete_scroll_and_sidebar_use_saved_settings_contracts(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")

        keydown_scope = script.split('input.addEventListener("keydown"', 1)[1]
        keydown_scope = keydown_scope.split('input.addEventListener("input"', 1)[0]
        delete_scope = script.split("function deleteChat(id, button = null, chatTitle = \"\")", 1)[1]
        delete_scope = delete_scope.split("// AUTO REFRESH HISTORY", 1)[0]
        scroll_scope = script.split("function scrollChatToLatest(force = false)", 1)[1]
        scroll_scope = scroll_scope.split("// SHOW / HIDE TYPING", 1)[0]

        self.assertIn("!e.isComposing", keydown_scope)
        self.assertIn("userPreferences.send_with_enter", keydown_scope)
        self.assertIn("!userPreferences.confirm_chat_delete", delete_scope)
        self.assertIn("showDeleteChatModal(title, performDelete)", delete_scope)
        self.assertIn("userPreferences.auto_scroll_latest", scroll_scope)
        self.assertIn("chatWasNearLatest", scroll_scope)
        self.assertIn("flex: 1 1 auto", css)
        self.assertIn("#recentChats", css)
        self.assertIn("min-height: 0", css)
        self.assertIn("overflow-y:auto", css)
        self.assertIn('id="settingsPanel"', template)
        self.assertIn('data-setting="send_with_enter"', template)
        self.assertIn('data-setting="confirm_chat_delete"', template)
        self.assertIn('data-setting="auto_scroll_latest"', template)
        self.assertIn('id="accountProfileBtn"', template)
        self.assertIn('id="settingsAccountSection"', template)
        self.assertIn('accountProfileBtn.addEventListener("click"', script)
        self.assertIn('openSettingsPanel("account")', script)
        self.assertIn("account: settingsAccountSection", script)
        self.assertIn('target.scrollIntoView({ block: "nearest" })', script)
        self.assertIn("sidebar-account-copy", css)
        self.assertIn("text-overflow: ellipsis", css)
        self.assertIn(".sidebar.collapsed .sidebar-account-row", css)
        self.assertIn("html[data-theme=\"dark\"]", css)
        self.assertIn("html[data-theme=\"light\"]", css)
        self.assertIn("html[data-theme=\"glass\"]", css)
        self.assertIn("max-height: calc(100dvh - 100px)", css)
        self.assertIn("position: sticky", css)
        self.assertIn("scrollbar-width: thin", css)
        toggle_css = (ROOT / "static" / "liquid_toggle.css").read_text(encoding="utf-8")
        self.assertIn(".liquid-toggle-field > input[data-liquid-toggle]:checked", toggle_css)
        self.assertIn("html[data-theme=\"dark\"] .settings-panel", css)
        self.assertIn("html[data-theme=\"light\"] .settings-panel", css)
        self.assertIn("html[data-theme=\"glass\"] .settings-panel", css)
        self.assertIn('id="profileDisplayNameForm"', template)
        self.assertIn('id="profileDisplayName"', template)
        self.assertIn('id="profileEmail"', template)
        self.assertIn('id="openSubscriptionFromAccount"', template)
        self.assertIn('fetch("/api/profile"', script)
        self.assertIn("function renderProfile(profile)", script)
        self.assertIn("settings-profile-form", css)

    def test_recent_chat_active_state_uses_theme_tokens_and_preserves_focus_affordance(self):
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        active_scope = css.split("FINAL DESKTOP UI POLISH", 1)[1].split("Custom response-style", 1)[0]

        self.assertIn(".sidebar .recent-chat.active", active_scope)
        self.assertIn("var(--accent-color)", active_scope)
        self.assertIn("var(--surface-control)", active_scope)
        self.assertIn(".recent-chat.active:hover", active_scope)
        self.assertIn(".recent-chat:focus-visible", active_scope)
        self.assertIn('html[data-theme="glass"]', active_scope)

    def test_response_style_trigger_uses_one_toggle_state_and_keeps_inside_clicks_open(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        state_scope = script.split("function isResponseStyleOpen()", 1)[1]
        state_scope = state_scope.split("function renderResponseStyleSelect", 1)[0]
        outside_scope = script.split('document.addEventListener("click", function (event) {', 1)[1]
        outside_scope = outside_scope.split("if (\n        settingsPanel", 1)[0]

        self.assertIn("responseStyleOptions.hidden = !nextOpen;", state_scope)
        self.assertIn('setAttribute("aria-expanded", String(nextOpen))', state_scope)
        self.assertIn("toggleResponseStyleSelect();", script)
        self.assertIn("!responseStyleControl?.contains(event.target)", outside_scope)
        self.assertIn(".veyro-select-options[hidden]", css)


class ProfileApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:12]
        self.user_a_email = f"profile-a-{suffix}@example.com"
        self.user_b_email = f"profile-b-{suffix}@example.com"
        self.user_a = self._create_user(self.user_a_email)
        self.user_b = self._create_user(self.user_b_email)

    def tearDown(self):
        for user_id in (self.user_a, self.user_b):
            try:
                delete_user(user_id)
            except Exception:
                pass

    def _create_user(self, email):
        create_user(email.split("@", 1)[0], email, "test-pass-123")
        return get_user_by_email(email)["id"]

    def _login(self, user_id):
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = user_id
            session_data["role"] = "user"

    def test_profile_requires_authentication(self):
        self.assertEqual(self.client.get("/api/profile").status_code, 401)
        self.assertEqual(
            self.client.patch("/api/profile", json={"display_name": "Ada"}).status_code,
            401,
        )

    def test_profile_name_is_persisted_unicode_and_reflected_by_get(self):
        self._login(self.user_a)
        response = self.client.patch("/api/profile", json={"display_name": "  Sujeet  Bajpai  你好 "})
        self.assertEqual(response.status_code, 200)
        profile = response.get_json()["profile"]
        self.assertEqual(profile["display_name"], "Sujeet Bajpai 你好")
        self.assertEqual(profile["email"], self.user_a_email)
        self.assertEqual(set(profile), {"display_name", "email", "initials"})

        reloaded = self.client.get("/api/profile")
        self.assertEqual(reloaded.status_code, 200)
        self.assertEqual(reloaded.get_json()["profile"], profile)
        self.assertEqual(get_user_by_email(self.user_a_email)["display_name"], "Sujeet Bajpai 你好")

    def test_profile_rejects_unsafe_or_cross_account_payloads(self):
        self._login(self.user_a)
        invalid_payloads = (
            {},
            {"display_name": ""},
            {"display_name": " "},
            {"display_name": "x" * 81},
            {"display_name": 42},
            {"display_name": "Ada", "user_id": self.user_b},
            {"display_name": "Ada", "email": self.user_b_email},
            {"display_name": "Ada", "plan": "pro"},
            {"display_name": "Ada", "role": "admin"},
        )
        for payload in invalid_payloads:
            self.assertEqual(self.client.patch("/api/profile", json=payload).status_code, 400)
        self.assertNotEqual(get_user_by_email(self.user_b_email)["display_name"], "Ada")

    def test_legacy_profile_uses_username_fallback_without_writing_it(self):
        conn = connect_db()
        try:
            conn.execute("UPDATE users SET display_name = NULL WHERE id = ?", (self.user_a,))
            conn.commit()
        finally:
            conn.close()
        self._login(self.user_a)
        response = self.client.get("/api/profile")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["profile"]["display_name"],
            self.user_a_email.split("@", 1)[0],
        )
