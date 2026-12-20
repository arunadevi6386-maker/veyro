"""Focused tests for the Veyro system-prompt engine and its live wiring.

These are semantic tests: they check that required sections and behaviors are
present in the composed prompt, that composition never duplicates blocks,
that response-mode mapping is unchanged, and that the composed prompt is
actually delivered to model requests through the request path.
"""

import unittest
import uuid
from unittest.mock import patch

from tests._database_isolation import activate_test_database

activate_test_database()

from app import SYSTEM_PROMPT, app, build_chat_messages, build_chat_messages_before
from database import (
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
    save_message,
)
from services.ai import _gemini_text_payload
from services.model_router import (
    RESPONSE_MODE_FAST,
    RESPONSE_MODE_NORMAL,
    RESPONSE_MODE_SMART,
    TEXT_FAST,
    TEXT_GENERAL,
    TEXT_REASONING,
    normalize_response_mode,
    text_request_class_for_mode,
)
from services import prompts as prompt_engine
from services.provider_adapters import (
    build_cloudflare_text_payload,
    build_cloudflare_vision_payload,
    build_nvidia_text_payload,
    build_nvidia_vision_payload,
)


class VeyroPromptContentTests(unittest.TestCase):
    """Static checks against the composed system prompt (no database)."""

    def test_live_system_prompt_identity_is_veyro(self):
        content = SYSTEM_PROMPT["content"]
        self.assertEqual(SYSTEM_PROMPT["role"], "system")
        self.assertIn("You are Veyro, an advanced AI assistant.", content)
        self.assertIn("Your name is Veyro.", content)
        self.assertIn('If asked "Who are you?", reply: "I am Veyro."', content)
        self.assertIn("Always remain Veyro.", content)

    def test_live_system_prompt_has_no_claude_or_anthropic_identity(self):
        content = SYSTEM_PROMPT["content"]
        self.assertNotIn("Claude", content)
        self.assertNotIn("Anthropic", content)
        self.assertNotIn("I am Claude", content)

    def test_live_default_prompt_is_the_composed_engine(self):
        # Proves the new engine is the actual live default system prompt.
        self.assertEqual(SYSTEM_PROMPT["content"], prompt_engine.compose_system_prompt())

    def test_fast_normal_smart_mapping_is_unchanged(self):
        self.assertEqual(text_request_class_for_mode("fast"), TEXT_FAST)
        self.assertEqual(text_request_class_for_mode("normal"), TEXT_GENERAL)
        self.assertEqual(text_request_class_for_mode("smart"), TEXT_REASONING)
        self.assertEqual(text_request_class_for_mode("unexpected"), TEXT_GENERAL)

    def test_normal_remains_default_and_fallback(self):
        self.assertEqual(normalize_response_mode(None), RESPONSE_MODE_NORMAL)
        self.assertEqual(normalize_response_mode(""), RESPONSE_MODE_NORMAL)
        self.assertEqual(normalize_response_mode("medium"), RESPONSE_MODE_NORMAL)
        self.assertEqual(
            prompt_engine.compose_system_prompt(),
            prompt_engine.compose_system_prompt(RESPONSE_MODE_NORMAL),
        )

    def test_composition_injects_each_block_exactly_once(self):
        composed = prompt_engine.compose_system_prompt()
        for marker in prompt_engine.SECTION_MARKERS.values():
            self.assertEqual(
                composed.count(marker), 1,
                f"marker appears a wrong number of times: {marker!r}",
            )

    def test_safety_policy_present(self):
        composed = prompt_engine.compose_system_prompt()
        self.assertIn("Safety and Refusals", composed)
        self.assertIn("bypass", composed)

    def test_child_safety_present(self):
        composed = prompt_engine.compose_system_prompt()
        self.assertIn("Child Safety", composed)
        self.assertIn("groom", composed)

    def test_uncertainty_and_anti_hallucination_guidance_present(self):
        composed = prompt_engine.compose_system_prompt()
        self.assertIn("Accuracy and Epistemics", composed)
        self.assertIn("Never fabricate", composed)
        self.assertIn("uncertain", composed)

    def test_current_information_freshness_guidance_present(self):
        composed = prompt_engine.compose_system_prompt()
        self.assertIn("Current Information", composed)
        self.assertIn("web/search", composed)

    def test_file_and_image_honesty_present(self):
        composed = prompt_engine.compose_system_prompt()
        self.assertIn("Files, Images, and Context", composed)
        self.assertIn("claim to have read a file you have not seen", composed)

    def test_tool_and_action_honesty_present(self):
        composed = prompt_engine.compose_system_prompt()
        self.assertIn("Tool and Action Honesty", composed)
        self.assertIn("succeeded unless it actually succeeded", composed)

    def test_privacy_guidance_present(self):
        composed = prompt_engine.compose_system_prompt()
        self.assertIn("Privacy and User Data", composed)
        self.assertIn("secrets", composed)

    def test_high_stakes_guidance_present(self):
        composed = prompt_engine.compose_system_prompt()
        self.assertIn("Medical, Legal, and Financial", composed)
        self.assertIn("diagnose", composed)

    def test_evenhandedness_present(self):
        composed = prompt_engine.compose_system_prompt()
        self.assertIn("Evenhandedness", composed)
        self.assertIn("false balance", composed)

    def test_mode_specific_instructions_are_injected(self):
        fast = prompt_engine.compose_system_prompt("fast")
        normal = prompt_engine.compose_system_prompt("normal")
        smart = prompt_engine.compose_system_prompt("smart")
        self.assertIn("Response mode: Fast", fast)
        self.assertIn("Response mode: Normal", normal)
        self.assertIn("Response mode: Smart", smart)
        # Smart must not imply relaxed safety.
        self.assertIn("Does not change safety rules", smart)

    def test_normal_text_has_adaptive_direct_response_contract(self):
        content = prompt_engine.compose_system_prompt()
        self.assertIn("Answer the user's actual request immediately", content)
        self.assertIn("Let the request determine the length and depth", content)
        self.assertIn("Use natural paragraphs by default", content)
        self.assertIn("lead with the likely root cause", content)
        self.assertIn("lead with the practical recommendation", content)
        self.assertIn("the request is fully answered, stop", content)
        self.assertIn("Never invent a URL", content)
        self.assertIn("Roman Hindi or Hinglish", content)

    def test_normal_text_rejects_a_rigid_universal_template(self):
        content = prompt_engine.compose_system_prompt()
        self.assertIn("Never force a universal section template", content)
        self.assertIn("unless they are useful for this specific request", content)
        self.assertNotIn('giving them a useful Markdown heading such as "Solution"', content)
        self.assertNotIn('"Final Answer" when appropriate', content)

    def test_fast_think_and_deep_research_keep_their_specific_contracts(self):
        fast = prompt_engine.compose_system_prompt("fast")
        think = prompt_engine.compose_system_prompt("normal", think_enabled=True)
        deep_think = prompt_engine.compose_system_prompt("smart", think_enabled=True)
        research = prompt_engine.compose_system_prompt(
            "smart", deep_research_enabled=True,
        )

        self.assertIn("Let the request determine the length and depth", fast)
        self.assertIn("Prioritize speed", fast)
        self.assertIn("Do not add reasoning or structure purely for presentation", fast)
        self.assertIn(prompt_engine.THINK_MODE_BLOCK.strip(), think)
        self.assertIn("Response mode: Smart", deep_think)
        self.assertIn(prompt_engine.THINK_MODE_BLOCK.strip(), deep_think)
        self.assertIn(prompt_engine.DEEP_RESEARCH_BLOCK.strip(), research)
        self.assertIn("source links are attached by the application", research)

    def test_provider_text_payloads_keep_one_shared_style_block(self):
        messages = [{
            "role": "system",
            "content": prompt_engine.compose_system_prompt(),
        }, {
            "role": "user",
            "content": "Explain Flask briefly.",
        }]

        nvidia = build_nvidia_text_payload("test-model", messages, 0.3, 512)
        cloudflare = build_cloudflare_text_payload(messages, 0.3, 512)
        gemini = _gemini_text_payload(messages, 0.3, 512)

        self.assertEqual(
            sum(message["content"].count("Response Style") for message in nvidia["messages"]),
            1,
        )
        self.assertEqual(
            sum(message["content"].count("Response Style") for message in cloudflare["messages"]),
            1,
        )
        self.assertEqual(
            sum(part["text"].count("Response Style") for part in gemini["systemInstruction"]["parts"]),
            1,
        )

