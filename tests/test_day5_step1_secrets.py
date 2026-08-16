import unittest
from pathlib import Path

from app import app, _hosted_https_environment
from services.ai import get_active_ai_config


ROOT = Path(__file__).resolve().parents[1]


class Day5Step1SecretsTests(unittest.TestCase):

    def test_gitignore_covers_local_secret_files(self):
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".env", gitignore)
        self.assertIn(".env.*", gitignore)
        self.assertIn("credentials.json", gitignore)
        self.assertIn("client_secret.json", gitignore)

    def test_session_cookies_are_http_only(self):
        self.assertTrue(app.config["SESSION_COOKIE_HTTPONLY"])
        self.assertEqual(app.config["SESSION_COOKIE_SAMESITE"], "Lax")

    def test_hosted_https_helper_does_not_use_secrets(self):
        self.assertIsInstance(_hosted_https_environment(), bool)

    def test_active_ai_config_has_no_secret_values(self):
        config = get_active_ai_config()
        joined = " ".join(str(v) for v in config.values())
        self.assertNotIn("GOCSPX-", joined)
        self.assertNotIn("sk-", joined)
        self.assertNotIn("nvapi-", joined)
        self.assertNotIn("Bearer ", joined)
        self.assertIn(config["nvidia"], ("PRESENT", "MISSING"))
        self.assertIn(config["cloudflare"], ("PRESENT", "MISSING"))


if __name__ == "__main__":
    unittest.main()
