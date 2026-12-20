import unittest
import uuid
from unittest.mock import MagicMock, patch

import httpx
from openai import RateLimitError

from app import app
from database import (
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
    load_messages,
)
from services.ai import (
    CLOUDFLARE_FINAL_ANSWER_SYSTEM_MESSAGE,
    ProviderOutputSafetyError,
    ProviderRateLimitError,
    ProviderResponseFormatError,
    ProviderUnavailableError,
    _cloudflare_text_reply,
    _openrouter_completion,
    complete_text,
    ensure_final_user_facing_text,
)
from services import ai


def _completion(text):
    return MagicMock(
        choices=[MagicMock(finish_reason="stop", message=MagicMock(content=text))]
    )


def _rate_limit_error(retry_after=None):
    headers = {}
    if retry_after is not None:
        headers["Retry-After"] = str(retry_after)
    response = httpx.Response(
        429,
        headers=headers,
        request=httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions"),
    )
    return RateLimitError("provider busy", response=response, body={})


class OpenRouterRateLimitBoundaryTests(unittest.TestCase):
    def setUp(self):
        ai._MODEL_ROUTER.cooldown._failures.clear()
        ai._MODEL_ROUTER.cooldown._cooldowns.clear()
        ai._MODEL_ROUTER.cooldown._authentication_quarantines.clear()

    @patch("services.ai.cloudflare_text")
    @patch("services.ai.openrouter_client.chat.completions.create")
    def test_first_attempt_succeeds(self, mock_create, mock_fallback):
        mock_create.return_value = _completion("ok")

        with patch("services.ai.time.sleep") as mock_sleep:
            self.assertEqual(complete_text([]), "ok")

        mock_create.assert_called_once()
        mock_sleep.assert_not_called()
        mock_fallback.assert_not_called()

    @patch("services.ai.openrouter_client.chat.completions.create")
    def test_rate_limit_is_normalized_without_retrying_the_same_request(self, mock_create):
        mock_create.side_effect = _rate_limit_error(retry_after=1)

        with patch("services.ai.time.sleep") as mock_sleep:
            with patch("builtins.print") as mock_print:
                with self.assertRaises(ProviderRateLimitError) as caught:
                    _openrouter_completion("text_primary", model="openrouter/free", messages=[])

        self.assertEqual(caught.exception.retry_after, 1)
        mock_create.assert_called_once()
        mock_sleep.assert_not_called()
        logged = " ".join(
            str(value)
            for call in mock_print.call_args_list
            for value in call.args
        )
        self.assertIn("provider=openrouter", logged)
        self.assertIn("stage=text_primary", logged)
        self.assertIn("status=429", logged)
        self.assertIn("error=RateLimitError", logged)
        self.assertNotIn("provider busy", logged)

    @patch("services.ai._cloudflare_text_configured", return_value=True)
    @patch("services.ai.requests.post")
    @patch("services.ai.openrouter_client.chat.completions.create")
    def test_rate_limited_primary_uses_cloudflare_text_fallback_once(
        self,
        mock_create,
        mock_post,
        _configured,
    ):
        messages = [{"role": "user", "content": "hello"}]
        mock_create.side_effect = _rate_limit_error(retry_after=5)
        mock_post.return_value = MagicMock(
            status_code=200,
            headers={},
            json=lambda: {"result": {"response": "cloudflare answer"}},
        )

        with patch("services.ai.time.sleep") as mock_sleep:
            self.assertEqual(complete_text(messages, max_tokens=99), "cloudflare answer")

        mock_create.assert_called_once()
        mock_sleep.assert_not_called()
        mock_post.assert_called_once()
        kwargs = mock_post.call_args.kwargs
        self.assertIn("@cf/meta/llama-4-scout-17b-16e-instruct", mock_post.call_args.args[0])
        self.assertEqual(kwargs["json"]["messages"][1:], messages)
        self.assertEqual(messages, [{"role": "user", "content": "hello"}])
        self.assertEqual(
            kwargs["json"]["messages"][0],
            CLOUDFLARE_FINAL_ANSWER_SYSTEM_MESSAGE,
        )
        self.assertIn(
            "Return only the final user-facing answer.",
            kwargs["json"]["messages"][0]["content"],
        )
        self.assertNotIn("reasoning", kwargs["json"])

    @patch("services.ai._cloudflare_text_configured", return_value=True)
    @patch("services.ai.requests.post")
    @patch("services.ai.openrouter_client.chat.completions.create")
    def test_cloudflare_fallback_429_stays_a_safe_rate_limit(
        self,
        mock_create,
        mock_post,
        _configured,
    ):
        mock_create.side_effect = _rate_limit_error()
        mock_post.return_value = MagicMock(
            status_code=429,
            headers={"Retry-After": "7"},
        )

        with patch("services.ai.time.sleep"):
            with self.assertRaises(ProviderRateLimitError) as caught:
                complete_text([])

        self.assertEqual(caught.exception.retry_after, 7)
        mock_post.assert_called_once()

    @patch("services.ai._cloudflare_text_configured", return_value=True)
    @patch("services.ai.requests.post")
    @patch("services.ai.openrouter_client.chat.completions.create")
    def test_cloudflare_malformed_response_is_a_distinct_format_failure(
        self,
        mock_create,
        mock_post,
        _configured,
    ):
        mock_create.side_effect = _rate_limit_error()
        mock_post.return_value = MagicMock(
            status_code=200,
            headers={},
            json=lambda: {"result": {}},
        )

        with patch("services.ai.time.sleep"):
            with self.assertRaises(ProviderResponseFormatError):
                complete_text([])

        mock_post.assert_called_once()

    def test_cloudflare_reads_only_verified_final_response_fields(self):
        self.assertEqual(
            _cloudflare_text_reply({
                "result": {
                    "choices": [{"message": {"content": "verified final answer"}}],
                }
            }),
            "verified final answer",
        )
        with self.assertRaises(ValueError):
            _cloudflare_text_reply({
                "result": {
                    "choices": [{
                        "message": {
                            "role": "assistant"
                        }
                    }]
                }
            })


