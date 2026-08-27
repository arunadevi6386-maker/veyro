from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class LinkRenderingContractTests(unittest.TestCase):
    def test_renderer_builds_safe_links_without_html_injection(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        self.assertIn('return ["http:", "https:"].includes(url.protocol)', script)
        self.assertIn('link.rel = "noopener noreferrer"', script)
        self.assertIn('link.textContent = label', script)
        self.assertIn('rawUrl.replace(/[.,;:!?]+$/, "")', script)
        self.assertIn('https?:\\/\\/[^\\s<]+', script)
        self.assertNotIn("innerHTML", script[script.index("function safeExternalUrl"):script.index("function createResponseCopyButton")])

    def test_all_existing_themes_keep_links_and_pdf_actions_tappable(self):
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        for theme in ("dark", "light", "glass"):
            self.assertIn(f'data-theme-choice="{theme}"', template)
        self.assertIn(".veyro-response-link:focus-visible", css)
        self.assertIn(".assistant-generated-file-actions a:focus-visible", css)
        self.assertIn("touch-action: manipulation", css)


if __name__ == "__main__":
    unittest.main()
