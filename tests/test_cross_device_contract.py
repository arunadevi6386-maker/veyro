from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CrossDeviceContractTests(unittest.TestCase):
    def test_every_user_facing_page_uses_the_safe_area_viewport_contract(self):
        for name in (
            "index.html", "index_v2.html", "login.html", "register.html", "dashbord.html",
            "admin.html", "privacy.html", "terms.html", "acceptable_use.html", "google_consent.html",
        ):
            with self.subTest(template=name):
                source = (ROOT / "templates" / name).read_text(encoding="utf-8")
                self.assertIn('name="viewport"', source)
                self.assertIn("viewport-fit=cover", source)

    def test_mobile_chat_uses_safe_side_insets_without_touching_keyboard_rules(self):
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        self.assertIn("env(safe-area-inset-left)", css)
        self.assertIn("env(safe-area-inset-right)", css)
        self.assertIn("var(--keyboard-offset, 0px)", css)
        self.assertIn("@supports not ((backdrop-filter", css)
        self.assertIn("-webkit-overflow-scrolling: touch", css)

    def test_clipboard_and_dynamic_viewport_have_progressive_fallbacks(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        admin = (ROOT / "static" / "admin.css").read_text(encoding="utf-8")
        dashboard = (ROOT / "static" / "dashbord.css").read_text(encoding="utf-8")
        self.assertIn("navigator.clipboard && navigator.clipboard.writeText && window.isSecureContext", script)
        self.assertIn('document.execCommand("copy")', script)
        self.assertIn("if (window.visualViewport)", script)
        self.assertIn("height: 100vh;\n    height: 100dvh;", admin)
        self.assertIn("height:100vh;", dashboard)
        self.assertIn("height:100dvh;", dashboard)


if __name__ == "__main__":
    unittest.main()
