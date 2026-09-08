from pathlib import Path
import unittest
import uuid

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import create_conversation, create_user, delete_user, get_user_by_email


ROOT = Path(__file__).resolve().parents[1]


class InterfaceSizingPreferenceTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        email = f"sizing-{uuid.uuid4().hex[:10]}@example.com"
        create_user("sizing", email, "test-pass-123")
        self.user = get_user_by_email(email)
        conversation = create_conversation(self.user["id"], "Sizing")
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = self.user["id"]
            session_data["role"] = "user"
            session_data["conversation_id"] = conversation

    def tearDown(self):
        delete_user(self.user["id"])

    def test_sizes_default_persist_independently_and_reset_to_default(self):
        defaults = self.client.get("/api/settings").get_json()["preferences"]
        self.assertEqual(defaults["text_size"], "default")
        self.assertEqual(defaults["icon_size"], "default")

        changed = self.client.patch("/api/settings", json={
            "text_size": "small",
            "icon_size": "large",
        })
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(changed.get_json()["preferences"]["text_size"], "small")
        self.assertEqual(changed.get_json()["preferences"]["icon_size"], "large")
        reloaded = self.client.get("/api/settings").get_json()["preferences"]
        self.assertEqual(reloaded["text_size"], "small")
        self.assertEqual(reloaded["icon_size"], "large")

        reset = self.client.patch("/api/settings", json={
            "text_size": "default",
            "icon_size": "default",
        })
        self.assertEqual(reset.status_code, 200)
        self.assertEqual(reset.get_json()["preferences"]["text_size"], "default")
        self.assertEqual(reset.get_json()["preferences"]["icon_size"], "default")

    def test_size_values_are_whitelisted(self):
        for payload in (
            {"text_size": "huge"},
            {"icon_size": True},
            {"text_size": "small", "icon_size": "unknown"},
        ):
            self.assertEqual(self.client.patch("/api/settings", json=payload).status_code, 400)


class InterfaceSizingAndScrollFadeFrontendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        cls.script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

    def test_size_controls_are_independent_account_preferences_with_reset(self):
        self.assertIn('data-size-setting="text_size"', self.template)
        self.assertIn('data-size-setting="icon_size"', self.template)
        self.assertIn('data-size-value="small"', self.template)
        self.assertIn('data-size-value="default"', self.template)
        self.assertIn('data-size-value="large"', self.template)
        self.assertIn('text_size: "default"', self.script)
        self.assertIn('icon_size: "default"', self.script)
        self.assertIn("function applyInterfaceSizing()", self.script)
        self.assertIn('root.dataset.textSize = textSize;', self.script)
        self.assertIn('root.dataset.iconSize = iconSize;', self.script)
        reset_scope = self.script.split("if (resetAppearance)", 1)[1].split("function openAppearancePanel", 1)[0]
        self.assertIn('saveUserPreference("text_size", "default")', reset_scope)
        self.assertIn('saveUserPreference("icon_size", "default")', reset_scope)

    def test_scaling_is_variable_driven_and_preserves_shell_dimensions(self):
        self.assertIn("--veyro-text-scale", self.css)
        self.assertIn("--veyro-icon-scale", self.css)
        self.assertIn('html[data-text-size="small"]', self.css)
        self.assertIn('html[data-text-size="large"]', self.css)
        self.assertIn('html[data-icon-size="small"]', self.css)
        self.assertIn('html[data-icon-size="large"]', self.css)
        self.assertIn('html[data-theme="dark"]', self.css)
        self.assertIn('html[data-theme="light"]', self.css)
        self.assertIn('html[data-theme="glass"]', self.css)
        self.assertIn("Scale text and visual icon layers only", self.css)
        self.assertIn("--veyro-response-body-size", self.css)
        self.assertIn("--veyro-response-h1-size", self.css)
        self.assertIn(".message :is(.text, .veyro-markdown)", self.css)
        self.assertIn(".veyro-markdown h1 { font-size: var(--veyro-response-h1-size); }", self.css)
        self.assertIn(".veyro-markdown h2 { font-size: var(--veyro-response-h2-size); }", self.css)
        self.assertIn("#message { line-height: 20px; }", self.css)
        self.assertIn(".bottom :is(.tool-btn, .send-btn)::before", self.css)
        self.assertIn('html[data-icon-size="small"] .bottom :is(.tool-btn, .send-btn)::before { inset: 3px; }', self.css)
        self.assertIn('html[data-icon-size="large"] .bottom :is(.tool-btn, .send-btn)::before { inset: -1px; }', self.css)
        self.assertIn(".skill-item-icon", self.css)
        self.assertIn(".sidebar-account-avatar", self.css)
        self.assertIn("flex-basis: 32px;", self.css)
        self.assertIn("flex-basis: 40px;", self.css)
        self.assertNotIn('sidebar-profile-button) {\n    width: 32px;', self.css)
        self.assertNotIn("transform: scale", self.css.split("ACCOUNT PREFERENCE: TEXT + ICON SCALE", 1)[1].split("TOP SCROLL FADE", 1)[0])

    def test_small_composer_icons_have_compact_tiles_without_the_outer_border_ring(self):
        polish_scope = self.css.split("FINAL ICON, MODE PILL + RECENT CHAT POLISH", 1)[1]
        self.assertIn('html[data-icon-size="small"] .bottom :is(.tool-btn, .send-btn)', polish_scope)
        small_rule = polish_scope.split('html[data-icon-size="small"] .bottom :is(.tool-btn, .send-btn)', 1)[1].split("}", 1)[0]
        self.assertIn("border-color: transparent;", small_rule)
        self.assertIn(".bottom :is(.tool-btn, .send-btn)::before", self.css)
        self.assertIn("pointer-events: none;", self.css)
        self.assertIn(":focus-visible", self.css)

    def test_top_fade_is_opt_in_noninteractive_and_settings_is_excluded(self):
        self.assertIn("function installTopScrollFade(container)", self.script)
        self.assertIn('container.closest("#settingsPanel")', self.script)
        self.assertIn("installTopScrollFade(chat);", self.script)
        self.assertIn("installTopScrollFade(recentChats);", self.script)
        self.assertIn("installTopScrollFade(historyList);", self.script)
        fade_scope = self.css.split("TOP SCROLL FADE", 1)[1].split("/* Appearance is its own scroll surface", 1)[0]
        self.assertIn(".top-scroll-fade-active", fade_scope)
        self.assertIn("mask-image: linear-gradient", fade_scope)
        mask_rule = fade_scope.split(".top-scroll-fade-active", 1)[1].split("}", 1)[0]
        self.assertNotIn("pointer-events", mask_rule)
        self.assertNotIn("::before", mask_rule)
        self.assertNotIn("#settingsPanel", fade_scope)
        self.assertNotIn("#fff", fade_scope.lower())

    def test_chat_has_a_noninteractive_bottom_fade_without_the_old_composer_divider(self):
        fade_scope = self.css.split("TOP SCROLL FADE", 1)[1]
        self.assertIn("#chat {", fade_scope)
        self.assertIn("#chat.top-scroll-fade-active", fade_scope)
        self.assertIn("calc(100% - 34px)", fade_scope)
        self.assertNotIn("COMPOSER TOP FEATHER", self.css)
        self.assertNotIn(".bottom .input-box::before", self.css)
        self.assertNotIn("pointer-events", fade_scope.split("#chat {", 1)[1].split(".appearance-panel", 1)[0])

    def test_appearance_is_an_independent_safe_area_scroll_surface(self):
        appearance_scope = self.css.split("Appearance is its own scroll surface", 1)[1]
        self.assertIn("overflow-y: auto;", appearance_scope)
        self.assertIn("overscroll-behavior: contain;", appearance_scope)
        self.assertIn("max-height: calc(100dvh - 96px);", appearance_scope)
        self.assertIn("env(safe-area-inset-bottom)", appearance_scope)
        self.assertIn(".appearance-panel::-webkit-scrollbar", self.css)
        self.assertIn('class="appearance-section appearance-size-section"', self.template)

    def test_recent_chats_fills_the_sidebar_and_has_combined_top_bottom_fades(self):
        polish_scope = self.css.split("FINAL ICON, MODE PILL + RECENT CHAT POLISH", 1)[1]
        self.assertIn(".sidebar .recent-section", polish_scope)
        self.assertIn("flex: 1 1 auto;", polish_scope)
        self.assertIn("padding-bottom: 0;", polish_scope)
        self.assertIn(".sidebar #recentChats", polish_scope)
        self.assertIn("calc(100% - 26px)", polish_scope)
        self.assertIn(".sidebar #recentChats.top-scroll-fade-active", polish_scope)
        recent_mask = polish_scope.split(".sidebar #recentChats {", 1)[1].split("@media (max-width: 768px)", 1)[0]
        self.assertNotIn("pointer-events", recent_mask)
        self.assertIn(".sidebar-footer", self.css)


if __name__ == "__main__":
    unittest.main()
