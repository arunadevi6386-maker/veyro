import unittest
from unittest.mock import MagicMock, patch

from services import ai
from services.model_router import TEXT_FAST, TEXT_GENERAL, TEXT_REASONING, VeyroModelRouter


def _gemini_response(text):
    return MagicMock(
        status_code=200,
        headers={},
        json=lambda: {"candidates": [{"content": {"parts": [{"text": text}]}}]},
    )


def _openrouter_response(text):
    return MagicMock(choices=[MagicMock(message=MagicMock(content=text))])


class GeminiFastFallbackTests(unittest.TestCase):
    def _router(self):
        return VeyroModelRouter({
            "GEMINI_API_KEY": "gemini-test-key",
            "OPENROUTER_API_KEY": "openrouter-test-key",
        })

    def setUp(self):
        self.router = self._router()

    def test_fast_uses_gemini_primary_and_records_metadata(self):
        with patch.object(ai, "_MODEL_ROUTER", self.router), patch(
            "services.ai.gemini_text",
            return_value=ai.normalized_text_result(
                "gemini", "gemini-flash-lite-latest", "gemini answer", TEXT_FAST,
            ),
        ) as gemini:
            self.assertEqual(ai.complete_text([], request_class=TEXT_FAST), "gemini answer")

        gemini.assert_called_once()
        self.assertEqual(gemini.call_args.args[3], "gemini-flash-lite-latest")
        self.assertEqual(ai.last_result_metadata()["provider"], "gemini")

    def test_gemini_payload_preserves_system_history_and_roles(self):
        payload = ai._gemini_text_payload([
            {"role": "system", "content": "Veyro system instruction"},
            {"role": "user", "content": "First question"},
            {"role": "assistant", "content": "First answer"},
            {"role": "user", "content": "Current question"},
        ], 0.3, 32)

        self.assertEqual(payload["systemInstruction"]["parts"], [{"text": "Veyro system instruction"}])
        self.assertEqual(payload["contents"], [
            {"role": "user", "parts": [{"text": "First question"}]},
            {"role": "model", "parts": [{"text": "First answer"}]},
            {"role": "user", "parts": [{"text": "Current question"}]},
        ])

    @patch("services.ai.requests.post")
    def test_gemini_output_normalizes_before_shared_final_output_safety(self, post):
        post.return_value = _gemini_response(
            "Analysis: private notes\n\nFinal answer: Safe answer"
        )
        self.assertEqual(
            ai._final_user_facing_text(
                ai.gemini_text([], 0, 8, "gemini-flash-lite-latest", TEXT_FAST).final_text,
                "gemini", TEXT_FAST,
            ),
            "Safe answer",
        )

    @patch("services.ai.requests.post")
    def test_gemini_malformed_response_is_not_fake_success(self, post):
        post.return_value = MagicMock(status_code=200, headers={}, json=lambda: {"candidates": []})
        with self.assertRaises(ai.ProviderResponseFormatError):
            ai.gemini_text([], 0, 8, "gemini-flash-lite-latest", TEXT_FAST)

    def test_gemini_timeout_falls_back_to_openrouter(self):
        with patch.object(ai, "_MODEL_ROUTER", self.router), patch(
            "services.ai.gemini_text", side_effect=ai.ProviderUnavailableError("gemini", TEXT_FAST),
        ), patch(
            "services.ai._openrouter_completion", return_value=_openrouter_response("openrouter answer"),
        ) as openrouter:
            self.assertEqual(ai.complete_text([], request_class=TEXT_FAST), "openrouter answer")
        openrouter.assert_called_once()

    def test_gemini_429_falls_back_to_openrouter(self):
        with patch.object(ai, "_MODEL_ROUTER", self.router), patch(
            "services.ai.gemini_text", side_effect=ai.ProviderRateLimitError("gemini", TEXT_FAST),
        ), patch(
            "services.ai._openrouter_completion", return_value=_openrouter_response("openrouter answer"),
        ) as openrouter:
            self.assertEqual(ai.complete_text([], request_class=TEXT_FAST), "openrouter answer")
        openrouter.assert_called_once()

    def test_openrouter_429_skips_later_openrouter_aliases(self):
        with patch.object(ai, "_MODEL_ROUTER", self.router), patch(
            "services.ai.gemini_text", side_effect=ai.ProviderUnavailableError("gemini", TEXT_FAST),
        ), patch(
            "services.ai._openrouter_completion", side_effect=ai.ProviderRateLimitError("openrouter", TEXT_FAST),
        ) as openrouter:
            with self.assertRaises(ai.ProviderRateLimitError):
                ai.complete_text([], request_class=TEXT_FAST)
        openrouter.assert_called_once()

    def test_normal_and_smart_do_not_use_gemini(self):
        with patch.object(ai, "_MODEL_ROUTER", self.router), patch(
            "services.ai.gemini_text",
        ) as gemini, patch(
            "services.ai._openrouter_completion", return_value=_openrouter_response("ok"),
        ) as openrouter:
            self.assertEqual(ai.complete_text([], request_class=TEXT_GENERAL), "ok")
            self.assertEqual(ai.complete_text([], request_class=TEXT_REASONING), "ok")
        gemini.assert_not_called()
        self.assertEqual([call.args[0] for call in openrouter.call_args_list], [TEXT_GENERAL, TEXT_REASONING])


if __name__ == "__main__":
    unittest.main()