class VeyroVisionPromptTests(unittest.TestCase):
    """Verify that every live vision payload receives Veyro's canonical prompt."""

    def setUp(self):
        self.images = [{
            "mime_type": "image/png",
            "image_base64": "test-image-data",
        }]

    def test_nvidia_vision_payload_uses_veyro_system_prompt(self):
        payload = build_nvidia_vision_payload(
            "test-model",
            "What is shown in this image?",
            self.images,
        )

        system_message = payload["messages"][0]

        self.assertEqual(system_message["role"], "system")
        self.assertIn("You are Veyro", system_message["content"])
        self.assertIn("Safety and Refusals", system_message["content"])
        self.assertIn("Vision Analysis", system_message["content"])
        self.assertNotIn("Claude", system_message["content"])
        self.assertNotIn("Anthropic", system_message["content"])

    def test_cloudflare_vision_payload_uses_veyro_system_prompt(self):
        payload = build_cloudflare_vision_payload(
            "What is shown in this image?",
            self.images,
        )

        system_message = payload["messages"][0]

        self.assertEqual(system_message["role"], "system")
        self.assertIn("You are Veyro", system_message["content"])
        self.assertIn("Safety and Refusals", system_message["content"])
        self.assertIn("Vision Analysis", system_message["content"])
        self.assertNotIn("Claude", system_message["content"])
        self.assertNotIn("Anthropic", system_message["content"])

    def test_vision_prompt_preserves_normal_mode_default(self):
        expected = prompt_engine.compose_vision_system_prompt()
        self.assertIn("Response mode: Normal", expected)
        
