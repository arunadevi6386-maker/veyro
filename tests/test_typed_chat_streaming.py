import json
from pathlib import Path
import unittest
import uuid
from unittest.mock import patch

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import (
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
    load_message_records,
)
from services.ai import (
    ProviderStreamingUnsupported,
    ProviderTextStream,
    ProviderRateLimitError,
    ProviderUnavailableError,
)
from services import ai
from services.model_router import (
    TEXT_FAST,
    TEXT_GENERAL,
    TEXT_REASONING,
    VeyroModelRouter,
)


ROOT = Path(__file__).resolve().parents[1]


def _frames(response):
    return [
        json.loads(line)
        for line in response.get_data(as_text=True).splitlines()
        if line.strip()
    ]


class TypedChatStreamingRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email = f"typed-stream-{suffix}@example.com"
        create_user("typedstream", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conversation = create_conversation(self.user["id"], "Typed stream")
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = self.user["id"]
            session_data["role"] = "user"
            session_data["conversation_id"] = self.conversation

    def tearDown(self):
        delete_user(self.user["id"])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.stream_text")
    def test_streams_unicode_and_persists_only_one_final_assistant(self, stream_text, _limited):
        final_text = "नमस्ते 👋 — here is a smooth, complete response."
        stream_text.return_value = ProviderTextStream(
            "gemini",
            "gemini-flash-lite-latest",
            iter(["नमस्ते 👋 — here ", "is a smooth, ", "complete response."]),
        )

        response = self.client.post("/ask", data={
            "message": "Write a brief multilingual greeting",
            "response_mode": "fast",
            "effective_mode": "fast",
            "chat_stream": "true",
        })
        frames = _frames(response)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "application/x-ndjson")
        self.assertEqual(frames[0]["type"], "accepted")
        self.assertEqual(frames[-1]["type"], "final")
        self.assertTrue(frames[-1]["streamed"])
        self.assertEqual(frames[-1]["reply"], final_text)
        visible_text = "".join(
            frame["text"] for frame in frames if frame["type"] == "delta"
        )
        self.assertTrue(visible_text)
        self.assertTrue(final_text.startswith(visible_text))
        records = load_message_records(self.conversation)
        self.assertEqual([record["role"] for record in records], ["user", "assistant"])
        self.assertEqual(records[-1]["message"], final_text)
        stream_text.assert_called_once()
        self.assertTrue(stream_text.call_args.kwargs["allow_provider_fallback"])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="Completed fallback response")
    @patch("app.stream_text", side_effect=ProviderStreamingUnsupported("nvidia"))
    def test_unsupported_streaming_provider_falls_back_to_full_completion(
        self, _stream_text, complete_text, _limited,
    ):
        response = self.client.post("/ask", data={
            "message": "Explain a calm fallback path",
            "effective_mode": "normal",
            "chat_stream": "true",
        })
        frames = _frames(response)

        self.assertEqual([frame["type"] for frame in frames], ["accepted", "fallback", "final"])
        self.assertFalse(frames[-1]["streamed"])
        self.assertEqual(frames[-1]["reply"], "Completed fallback response")
        complete_text.assert_called_once()
        records = load_message_records(self.conversation)
        self.assertEqual([record["role"] for record in records], ["user", "assistant"])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", side_effect=ProviderUnavailableError("nvidia", TEXT_GENERAL))
    @patch("app.stream_text", side_effect=ProviderStreamingUnsupported("nvidia"))
    def test_unsupported_streaming_provider_does_not_repeat_failed_completion(
        self, _stream_text, complete_text, _limited,
    ):
        response = self.client.post("/ask", data={
            "message": "Test a provider failure",
            "effective_mode": "normal",
            "chat_stream": "true",
        })
        frames = _frames(response)
        self.assertEqual([frame["type"] for frame in frames], ["accepted", "fallback", "error"])
        complete_text.assert_called_once()

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="Recovered through completion routing")
    @patch("app.stream_text")
    def test_stream_failure_before_visible_content_uses_completion_fallback(
        self, stream_text, complete_text, _limited,
    ):
        def failed_deltas():
            raise ProviderUnavailableError("gemini", TEXT_FAST, 503)
            yield "unreachable"

        stream_text.return_value = ProviderTextStream(
            "gemini", "gemini-flash-lite-latest", failed_deltas(),
        )
        response = self.client.post("/ask", data={
            "message": "Explain the safe fallback route",
            "effective_mode": "fast",
            "chat_stream": "true",
        })
        frames = _frames(response)

        self.assertEqual(
            [frame["type"] for frame in frames],
            ["accepted", "fallback", "final"],
        )
        self.assertFalse(frames[-1]["streamed"])
        self.assertEqual(frames[-1]["reply"], "Recovered through completion routing")
        complete_text.assert_called_once()
        self.assertEqual(
            [record["role"] for record in load_message_records(self.conversation)],
            ["user", "assistant"],
        )

    @patch("app.enforce_limit", return_value=None)
    @patch(
        "app.complete_text",
        side_effect=ProviderUnavailableError("configured", TEXT_FAST, 503),
    )
    @patch("app.stream_text")
    def test_provider_failure_before_content_is_retryable_and_not_persisted(
        self, stream_text, _complete_text, _limited,
    ):
        def failed_deltas():
            raise ProviderUnavailableError("gemini", TEXT_FAST, 503)
            yield "unreachable"

        stream_text.return_value = ProviderTextStream(
            "gemini", "gemini-flash-lite-latest", failed_deltas(),
        )
        response = self.client.post("/ask", data={
            "message": "Explain provider failure semantics",
            "effective_mode": "fast",
            "chat_stream": "true",
        })
        frames = _frames(response)

        self.assertEqual(
            [frame["type"] for frame in frames],
            ["accepted", "fallback", "error"],
        )
        self.assertTrue(frames[-1]["retryable"])
        self.assertFalse(frames[-1]["content_emitted"])
        self.assertEqual(
            [record["role"] for record in load_message_records(self.conversation)],
            ["user"],
        )

    @patch("app.build_deep_research_context")
    @patch("app.enforce_limit", return_value=None)
    @patch("app.stream_text")
    def test_all_typed_modes_keep_their_authoritative_router_class(
        self, stream_text, _limited, research_context,
    ):
        research_context.return_value = (
            "researched prompt",
            [
                {
                    "title": "One", "url": "https://one.example/", "domain": "one.example",
                    "snippet": "one", "source_type": "deep_research",
                },
                {
                    "title": "Two", "url": "https://two.example/", "domain": "two.example",
                    "snippet": "two", "source_type": "deep_research",
                },
            ],
        )
        expected = {
            "fast": TEXT_FAST,
            "normal": TEXT_GENERAL,
            "smart": TEXT_REASONING,
            "think": TEXT_REASONING,
            "deep_think": TEXT_REASONING,
            "deep_research": TEXT_REASONING,
        }
        for mode, request_class in expected.items():
            with self.subTest(mode=mode):
                stream_text.return_value = ProviderTextStream(
                    "openrouter", "test-model", iter([f"Response for {mode}."]),
                )
                response = self.client.post("/ask", data={
                    "message": f"Discuss the {mode} response path",
                    "response_mode": "normal",
                    "effective_mode": mode,
                    "chat_stream": "true",
                })
                frames = _frames(response)
                self.assertEqual(frames[-1]["type"], "final")
                self.assertEqual(frames[-1]["effective_mode"], mode)
                self.assertEqual(stream_text.call_args.kwargs["request_class"], request_class)


class TypedChatFrontendContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        cls.styles = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

    def test_streaming_has_one_live_row_and_one_final_markdown_render(self):
        self.assertIn('formData.append("chat_stream", "true")', self.script)
        self.assertIn("createLiveAssistantMessage()", self.script)
        self.assertIn("appendLiveAssistantChunk(requestState.liveAssistant, event.text)", self.script)
        self.assertIn('existingElement: live.message', self.script)
        self.assertIn("renderAssistantMarkdown(body, rawText", self.script)

    def test_reveal_is_semantic_motion_safe_and_scroll_respects_user_ownership(self):
        self.assertIn("semanticRevealChunks", self.script)
        self.assertIn("scrollChatToLatest()", self.script)
        self.assertIn("prefers-reduced-motion:reduce", self.styles)
        self.assertIn("veyro-chat-stream-reveal", self.styles)

    def test_stream_has_stop_stale_request_and_debug_guards(self):
        self.assertIn('sendBtn.title = stoppable ? "Stop generating"', self.script)
        self.assertIn("activeAskRequest === requestState", self.script)
        self.assertIn("requestState.controller.abort()", self.script)
        self.assertIn("CHAT_STREAM_DEBUG", self.script)
        self.assertNotIn('console.debug(`[CHAT STREAM] ${event}`, detail)', self.script)

    def test_regeneration_uses_the_same_semantic_reveal_renderer(self):
        regenerate_section = self.script[
            self.script.index("async function regenerateAssistantMessage"):
            self.script.index("function isCoarsePointerDevice")
        ]
        self.assertIn("beginExistingAssistantReveal(message)", regenerate_section)
        self.assertIn("revealCompletedAssistantText", regenerate_section)
        self.assertIn('addMessage("AI", data.reply, "ai"', regenerate_section)


