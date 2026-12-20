
import unittest
from unittest.mock import MagicMock, patch

from services import ai
from services.ai import (
    MODEL_REGISTRY,
    complete_text,
    complete_vision,
    get_active_ai_config,
    provider_capabilities,
    _translate_to_hindi,
)


class Day3AIRouterTests(unittest.TestCase):

    def test_active_config_has_no_secret_keys(self):
        config = get_active_ai_config()
        joined = " ".join(str(v) for v in config.values())
        self.assertNotIn("GOCSPX-", joined)
        self.assertNotIn("sk-", joined)
        self.assertEqual(config["text_provider"], "openrouter")
        self.assertEqual(config["vision_primary_provider"], "nvidia")
        self.assertEqual(config["vision_fallback_provider"], "cloudflare")
        self.assertEqual(config["text_model"], ai.TEXT_MODEL)

    def test_registry_keeps_current_models(self):
        self.assertEqual(
            MODEL_REGISTRY["text"]["model"],
            ai.TEXT_MODEL,
        )
        self.assertEqual(
            MODEL_REGISTRY["vision_primary"]["model"],
            "meta/llama-3.2-90b-vision-instruct",
        )
        self.assertEqual(
            MODEL_REGISTRY["vision_fallback"]["model"],
            "@cf/meta/llama-4-scout-17b-16e-instruct",
        )

    def test_capability_detection_is_boolean_flags(self):
        caps = provider_capabilities()
        self.assertIn("openrouter", caps)
        self.assertIn("nvidia", caps)
        self.assertIn("cloudflare", caps)
        self.assertIsInstance(
            caps["openrouter"]["configured"],
            bool,
        )

    @patch("services.ai.openrouter_client.chat.completions.create")
    def test_complete_text_uses_free_openrouter_model_without_reasoning_extension(self, mock_create):
        mock_create.return_value = MagicMock(
            choices=[
                MagicMock(
                    finish_reason="stop",
                    message=MagicMock(content="hello"),
                )
            ]
        )

        messages = [{"role": "user", "content": "hi"}]
        reply = complete_text(
            messages,
            temperature=0.3,
            max_tokens=512,
        )

        self.assertEqual(reply, "hello")
        kwargs = mock_create.call_args.kwargs

        self.assertEqual(kwargs["model"], ai.TEXT_MODEL)
        self.assertEqual(kwargs["messages"], messages)
        self.assertEqual(kwargs["temperature"], 0.3)
        self.assertEqual(kwargs["max_tokens"], 512)

        # `openrouter/free` dynamically selects upstream models. The
        # reasoning extension is omitted because some eligible free models
        # reject it with a 400; final-output filtering still runs locally.
        self.assertNotIn("extra_body", kwargs)

    @patch("services.ai.openrouter_client.chat.completions.create")
    def test_complete_text_uses_only_structured_final_text(self, mock_create):
        mock_create.return_value = MagicMock(
            choices=[
                MagicMock(
                    finish_reason="stop",
                    message=MagicMock(
                        content=[
                            {
                                "type": "reasoning",
                                "text": "private reasoning",
                            },
                            {
                                "type": "text",
                                "text": "hello",
                            },
                        ]
                    ),
                )
            ]
        )

        self.assertEqual(complete_text([]), "hello")

    @patch("services.ai.openrouter_client.chat.completions.create")
    def test_complete_text_rejects_empty_or_non_text_content(self, mock_create):
        mock_create.return_value = MagicMock(
            choices=[
                MagicMock(
                    finish_reason="stop",
                    message=MagicMock(
                        content=[
                            {
                                "type": "reasoning",
                                "text": "private reasoning",
                            },
                        ]
                    ),
                )
            ]
        )

        with self.assertRaises(ai.ProviderResponseFormatError):
            ai._openrouter_text(
                [],
                0.3,
                1024,
                "openrouter/free",
                ai.TEXT_GENERAL,
            )

    @patch("services.ai.openrouter_client.chat.completions.create")
    def test_translation_uses_the_same_free_model_compatibility_contract(self, mock_create):
        mock_create.return_value = MagicMock(
            choices=[
                MagicMock(
                    finish_reason="stop",
                    message=MagicMock(content="नमस्ते"),
                )
            ]
        )

        self.assertEqual(
            _translate_to_hindi("hello"),
            "नमस्ते",
        )

        self.assertNotIn(
            "extra_body",
            mock_create.call_args.kwargs,
        )

    @patch("services.ai.openrouter_client.chat.completions.create")
    def test_named_openrouter_models_keep_the_provider_specific_reasoning_extension(self, mock_create):
        mock_create.return_value = MagicMock(
            choices=[
                MagicMock(
                    finish_reason="stop",
                    message=MagicMock(content="hello"),
                )
            ]
        )

        self.assertEqual(
            ai._openrouter_text(
                [],
                0.3,
                512,
                "example/model",
                ai.TEXT_GENERAL,
            ).final_text,
            "hello",
        )

        self.assertEqual(
            mock_create.call_args.kwargs["extra_body"],
            {"reasoning": {"exclude": True}},
        )

    @patch("services.ai.nvidia_vision", return_value="nvidia-ok")
    @patch("services.ai.cloudflare_vision")
    def test_complete_vision_uses_nvidia_first(self, mock_cf, mock_nv):
        reply = complete_vision(
            "what is this",
            "abc",
            "image/jpeg",
        )

        self.assertEqual(reply, "nvidia-ok")
        mock_nv.assert_called_once()
        mock_cf.assert_not_called()

    @patch("services.ai.nvidia_vision", side_effect=RuntimeError("nvidia down"))
    @patch("services.ai.cloudflare_vision", return_value="cf-ok")
    def test_complete_vision_falls_back_to_cloudflare(self, mock_cf, mock_nv):
        with patch(
            "services.ai._cloudflare_text_configured",
            return_value=True,
        ):
            reply = complete_vision(
                "what is this",
                "abc",
                "image/png",
                fallback_mime_type="image/jpeg",
            )

        self.assertEqual(reply, "cf-ok")

        mock_cf.assert_called_once_with(
            "what is this",
            "abc",
            "image/jpeg",
        )

    @patch("services.ai.cloudflare_vision", return_value="cf-ok")
    @patch("services.ai.nvidia_vision")
    def test_nvidia_timeout_falls_back_to_cloudflare(self, mock_nv, mock_cf):
        import requests

        mock_nv.side_effect = requests.exceptions.Timeout(
            "nvidia timed out"
        )

        with patch(
            "services.ai._cloudflare_text_configured",
            return_value=True,
        ):
            self.assertEqual(
                complete_vision(
                    "what",
                    "abc",
                    "image/jpeg",
                ),
                "cf-ok",
            )

        mock_cf.assert_called_once()

    def test_vision_timeouts_fit_gunicorn_worker(self):
        self.assertEqual(
            ai.GUNICORN_WORKER_TIMEOUT_SECONDS,
            30,
        )

        self.assertEqual(
            ai.NVIDIA_TIMEOUT_SECONDS,
            (5, 25),
        )

        self.assertEqual(
            ai.NVIDIA_CONNECT_TIMEOUT_SECONDS,
            5,
        )

        self.assertEqual(
            ai.NVIDIA_READ_TIMEOUT_SECONDS,
            25,
        )

        self.assertLess(
            ai.NVIDIA_READ_TIMEOUT_SECONDS,
            ai.GUNICORN_WORKER_TIMEOUT_SECONDS,
        )

        self.assertLess(
            ai.CLOUDFLARE_TIMEOUT_SECONDS,
            ai.GUNICORN_WORKER_TIMEOUT_SECONDS,
        )

        self.assertEqual(
            ai.OPENROUTER_TIMEOUT_SECONDS,
            15,
        )

        self.assertEqual(
            ai.GEMINI_TIMEOUT_SECONDS,
            12,
        )

        self.assertEqual(
            ai.CLOUDFLARE_TIMEOUT_SECONDS,
            8,
        )

    @patch("services.ai.nvidia_vision", side_effect=RuntimeError("nvidia down"))
    @patch("services.ai.cloudflare_vision", side_effect=RuntimeError("cf down"))
    def test_complete_vision_raises_when_both_fail(self, mock_cf, mock_nv):
        with self.assertRaises(RuntimeError):
            complete_vision(
                "what is this",
                "abc",
                "image/jpeg",
            )


if __name__ == "__main__":
    unittest.main()
