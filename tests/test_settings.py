import pathlib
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
        for route in ("/privacy", "/acceptable-use", "/terms", "/logout"):
            self.assertIn(f'href="{route}"', settings_panel)
        for route in ("/privacy", "/acceptable-use", "/terms"):
            self.assertEqual(self.client.get(route).status_code, 200)
        self.assertIn('id="settingsAccountSection"', settings_panel)
        self.assertNotIn('user_id', settings_panel)


class SettingsFrontendContractTests(unittest.TestCase):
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
        self.assertIn("settingsAccountSection.scrollIntoView", script)
        self.assertIn("sidebar-account-copy", css)
        self.assertIn("text-overflow: ellipsis", css)
        self.assertIn(".sidebar.collapsed .sidebar-account-row", css)
        self.assertIn("html[data-theme=\"dark\"]", css)
        self.assertIn("html[data-theme=\"light\"]", css)
        self.assertIn("html[data-theme=\"glass\"]", css)
        self.assertIn("max-height: calc(100dvh - 100px)", css)
        self.assertIn("position: sticky", css)
        self.assertIn("scrollbar-width: thin", css)
        self.assertIn(".settings-toggle-row input:checked", css)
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