class TypedProviderStreamingTests(unittest.TestCase):
    def setUp(self):
        self.router = VeyroModelRouter({
            "GEMINI_API_KEY": "gemini-test-key",
            "OPENROUTER_API_KEY": "openrouter-test-key",
        })

    def test_gemini_stream_is_used_for_fast(self):
        with patch.object(ai, "_MODEL_ROUTER", self.router), patch(
            "services.ai._gemini_text_deltas", return_value=iter(["Gemini ", "stream"]),
        ) as gemini:
            stream = ai.stream_text([], request_class=TEXT_FAST, allow_provider_fallback=True)
            self.assertEqual("".join(stream.deltas), "Gemini stream")
        gemini.assert_called_once()

    def test_failure_before_content_can_fall_back_to_openrouter(self):
        with patch.object(ai, "_MODEL_ROUTER", self.router), patch(
            "services.ai._gemini_text_deltas",
            side_effect=ProviderUnavailableError("gemini", TEXT_FAST, 503),
        ), patch(
            "services.ai._openrouter_text_deltas", return_value=iter(["OpenRouter fallback"]),
        ) as openrouter:
            stream = ai.stream_text([], request_class=TEXT_FAST, allow_provider_fallback=True)
            self.assertEqual("".join(stream.deltas), "OpenRouter fallback")
            self.assertTrue(stream.metadata["fallback_used"])
            self.assertEqual(stream.metadata["provider"], "openrouter")
        openrouter.assert_called_once()

    def test_failure_after_visible_content_never_splices_a_fallback_provider(self):
        def partial_then_failure():
            yield "Visible content"
            raise ProviderUnavailableError("gemini", TEXT_FAST, 503)

        with patch.object(ai, "_MODEL_ROUTER", self.router), patch(
            "services.ai._gemini_text_deltas", return_value=partial_then_failure(),
        ), patch("services.ai._openrouter_text_deltas") as openrouter:
            stream = ai.stream_text([], request_class=TEXT_FAST, allow_provider_fallback=True)
            with self.assertRaises(ProviderUnavailableError):
                list(stream.deltas)
        openrouter.assert_not_called()

    def test_typed_openrouter_429_does_not_retry_an_alias_on_same_provider(self):
        router = VeyroModelRouter({"OPENROUTER_API_KEY": "test-key"})
        with patch.object(ai, "_MODEL_ROUTER", router), patch(
            "services.ai._openrouter_text_deltas",
            side_effect=ProviderRateLimitError("openrouter", TEXT_GENERAL, 429),
        ) as openrouter:
            stream = ai.stream_text([], request_class=TEXT_GENERAL, allow_provider_fallback=True)
            with self.assertRaises(ProviderRateLimitError):
                list(stream.deltas)
        openrouter.assert_called_once()


if __name__ == "__main__":
    unittest.main()
