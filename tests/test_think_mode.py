"""End-to-end contracts for Veyro's independent Think capability."""

from pathlib import Path
import unittest
import uuid
from unittest.mock import patch

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app, build_chat_messages
from database import create_conversation, create_user, delete_user, get_user_by_email
from services.ai import MAX_TOKENS
from services.model_router import TEXT_GENERAL, TEXT_REASONING
from services.prompt_generation import build_prompt_generation_messages
from services.prompts import THINK_MODE_BLOCK, compose_system_prompt


ROOT = Path(__file__).resolve().parents[1]


class ThinkModeRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email = f"think-{suffix}@example.com"
        create_user("thinkuser", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conversation = create_conversation(self.user["id"], "Think")
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = self.user["id"]
            session_data["role"] = "user"
            session_data["conversation_id"] = self.conversation

    def tearDown(self):
        delete_user(self.user["id"])

    def test_think_is_off_by_default_and_persists_per_user(self):
        initial = self.client.get("/api/settings")
        self.assertEqual(initial.status_code, 200)
        self.assertFalse(initial.get_json()["preferences"]["think_enabled"])

        changed = self.client.patch("/api/settings", json={"think_enabled": True})
        self.assertEqual(changed.status_code, 200)
        self.assertTrue(changed.get_json()["preferences"]["think_enabled"])
        self.assertTrue(self.client.get("/api/settings").get_json()["preferences"]["think_enabled"])

        disabled = self.client.patch("/api/settings", json={"think_enabled": False})
        self.assertFalse(disabled.get_json()["preferences"]["think_enabled"])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="Normal answer")
    def test_off_uses_the_current_normal_route(self, complete, _limited):
        response = self.client.post("/ask", data={
            "message": "hi",
            "response_mode": "normal",
            "think_enabled": "false",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["think_enabled"])
        self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_GENERAL)
        self.assertNotIn("Think capability: Enabled", complete.call_args.args[0][0]["content"])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="Reasoned answer")
    def test_on_routes_multiple_messages_to_reasoning_without_changing_response_mode(self, complete, _limited):
        for message in ("compare two database designs", "include migration edge cases"):
            response = self.client.post("/ask", data={
                "message": message,
                "response_mode": "fast",
                "effective_mode": "think",
                "think_enabled": "true",
            })
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.get_json()["think_enabled"])
            self.assertEqual(response.get_json()["effective_mode"], "think")
            self.assertEqual(response.get_json()["response_mode"], "fast")
            self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_REASONING)
            self.assertEqual(complete.call_args.kwargs["max_tokens"], MAX_TOKENS)
            self.assertIn("Think capability: Enabled", complete.call_args.args[0][0]["content"])

    def test_think_prompt_requests_a_summary_not_private_reasoning(self):
        prompt = compose_system_prompt("normal", think_enabled=True)
        self.assertIn(THINK_MODE_BLOCK.strip(), prompt)
        self.assertIn("do not reveal hidden chain-of-thought", prompt)
        self.assertNotIn("Think capability: Enabled", compose_system_prompt("normal"))

    def test_builder_keeps_normal_canonical_prompt_when_think_is_off(self):
        standard = build_chat_messages(self.conversation)
        thinking = build_chat_messages(self.conversation, think_enabled=True)
        self.assertNotIn("Think capability: Enabled", standard[0]["content"])
        self.assertIn("Think capability: Enabled", thinking[0]["content"])

    def test_generate_prompt_can_use_think_context_without_enabling_it(self):
        prompt_request, _messages = build_prompt_generation_messages(
            "compare two database migration approaches",
            mode="think",
        )
        self.assertEqual(prompt_request.task_family, "reasoning")


class ThinkModeFrontendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        cls.script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

    def test_think_is_a_response_control_not_a_skills_entry(self):
        panel = self.template.split('id="skillsPanel"', 1)[1].split('id="historyPanel"', 1)[0]
        response_controls = self.template.split('id="responseModePopover"', 1)[1].split('id="visionBtn"', 1)[0]
        self.assertNotIn('id="thinkToggle"', panel)
        self.assertNotIn('id="deepResearchToggle"', panel)
        self.assertIn('class="skills-empty"', panel)
        self.assertIn('id="thinkToggle"', response_controls)
        self.assertIn('role="switch"', response_controls)
        self.assertIn('aria-checked="false"', response_controls)

    def test_request_snapshot_sends_one_visible_authoritative_text_mode(self):
        self.assertIn("think_enabled: false", self.script)
        self.assertIn("deep_research_enabled: false", self.script)
        self.assertIn("thinkEnabled: Boolean(userPreferences.think_enabled)", self.script)
        self.assertIn("effectiveMode: currentEffectiveTextMode()", self.script)
        self.assertIn('formData.append("effective_mode", snapshot.effectiveMode);', self.script)
        self.assertIn('formData.append("think_enabled", String(snapshot.thinkEnabled));', self.script)
        self.assertIn("function toggleThink()", self.script)
        self.assertIn('saveUserPreference("think_enabled"', self.script)
        self.assertIn('return responseMode === "smart" ? "deep_think" : "think";', self.script)
        self.assertIn('think: "Think"', self.script)
        self.assertIn('deep_think: "Deep Think"', self.script)

    def test_response_controls_are_theme_and_accent_token_based(self):
        self.assertIn(".skills-menu", self.css)
        self.assertIn("position: fixed;", self.css.split(".skills-menu", 1)[1].split(".skills-menu[hidden]", 1)[0])
        self.assertIn(".response-mode-capability-toggle.is-active", self.css)
        self.assertIn("var(--accent-color)", self.css)
        self.assertIn(".response-mode-capability-toggle:focus-visible", self.css)
        self.assertIn("width: min(292px, calc(100vw - 20px));", self.css)
        self.assertIn("var(--surface-text)", self.css.split(".skills-menu", 1)[1].split(".skill-item", 1)[0])

    def test_compact_popup_toggles_positions_and_dismisses_like_other_menus(self):
        popup_scope = self.script.split("function positionSkillsPanel", 1)[1].split("function showHistoryRowMenu", 1)[0]
        self.assertIn("const triggerRect = trigger.getBoundingClientRect();", popup_scope)
        self.assertIn("skillsPanelAnchorRect", popup_scope)
        self.assertIn("function refreshSkillsPanelAnchorFromTrigger()", self.script)
        self.assertIn("isMobileSidebarLayout()", self.script)
        self.assertIn("window.visualViewport.addEventListener", popup_scope)
        self.assertIn("scheduleSkillsPanelPosition", popup_scope)
        self.assertIn("skillsPanel.hidden = false", popup_scope)
        self.assertIn("if (!skillsPanel.hidden && skillsPanelTrigger === trigger)", popup_scope)
        self.assertIn('event.key === "Escape"', self.script)
        self.assertIn("!skillsPanel.contains(event.target)", self.script)
        self.assertIn("!skillsPanelTrigger?.contains(event.target)", self.script)
        self.assertIn("closeResponseModePopover();", self.script.split("function toggleThink()", 1)[1].split("async function saveUserPreference", 1)[0])


if __name__ == "__main__":
    unittest.main()
