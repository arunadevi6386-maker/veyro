"""Cross-provider response, safety, fallback, and HTTP-status invariants."""

import unittest
import uuid
from unittest.mock import MagicMock, patch

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import create_conversation, create_user, delete_user, get_user_by_email, load_messages
from services import ai
from services.model_router import ModelCandidate, ProviderCooldown, TEXT_GENERAL, TEXT_REASONING
from services.provider_errors import (
    ProviderAuthenticationError,
    ProviderInvalidRequestError,
    ProviderOutputSafetyError,
    ProviderRateLimitError,
    ProviderResponseFormatError,
    ProviderUnavailableError,
    provider_failure_allows_fallback,
    provider_http_semantics,
)
from services.provider_results import canonical_provider_text, normalized_text_result


class _StaticRouter:
    """A readiness-independent router for provider pipeline contract tests."""

    def __init__(self, *providers):
        self.providers = providers
        self.cooldown = ProviderCooldown()

    def route(self, task):
        return tuple(
            ModelCandidate(provider, model, task, "test", "test", True, True, True)
            for provider, model in self.providers
        )


def _nvidia_success(final_text="Hello!"):
    return MagicMock(
        status_code=200,
        headers={},
        json=lambda: {"choices": [{"message": {"content": final_text}}]},
    )


class ProviderResultUnitTests(unittest.TestCase):
    def test_canonical_result_accepts_unicode_but_never_coerces_objects(self):
        result = normalized_text_result("test", "model", "  नमस्ते  ", "text_general")
        self.assertEqual(result.final_text, "नमस्ते")
        with self.assertRaises(ProviderResponseFormatError):
            canonical_provider_text(["not", "text"], "test", "text_general")

    def test_router_rejects_legacy_bare_provider_values(self):
        with patch("services.ai.nvidia_text", return_value="legacy bare string"):
            with self.assertRaises(ProviderResponseFormatError):
                ai._run_text_provider("nvidia", "test-model", [], 0, 8, TEXT_GENERAL)

    def test_format_failure_can_fall_back_but_output_safety_cannot(self):
        router = _StaticRouter(("nvidia", "test-nvidia"), ("openrouter", "openrouter/free"))
        with patch.object(ai, "_MODEL_ROUTER", router), patch(
            "services.ai.nvidia_text", return_value="unsupported legacy value",
        ), patch(
            "services.ai._openrouter_text",
            return_value=normalized_text_result("openrouter", "openrouter/free", "fallback", TEXT_GENERAL),
        ) as fallback:
            self.assertEqual(ai.complete_text([], request_class=TEXT_GENERAL), "fallback")
        fallback.assert_called_once()

        with patch.object(ai, "_MODEL_ROUTER", router), patch(
            "services.ai.nvidia_text",
            return_value=normalized_text_result(
                "nvidia", "test-nvidia", "<think>private</think>", TEXT_GENERAL,
            ),
        ), patch("services.ai._openrouter_text") as fallback:
            with self.assertRaises(ProviderOutputSafetyError):
                ai.complete_text([], request_class=TEXT_GENERAL)
        fallback.assert_not_called()

    def test_failure_policy_table_keeps_rate_limit_semantics_exclusive(self):
        cases = (
            (ProviderAuthenticationError("test", TEXT_GENERAL), 503, True),
            (ProviderRateLimitError("test", TEXT_GENERAL), 429, True),
            (ProviderUnavailableError("test", TEXT_GENERAL), 503, True),
            (ProviderResponseFormatError("test", TEXT_GENERAL), 502, True),
            (ProviderOutputSafetyError("test", TEXT_GENERAL), 422, False),
            (ProviderInvalidRequestError("test", TEXT_GENERAL), 502, False),
        )
        for error, expected_status, allows_fallback in cases:
            with self.subTest(error=type(error).__name__):
                self.assertEqual(provider_http_semantics(error).status_code, expected_status)
                self.assertEqual(provider_failure_allows_fallback(error), allows_fallback)
                self.assertEqual(expected_status == 429, isinstance(error, ProviderRateLimitError))


class AskProviderFailureHttpTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.email = f"contract-{uuid.uuid4().hex[:10]}@example.invalid"
        create_user("contract-user", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conversation = create_conversation(self.user["id"], "Provider contract")
        with self.client.session_transaction() as session:
            session["user_id"] = self.user["id"]
            session["role"] = "user"
            session["conversation_id"] = self.conversation

    def tearDown(self):
        delete_user(self.user["id"])

    def test_provider_failures_have_explicit_non_overlapping_http_statuses(self):
        cases = (
            (ProviderAuthenticationError("test", TEXT_GENERAL), 503),
            (ProviderRateLimitError("test", TEXT_GENERAL), 429),
            (ProviderUnavailableError("test", TEXT_GENERAL), 503),
            (ProviderResponseFormatError("test", TEXT_GENERAL), 502),
            (ProviderOutputSafetyError("test", TEXT_GENERAL), 422),
        )
        for error, expected_status in cases:
            with self.subTest(error=type(error).__name__), patch("app.enforce_limit", return_value=None), patch(
                "app.complete_text", side_effect=error,
            ):
                response = self.client.post("/ask", data={"message": "hello"})
            self.assertEqual(response.status_code, expected_status)
            if expected_status != 429:
                self.assertNotEqual(response.status_code, 429)

    def test_nvidia_http_200_benign_final_response_never_becomes_false_429(self):
        """Regression: valid NVIDIA 200 final text must reach /ask as success."""
        router = _StaticRouter(("nvidia", "nvidia/nemotron-3.5-lightning-30b-a3b"))
        with patch.object(ai, "_MODEL_ROUTER", router), patch.object(
            ai, "NVIDIA_API_KEY", "test-only-no-network",
        ), patch("app.enforce_limit", return_value=None), patch(
            "services.nvidia_provider.requests.post", return_value=_nvidia_success("Hello! I am Veyro."),
        ):
            response = self.client.post("/ask", data={"message": "hwo r u"})

        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.status_code, 429)
        self.assertTrue(response.get_json()["reply"])
        self.assertEqual(ai.last_result_metadata()["provider"], "nvidia")
        self.assertTrue(ai.last_result_metadata()["normalized_response_present"])
        self.assertEqual(ai.last_result_metadata()["output_safety_result"], "passed")

    def test_nvidia_reasoning_is_private_but_final_text_reaches_think_response(self):
        router = _StaticRouter(("nvidia", "nvidia/nemotron-3.5-lightning-30b-a3b"))
        private_reasoning = "private hidden reasoning"
        response_payload = MagicMock(
            status_code=200,
            headers={},
            json=lambda: {"choices": [{"message": {
                "content": "Eleven", "reasoning_content": private_reasoning,
            }}]},
        )
        with patch.object(ai, "_MODEL_ROUTER", router), patch.object(
            ai, "NVIDIA_API_KEY", "test-only-no-network",
        ), patch("app.enforce_limit", return_value=None), patch(
            "services.nvidia_provider.requests.post", return_value=response_payload,
        ):
            response = self.client.post("/ask", data={
                "message": "What is 5 + 6?", "think_enabled": "true",
            })

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["think_enabled"])
        self.assertNotIn(private_reasoning, response.get_data(as_text=True))
        self.assertNotIn(private_reasoning, str(load_messages(self.conversation)))