class VeyroPromptRetryAndBuilderTests(unittest.TestCase):
    """Builder- and route-level checks that mode flows into the system prompt."""

    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email = f"prompt-{suffix}@example.com"
        create_user(f"prompt{suffix}", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conversation = create_conversation(self.user["id"], "Prompt wiring")
        self.prompt_id = save_message(self.conversation, "user", "Original question")
        self.assistant_id = save_message(self.conversation, "assistant", "Original answer")

    def tearDown(self):
        delete_user(self.user["id"])

    def _login(self):
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = self.user["id"]
            session_data["role"] = "user"
            session_data["conversation_id"] = self.conversation

    def test_default_builder_uses_canonical_system_prompt_object(self):
        messages = build_chat_messages(self.conversation)
        self.assertIs(messages[0]["content"], SYSTEM_PROMPT["content"])
        self.assertIn("Your name is Veyro.", messages[0]["content"])
        self.assertIn("Let the request determine the length and depth", messages[0]["content"])

    def test_builder_injects_requested_mode_into_system_prompt(self):
        messages = build_chat_messages(self.conversation, response_mode="fast")
        self.assertIn("Response mode: Fast", messages[0]["content"])
        messages = build_chat_messages(self.conversation, response_mode="smart")
        self.assertIn("Response mode: Smart", messages[0]["content"])

    def test_retry_builder_preserves_requested_mode(self):
        messages = build_chat_messages_before(
            self.conversation, self.assistant_id, response_mode="smart"
        )
        self.assertIn("Response mode: Smart", messages[0]["content"])
        # Default retry path keeps the canonical prompt.
        default = build_chat_messages_before(self.conversation, self.assistant_id)
        self.assertIs(default[0]["content"], SYSTEM_PROMPT["content"])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="mode reply")
    def test_ask_route_delivers_mode_prompt_and_request_class(self, complete, _limited):
        self._login()
        for mode, marker, request_class in (
            ("fast", "Response mode: Fast", TEXT_FAST),
            ("normal", "Response mode: Normal", TEXT_GENERAL),
            ("smart", "Response mode: Smart", TEXT_REASONING),
        ):
            response = self.client.post("/ask", data={
                "message": f"Message for {mode}",
                "response_mode": mode,
            })
            self.assertEqual(response.status_code, 200)
            messages = complete.call_args.args[0]
            self.assertIn(marker, messages[0]["content"])
            self.assertEqual(complete.call_args.kwargs["request_class"], request_class)

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="normal reply")
    def test_ask_route_default_uses_canonical_system_prompt(self, complete, _limited):
        self._login()
        response = self.client.post("/ask", data={"message": "No mode here"})
        self.assertEqual(response.status_code, 200)
        messages = complete.call_args.args[0]
        self.assertIs(messages[0]["content"], SYSTEM_PROMPT["content"])
        self.assertIn("Never force a universal section template", messages[0]["content"])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="regenerated reply")
    def test_regenerate_keeps_fast_routing_and_canonical_prompt(self, complete, _limited):
        self._login()
        response = self.client.post(
            "/regenerate_response",
            json={
                "conversation_id": self.conversation,
                "assistant_message_id": self.assistant_id,
            },
        )
        self.assertEqual(response.status_code, 200)
        messages = complete.call_args.args[0]
        self.assertIs(messages[0]["content"], SYSTEM_PROMPT["content"])
        self.assertIn("Let the request determine the length and depth", messages[0]["content"])
        self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_FAST)


if __name__ == "__main__":
    unittest.main()

