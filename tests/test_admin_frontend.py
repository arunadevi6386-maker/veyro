from pathlib import Path
import unittest

import tinycss2


ROOT = Path(__file__).resolve().parents[1]


class AdminFrontendContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.javascript = (ROOT / "static" / "admin.js").read_text(encoding="utf-8")
        cls.styles = (ROOT / "static" / "admin.css").read_text(encoding="utf-8")
        cls.template = (ROOT / "templates" / "admin.html").read_text(encoding="utf-8")

    def test_dashboard_has_all_required_navigation_sections(self):
        for section in (
            "overview", "users", "roles", "moderation", "ai-usage",
            "attachments", "legal", "audit", "health", "settings",
        ):
            self.assertIn(f'data-panel="{section}"', self.template)

    def test_dom_rendering_avoids_unsafe_html_and_native_popups(self):
        self.assertNotIn(".innerHTML", self.javascript)
        self.assertNotIn("document.write", self.javascript)
        self.assertNotIn("alert(", self.javascript)
        self.assertNotIn("confirm(", self.javascript)
        self.assertNotIn("onclick=", self.template.lower())

    def test_single_api_client_handles_csrf_abort_errors_and_csv(self):
        self.assertIn("async function api(", self.javascript)
        self.assertIn("AbortController", self.javascript)
        self.assertIn('headers.set("X-CSRF-Token"', self.javascript)
        self.assertIn('responseType === "blob"', self.javascript)
        self.assertEqual(self.javascript.count("await fetch("), 1)

    def test_handlers_initialize_once_and_async_states_are_present(self):
        self.assertEqual(self.javascript.count("initializeAdmin();"), 1)
        self.assertEqual(self.javascript.count("bindEvents();"), 1)
        for contract in ("skeleton(", "emptyState(", "errorState(", "Retry", "requestReauthentication("):
            self.assertIn(contract, self.javascript)

    def test_accessibility_and_dialog_contracts_exist(self):
        self.assertIn('aria-live="polite"', self.template)
        self.assertIn('aria-labelledby="dialogTitle"', self.template)
        self.assertIn("trapDialogFocus", self.javascript)
        self.assertIn('event.key === "Escape"', self.javascript)
        self.assertIn(":focus-visible", self.styles)

    def test_responsive_layout_covers_desktop_tablet_phone_and_390px(self):
        for breakpoint in ("1180px", "900px", "768px", "600px", "390px"):
            self.assertIn(f"max-width: {breakpoint}", self.styles)
        self.assertIn("overflow-x: hidden", self.styles)
        self.assertIn("dataset: { label }", self.javascript)

    def test_css_has_no_top_level_parser_errors(self):
        parsed = tinycss2.parse_stylesheet(self.styles, skip_comments=False, skip_whitespace=False)
        errors = [item for item in parsed if item.type == "error"]
        self.assertEqual(errors, [])

    def test_authoritative_appearance_themes_and_reduced_motion_are_supported(self):
        self.assertIn('data-theme="light"', self.styles)
        self.assertIn('data-theme="glass"', self.styles)
        self.assertIn('data-theme="monochrome"', self.styles)
        self.assertIn(
            '["system", "dark", "light", "glass", "monochrome"].includes(theme)',
            self.template,
        )
        self.assertIn("root.dataset.themePreference = preference", self.template)
        self.assertIn('preference === "system"', self.template)
        self.assertIn('window.matchMedia("(prefers-color-scheme: light)")', self.template)
        self.assertIn('root.dataset.theme !== "monochrome"', self.template)
        self.assertIn('--admin-bg: #080808', self.styles)
        self.assertIn('--accent-color: #f2f2f2', self.styles)
        self.assertIn("prefers-reduced-motion: reduce", self.styles)
        self.assertIn("prefers-reduced-transparency: reduce", self.styles)


if __name__ == "__main__":
    unittest.main()
