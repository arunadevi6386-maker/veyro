"""Contracts for the composer Generate Prompt feature."""

from pathlib import Path
import unittest
import uuid
from unittest.mock import patch

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import create_conversation, create_user, delete_user, get_user_by_email, load_messages
from services.ai import ProviderUnavailableError
from services.model_router import TEXT_FAST, TEXT_GENERAL
from services.prompt_generation import (
    PromptGenerationValidationError,
    build_prompt_generation_messages,
    detect_task_family,
    validate_prompt_generation_input,
)


ROOT = Path(__file__).resolve().parents[1]


class PromptGenerationValidationTests(unittest.TestCase):
    def test_empty_and_casual_inputs_are_rejected_without_provider_work(self):
        for value in ("", "hello", "hi bro", "ok thanks", "bye bhai"):
            with self.subTest(value=value):
                with self.assertRaises(PromptGenerationValidationError):
                    validate_prompt_generation_input(value)

    def test_meaningful_short_task_is_accepted(self):
        self.assertEqual(validate_prompt_generation_input("fix login bug"), "fix login bug")

    def test_task_families_cover_modes_and_intent(self):
        cases = (
            ("fix login bug", "chat", "normal", "coding"),
            ("a calm mountain sunrise", "image", "normal", "image"),
            ("a cyclist rides through rain", "video", "normal", "video"),
            ("compare current battery technologies with sources", "chat", "normal", "research"),
            ("solve this architecture tradeoff carefully", "think", "smart", "reasoning"),
            ("write a friendly launch email", "chat", "normal", "writing"),
        )
        for text, mode, response_mode, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(detect_task_family(text, mode, response_mode), expected)

    def test_message_builder_keeps_original_constraints_in_provider_input(self):
        request, messages = build_prompt_generation_messages(
            "Fix Acme login API error in Python; keep the 30 second timeout.",
            "chat",
            "normal",
        )
        self.assertEqual(request.task_family, "coding")
        self.assertEqual(messages[-1]["content"], "Fix Acme login API error in Python; keep the 30 second timeout.")
        self.assertIn("Preserve every supplied name, number", messages[0]["content"])


class GeneratePromptRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email = f"generate-prompt-{suffix}@example.com"
        create_user("promptuser", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conversation = create_conversation(self.user["id"], "Prompt generation")
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = self.user["id"]
            session_data["role"] = "user"
            session_data["conversation_id"] = self.conversation

    def tearDown(self):
        delete_user(self.user["id"])

    def test_route_requires_authentication(self):
        anonymous = app.test_client().post("/generate_prompt", json={"text": "fix login bug"})
        self.assertEqual(anonymous.status_code, 401)

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="Improve the existing login flow and preserve its 30 second timeout.")
    def test_route_uses_fast_router_and_never_sends_a_message(self, complete, _limited):
        response = self.client.post("/generate_prompt", json={
            "text": "fix Acme login bug with 30 second timeout",
            "mode": "chat",
            "response_mode": "normal",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("30 second", response.get_json()["prompt"])
        self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_FAST)
        self.assertEqual(complete.call_args.args[0][-1]["content"], "fix Acme login bug with 30 second timeout")
        self.assertEqual(load_messages(self.conversation), [])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="Hi there")
    def test_normal_short_chat_message_still_uses_ask_not_prompt_generation(self, complete, _limited):
        response = self.client.post("/ask", data={"message": "hi", "response_mode": "normal"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["reply"], "Hi there")
        self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_GENERAL)

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text")
    def test_invalid_input_cannot_bypass_backend_validation(self, complete, _limited):
        response = self.client.post("/generate_prompt", json={"text": "hello"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "invalid_prompt_input")
        complete.assert_not_called()

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", side_effect=ProviderUnavailableError("configured", "text_fast"))
    def test_provider_timeout_returns_a_safe_retryable_error(self, _complete, _limited):
        response = self.client.post("/generate_prompt", json={"text": "fix login bug safely"})
        self.assertEqual(response.status_code, 503)
        self.assertTrue(response.get_json()["retryable"])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", side_effect=RuntimeError("provider secret should not leak"))
    def test_provider_failure_is_safe_and_does_not_echo_input(self, _complete, _limited):
        response = self.client.post("/generate_prompt", json={"text": "fix confidential login bug now"})
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.get_json()["error"], "Something went wrong. Please try again.")


class GeneratePromptFrontendContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        cls.script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

    def test_right_aligned_control_is_above_textarea_with_accessible_state(self):
        control = self.template.split('class="prompt-generation-utility"', 1)[1].split('<!-- Message -->', 1)[0]
        self.assertIn('id="generatePromptBtn"', control)
        self.assertIn('id="promptGenerationUtility"', self.template)
        self.assertIn('class="prompt-generation-utility" hidden', self.template)
        self.assertIn('aria-label="Generate a stronger prompt from your draft"', control)
        self.assertLess(self.template.index('class="prompt-generation-utility"'), self.template.index('id="message"'))
        self.assertIn("justify-content: flex-end;", self.css)
        self.assertIn(".generate-prompt-btn:focus-visible", self.css)
        self.assertIn("@media (max-width: 420px)", self.css)

    def test_control_uses_the_main_composer_without_auto_send_or_new_provider_client(self):
        flow = self.script.split("async function generatePromptFromComposer()", 1)[1].split("function revokeAttachmentPreview", 1)[0]
        self.assertIn('fetch("/generate_prompt"', flow)
        self.assertIn("input.value = generated;", flow)
        self.assertNotIn("sendMessage(", flow)
        self.assertIn("promptGenerationInFlight", flow)
        self.assertIn("showPromptGenerationUndo", flow)
        self.assertIn("currentPromptGenerationMode", flow)
        self.assertIn("if (!input || !generatePromptBtn || promptGenerationInFlight) return;", flow)

    def test_visibility_is_eligibility_only_without_a_typing_warning_or_early_mobile_call(self):
        availability = self.script.split("function updateGeneratePromptAvailability()", 1)[1].split("function clearGeneratedPromptUndo", 1)[0]
        prompt_scope = self.script.split("const PROMPT_GENERATION_TRIVIAL_INPUTS", 1)[1].split("function revokeAttachmentPreview", 1)[0]
        self.assertIn("promptGenerationUtility.hidden = !useful", availability)
        self.assertIn("setPromptGenerationHint(\"\")", availability)
        self.assertNotIn("Add a little more detail", availability)
        self.assertNotIn("scheduleMobileViewportSync", prompt_scope)
        self.assertIn(".prompt-generation-utility[hidden]", self.css)
        self.assertIn(".prompt-generation-hint[hidden]", self.css)

    def test_undo_restores_the_exact_draft_without_send_or_another_request(self):
        undo_scope = self.script.split("function showPromptGenerationUndo", 1)[1].split("async function generatePromptFromComposer", 1)[0]
        self.assertIn("generatedPromptUndo = { original, generated };", undo_scope)
        self.assertIn("const undoState = generatedPromptUndo;", undo_scope)
        self.assertIn("generatedPromptUndo = null;", undo_scope)
        self.assertIn("input.value = undoState.original;", undo_scope)
        self.assertIn('input.dispatchEvent(new Event("input", { bubbles: true }));', undo_scope)
        self.assertIn('setPromptGenerationHint("");', undo_scope)
        self.assertIn("input.focus();", undo_scope)
        self.assertIn("input.setSelectionRange(input.value.length, input.value.length);", undo_scope)
        self.assertNotIn("sendMessage(", undo_scope)
        self.assertNotIn("fetch(", undo_scope)

    def test_undo_is_one_step_and_is_cleared_on_send_or_stale_draft(self):
        availability = self.script.split("function updateGeneratePromptAvailability()", 1)[1].split("function clearGeneratedPromptUndo", 1)[0]
        send_scope = self.script.split("function sendMessage", 1)[1].split("function addMessage", 1)[0]
        self.assertIn("clearGeneratedPromptUndo();", availability)
        self.assertIn('clearGeneratedPromptUndo({ hideHint: true });', send_scope)
        self.assertIn("Manual edits remain part of this one generated-draft lifecycle", self.script)
        self.assertIn("if (!useful)", availability)

    def test_status_has_compact_spacing_without_a_divider(self):
        self.assertIn("margin: 0 auto 6px;", self.css)
        self.assertNotIn("margin: -2px auto 8px;", self.css)
        self.assertNotIn(".bottom .input-box::before", self.css)

    def test_existing_mobile_composer_anchor_remains_in_use(self):
        self.assertIn("transform: translateY(calc(-1 * var(--keyboard-offset, 0px)))", self.css)
        self.assertIn(".mobile-chat-actions .jump-to-latest", self.css)


if __name__ == "__main__":
    unittest.main()