class AskUpstreamRateLimitTests(unittest.TestCase):
    def setUp(self):
        ai._MODEL_ROUTER.cooldown._failures.clear()
        ai._MODEL_ROUTER.cooldown._cooldowns.clear()
        ai._MODEL_ROUTER.cooldown._authentication_quarantines.clear()
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email = f"upstream-{suffix}@example.com"
        create_user(f"upstream{suffix}", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conversation = create_conversation(self.user["id"], "Upstream")

    def tearDown(self):
        delete_user(self.user["id"])

    def _login(self):
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = self.user["id"]
            session_data["role"] = "user"
            session_data["conversation_id"] = self.conversation

    def test_all_rate_limited_returns_429_without_assistant_error_or_duplicate(self):
        self._login()
        with patch("app.enforce_limit", return_value=None):
            with patch(
                "services.ai.openrouter_client.chat.completions.create",
                side_effect=_rate_limit_error(retry_after=5),
            ) as mock_create:
                with patch(
                    "services.ai.cloudflare_text",
                    side_effect=ProviderRateLimitError(
                        "cloudflare",
                        "text_fallback",
                        retry_after=5,
                    ),
                ) as mock_fallback:
                    with patch("services.ai.time.sleep") as mock_sleep:
                        response = self.client.post("/ask", data={"message": "hello"})

        self.assertEqual(response.status_code, 429)
        self.assertEqual(
            response.get_json(),
            {
                "error": "AI service is busy right now. Please try again shortly.",
                "retry_after": 5,
            },
        )
        self.assertEqual(response.headers["Retry-After"], "5")
        mock_create.assert_called_once()
        mock_sleep.assert_not_called()
        # Conservative routing reaches the verified existing provider directly.
        mock_fallback.assert_not_called()
        self.assertEqual(load_messages(self.conversation), [("user", "hello")])

        with patch("app.enforce_limit", return_value=None):
            with patch(
                "services.ai.openrouter_client.chat.completions.create",
                return_value=_completion("recovered"),
            ):
                with patch(
                    "services.ai.cloudflare_text",
                    side_effect=ProviderUnavailableError("cloudflare", "text_fast"),
                ):
                    retry = self.client.post("/ask", data={"message": "hello"})

        self.assertEqual(retry.status_code, 200)
        self.assertEqual(
            load_messages(self.conversation),
            [("user", "hello"), ("assistant", "recovered")],
        )

    def test_unrelated_provider_failure_keeps_safe_500_handling(self):
        self._login()
        with patch("app.enforce_limit", return_value=None):
            with patch(
                "app.complete_text",
                side_effect=RuntimeError("provider details"),
            ):
                response = self.client.post("/ask", data={"message": "hello"})

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.get_json(),
            {"error": "Something went wrong. Please try again."},
        )
        self.assertNotIn("provider details", response.get_data(as_text=True))

    def test_openrouter_reasoning_leak_never_reaches_response_or_database(self):
        self._login()
        leaked = (
            "Here's a thinking process:\n"
            "1. Analyze User Input\n"
            "2. Determine Response Style"
        )
        with patch("app.enforce_limit", return_value=None):
            with patch(
                "services.ai.openrouter_client.chat.completions.create",
                return_value=_completion(leaked),
            ):
                with patch(
                    "services.ai.cloudflare_text",
                    side_effect=ProviderRateLimitError("cloudflare", "text_fast"),
                ) as mock_fallback:
                    with patch("builtins.print") as mock_print:
                        response = self.client.post("/ask", data={"message": "hi"})

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.get_json(), {
            "error": "The AI response could not be safely displayed.",
            "error_code": "ai_output_blocked",
            "retryable": False,
        })
        self.assertNotIn(leaked, response.get_data(as_text=True))
        self.assertEqual(load_messages(self.conversation), [("user", "hi")])
        mock_fallback.assert_not_called()
        logged = " ".join(
            str(value)
            for call in mock_print.call_args_list
            for value in call.args
        )
        self.assertIn("provider=openrouter", logged)
        self.assertIn("stage=text_general", logged)
        self.assertIn("status=200", logged)
        self.assertIn("error=ProviderOutputSafetyError", logged)
        self.assertNotIn(leaked, logged)

        with patch("app.enforce_limit", return_value=None):
            with patch(
                "services.ai.openrouter_client.chat.completions.create",
                return_value=_completion("Hi! How can I help?"),
            ):
                with patch(
                    "services.ai.cloudflare_text",
                    side_effect=ProviderUnavailableError("cloudflare", "text_fast"),
                ):
                    retry = self.client.post("/ask", data={"message": "hi"})

        self.assertEqual(retry.status_code, 200)
        self.assertEqual(retry.get_json()["reply"], "Hi! How can I help?")
        self.assertEqual(load_messages(self.conversation), [
            ("user", "hi"),
            ("assistant", "Hi! How can I help?"),
        ])

    def test_cloudflare_reasoning_leak_never_reaches_response_or_database(self):
        self._login()
        leaked = (
            "Thinking process\n"
            "Analyze User Input\n"
            "Check Instructions\n"
            "Determine Response Style"
        )
        with patch("app.enforce_limit", return_value=None):
            with patch(
                "services.ai.openrouter_client.chat.completions.create",
                side_effect=_rate_limit_error(),
            ):
                with patch(
                    "services.ai._cloudflare_text_configured",
                    return_value=True,
                ):
                    with patch(
                        "services.ai.requests.post",
                        return_value=MagicMock(
                            status_code=200,
                            headers={},
                            json=lambda: {"result": {"response": leaked}},
                        ),
                    ) as mock_post:
                        with patch("services.ai.time.sleep"):
                            with patch("builtins.print") as mock_print:
                                response = self.client.post(
                                    "/ask",
                                    data={"message": "Hu"},
                                )

        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.get_json(), {
            "error": "AI service is busy right now. Please try again shortly."
        })
        self.assertNotIn(leaked, response.get_data(as_text=True))
        self.assertEqual(load_messages(self.conversation), [("user", "Hu")])
        mock_post.assert_not_called()
        logged = " ".join(
            str(value)
            for call in mock_print.call_args_list
            for value in call.args
        )
        self.assertNotIn("provider=cloudflare", logged)
        self.assertNotIn(leaked, logged)

    def test_final_output_boundary_rejects_think_and_returns_only_safe_final_section(self):
        with self.assertRaises(ProviderOutputSafetyError):
            ensure_final_user_facing_text(
                "<think>Analyze User Input</think>\nDetermine Response Style"
            )

        self.assertEqual(
            ensure_final_user_facing_text(
                "Analysis: private notes\n\nFinal answer: Hi! How can I help?"
            ),
            "Hi! How can I help?",
        )

    def test_clean_short_conversational_responses_are_unchanged(self):
        self.assertEqual(
            ensure_final_user_facing_text("Hi! How can I help?"),
            "Hi! How can I help?",
        )

    def test_clean_step_by_step_response_with_final_answer_heading_is_preserved(self):
        response = "Step 1: subtract 7.\nStep 2: divide by 3.\n\nFinal Answer:\nx = 5"
        self.assertEqual(ensure_final_user_facing_text(response), response)
        self.assertEqual(
            ensure_final_user_facing_text("Hu! Kaise help karun?"),
            "Hu! Kaise help karun?",
        )


if __name__ == "__main__":
    unittest.main()
