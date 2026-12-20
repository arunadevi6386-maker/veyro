from pathlib import Path
import unittest
import uuid
from unittest.mock import patch

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import create_conversation, create_user, delete_user, get_assistant_message_sources, get_user_by_email
from services.ai import MAX_TOKENS
from services.model_router import TEXT_REASONING
from services.research import DeepResearchUnavailableError, append_verified_source_links, build_deep_research_context


ROOT = Path(__file__).resolve().parents[1]
SOURCES = [
    {"title": "Primary source", "url": "https://example.com/primary", "domain": "example.com", "snippet": "Primary evidence", "source_type": "deep_research"},
    {"title": "Independent source", "url": "https://example.org/independent", "domain": "example.org", "snippet": "Independent evidence", "source_type": "deep_research"},
]


class DeepResearchRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        email = f"research-{uuid.uuid4().hex[:10]}@example.com"
        create_user("researcher", email, "test-pass-123")
        self.user = get_user_by_email(email)
        self.conversation = create_conversation(self.user["id"], "Research")
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = self.user["id"]
            session_data["role"] = "user"
            session_data["conversation_id"] = self.conversation

    def tearDown(self):
        delete_user(self.user["id"])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="Research answer")
    @patch("app.build_deep_research_context", return_value=("Research prompt", SOURCES))
    def test_deep_research_uses_one_research_context_and_persists_only_retrieved_sources(self, research, complete, _limited):
        response = self.client.post("/ask", data={
            "message": "Compare current approaches",
            "response_mode": "normal",
            "effective_mode": "deep_research",
            "deep_research_enabled": "true",
        })
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["deep_research_enabled"])
        self.assertEqual(payload["effective_mode"], "deep_research")
        research.assert_called_once()
        self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_REASONING)
        self.assertEqual(complete.call_args.kwargs["max_tokens"], MAX_TOKENS)
        self.assertIn("Deep Research capability: Enabled", complete.call_args.args[0][0]["content"])
        self.assertIn("Verified sources", payload["reply"])
        persisted = get_assistant_message_sources(self.user["id"], payload["assistant_message_id"])
        self.assertEqual([source["url"] for source in persisted], [source["url"] for source in SOURCES])
        self.assertTrue(all(source["type"] == "deep_research" for source in persisted))

    @patch("app.enforce_limit", return_value=None)
    @patch("app.build_deep_research_context", side_effect=DeepResearchUnavailableError())
    @patch("app.complete_text")
    def test_unavailable_search_fails_clearly_without_model_or_fake_citations(self, complete, _research, _limited):
        response = self.client.post("/ask", data={"message": "Research this", "deep_research_enabled": "true"})
        self.assertEqual(response.status_code, 503)
        payload = response.get_json()
        self.assertEqual(payload["error_code"], "deep_research_unavailable")
        self.assertTrue(payload["retryable"])
        complete.assert_not_called()

    @patch("services.research.internet_search")
    def test_research_service_requires_multiple_real_sources_and_appends_only_them(self, search):
        search.return_value = {"results": [
            {"title": "One", "url": "https://one.example/path", "content": "one"},
            {"title": "Two", "url": "https://two.example/path", "content": "two"},
        ]}
        context, sources = build_deep_research_context("Question", "Question")
        self.assertIn("Verified source 1", context)
        result = append_verified_source_links("Answer", sources)
        self.assertIn("https://one.example/path", result)
        self.assertIn("https://two.example/path", result)
        self.assertNotIn("invented.example", result)


class DeepResearchFrontendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        cls.script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

    def test_popup_order_accessibility_and_state_contract(self):
        panel = self.template.split('id="skillsPanel"', 1)[1].split('id="historyPanel"', 1)[0]
        response_controls = self.template.split('id="responseModePopover"', 1)[1].split('id="visionBtn"', 1)[0]
        self.assertNotIn('id="thinkToggle"', panel)
        self.assertNotIn('id="deepResearchToggle"', panel)
        self.assertLess(response_controls.index('id="thinkToggle"'), response_controls.index('id="deepResearchToggle"'))
        self.assertIn('role="switch"', response_controls)
        self.assertIn("Deep Research", response_controls)
        self.assertIn("function toggleDeepResearch()", self.script)
        self.assertIn('formData.append("deep_research_enabled", String(snapshot.deepResearchEnabled));', self.script)
        self.assertIn("Searching", self.script)
        self.assertIn("Preparing answer", self.script)

    def test_popup_uses_shared_theme_and_accent_tokens_without_fixed_active_color(self):
        scope = self.css.split(".response-mode-capabilities", 1)[1].split("@media", 1)[0]
        self.assertIn("var(--surface-text)", scope)
        self.assertIn("var(--surface-control", scope)
        self.assertIn("var(--accent-color)", scope)
        self.assertIn('html[data-theme="glass"] .skills-menu', self.css)
        self.assertNotIn("#ff", scope.lower())


if __name__ == "__main__":
    unittest.main()
