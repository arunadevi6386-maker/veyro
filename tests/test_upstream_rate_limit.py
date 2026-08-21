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
from services.ai import ProviderRateLimitError, complete_text


def _completion(text):
    return MagicMock(
        choices=[MagicMock(message=MagicMock(content=text))]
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
    def test_rate_limit_retries_once_then_succeeds(self, mock_create):
        mock_create.side_effect = [
            _rate_limit_error(retry_after=1),
            _completion("retried"),
        ]

        with patch("services.ai.time.sleep") as mock_sleep:
            with patch("builtins.print") as mock_print:
                self.assertEqual(complete_text([]), "retried")

        self.assertEqual(mock_create.call_count, 2)
        mock_sleep.assert_called_once_with(1)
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
        mock_create.side_effect = [
            _rate_limit_error(),
            _rate_limit_error(retry_after=5),
        ]
        mock_post.return_value = MagicMock(
            status_code=200,
            headers={},
            json=lambda: {"result": {"response": "cloudflare answer"}},
        )

        with patch("services.ai.time.sleep") as mock_sleep:
            self.assertEqual(complete_text(messages, max_tokens=99), "cloudflare answer")

        self.assertEqual(mock_create.call_count, 2)
        mock_sleep.assert_called_once_with(0.25)
        mock_post.assert_called_once()
        kwargs = mock_post.call_args.kwargs
        self.assertIn("@cf/meta/llama-4-scout-17b-16e-instruct", mock_post.call_args.args[0])
        self.assertEqual(kwargs["json"]["messages"], messages)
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
        mock_create.side_effect = [
            _rate_limit_error(),
            _rate_limit_error(),
        ]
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
    def test_cloudflare_malformed_response_stays_a_safe_rate_limit(
        self,
        mock_create,
        mock_post,
        _configured,
    ):
        mock_create.side_effect = [
            _rate_limit_error(),
            _rate_limit_error(),
        ]
        mock_post.return_value = MagicMock(
            status_code=200,
            headers={},
            json=lambda: {"result": {}},
        )

        with patch("services.ai.time.sleep"):
            with self.assertRaises(ProviderRateLimitError):
                complete_text([])

        mock_post.assert_called_once()


class AskUpstreamRateLimitTests(unittest.TestCase):
    def setUp(self):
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
                side_effect=[
                    _rate_limit_error(),
                    _rate_limit_error(retry_after=5),
                ],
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
        self.assertEqual(mock_create.call_count, 2)
        mock_sleep.assert_called_once_with(0.25)
        mock_fallback.assert_called_once()
        self.assertEqual(load_messages(self.conversation), [("user", "hello")])

        with patch("app.enforce_limit", return_value=None):
            with patch(
                "services.ai.openrouter_client.chat.completions.create",
                return_value=_completion("recovered"),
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


if __name__ == "__main__":
    unittest.main()
