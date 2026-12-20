import unittest
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from services import ai
from services.media_generation.registry import MediaProviderRegistry
from services.media_generation.cloudflare import CloudflareImageProvider, CloudflareMediaError
from services.media_generation.models import MediaGenerationRequest
from services.model_router import (
    IMAGE_GENERATION,
    TEXT_FAST,
    TEXT_GENERAL,
    TEXT_REASONING,
    VISION,
    ModelCandidate,
    ProviderCooldown,
    VeyroModelRouter,
)


class ProviderRouterFoundationTests(unittest.TestCase):
    def _router(self, **env):
        values = {
            "CLOUDFLARE_ACCOUNT_ID": "account",
            "CLOUDFLARE_AI_TOKEN": "token",
            "BLUESMINDS_API_KEY": "blue-key",
            "OPENROUTER_API_KEY": "existing-key",
            "NVIDIA_API_KEY": "vision-key",
        }
        values.update(env)
        return VeyroModelRouter(values)

    def test_cloudflare_config_requires_both_values(self):
        self.assertFalse(VeyroModelRouter({}).provider_configured("cloudflare"))
        self.assertFalse(VeyroModelRouter({"CLOUDFLARE_ACCOUNT_ID": "x"}).provider_configured("cloudflare"))
        self.assertTrue(self._router().provider_configured("cloudflare"))
        self.assertFalse(self._router().provider_routing_enabled("cloudflare"))

    def test_conservative_routes_keep_cloudflare_registered_but_disabled(self):
        router = self._router(CLOUDFLARE_LLAMA_VISION_LICENSE_ACCEPTED="true")
        self.assertEqual([x.model for x in router.route(TEXT_FAST)], [
            "openrouter/free",
            "dots-studio/dots-3-note-preview:free",
        ])
        self.assertEqual([x.model for x in router.route(TEXT_GENERAL)], [
            "openrouter/free",
        ])
        self.assertEqual([x.model for x in router.route(TEXT_REASONING)], [
            "openrouter/free",
        ])
        self.assertEqual([x.model for x in router.route(VISION)], [
            "dots-studio/dots-3-note-preview:free",
            "meta/llama-3.2-90b-vision-instruct",
        ])
        cloudflare = [candidate for candidate in router.candidates(TEXT_FAST) if candidate.provider == "cloudflare"]
        self.assertTrue(all(candidate.configured for candidate in cloudflare))
        self.assertTrue(all(not candidate.enabled_for_routing and not candidate.available for candidate in cloudflare))

    def test_provider_enable_alone_does_not_route_unverified_models(self):
        router = self._router(
            CLOUDFLARE_AI_ROUTING_ENABLED="true",
            CLOUDFLARE_LLAMA_VISION_LICENSE_ACCEPTED="true",
            BLUESMINDS_ROUTING_ENABLED="true",
        )
        self.assertEqual([x.model for x in router.route(TEXT_FAST)], [
            "openrouter/free",
            "dots-studio/dots-3-note-preview:free",
        ])
        self.assertEqual([x.model for x in router.route(VISION)], [
            "dots-studio/dots-3-note-preview:free",
            "meta/llama-3.2-90b-vision-instruct",
        ])

    def test_disabled_cloudflare_does_not_delay_normal_text_request(self):
        router = self._router()
        with patch.object(ai, "_MODEL_ROUTER", router), patch(
            "services.ai.cloudflare_text"
        ) as cloudflare_call, patch(
            "services.ai.openrouter_client.chat.completions.create",
            return_value=MagicMock(choices=[MagicMock(finish_reason="stop", message=MagicMock(content="VEYRO_OK"))]),
        ):
            answer = ai.complete_text(
                [{"role": "user", "content": "Reply with exactly: VEYRO_OK"}],
                request_class=TEXT_FAST,
            )
        self.assertEqual(answer, "VEYRO_OK")
        cloudflare_call.assert_not_called()

    def test_openrouter_rate_limit_skips_a_distinct_openrouter_alias(self):
        router = self._router()
        with patch.object(ai, "_MODEL_ROUTER", router), patch(
            "services.ai._openrouter_completion",
            side_effect=ai.ProviderRateLimitError("openrouter", TEXT_FAST),
        ) as completion:
            with self.assertRaises(ai.ProviderRateLimitError):
                ai.complete_text([], request_class=TEXT_FAST)

        completion.assert_called_once()

    def test_authentication_failure_quarantines_provider_aliases_and_uses_independent_fallback(self):
        cooldown = ProviderCooldown()
        candidates = (
            ModelCandidate("openrouter", "alias-a", TEXT_GENERAL, "test", "test", True, True, True),
            ModelCandidate("openrouter", "alias-b", TEXT_GENERAL, "test", "test", True, True, True),
            ModelCandidate("nvidia", "independent", TEXT_GENERAL, "test", "test", True, True, True),
        )

        class StubRouter:
            def __init__(self):
                self.cooldown = cooldown

            def route(self, _task):
                return tuple(
                    item for item in candidates
                    if self.cooldown.is_available(item.provider, item.model)
                )

            def candidates(self, _task):
                return candidates

        def dispatch(provider, model, *_args):
            if provider == "openrouter":
                raise ai.ProviderAuthenticationError(provider, TEXT_GENERAL)
            return "independent fallback"

        router = StubRouter()
        with patch.object(ai, "_MODEL_ROUTER", router), patch(
            "services.ai._run_text_provider", side_effect=dispatch,
        ) as provider_call:
            self.assertEqual(
                ai.complete_text([], request_class=TEXT_GENERAL),
                "independent fallback",
            )

        self.assertEqual(
            [(call.args[0], call.args[1]) for call in provider_call.call_args_list],
            [("openrouter", "alias-a"), ("nvidia", "independent")],
        )
        self.assertTrue(cooldown.authentication_quarantined("openrouter"))
        self.assertFalse(cooldown.is_available("openrouter", "alias-b"))
        self.assertTrue(cooldown.is_available("nvidia", "independent"))

    def test_duplicate_fast_candidate_is_not_retried_after_a_429(self):
        router = self._router(
            VEYRO_FAST_OPENROUTER_MODEL="openrouter/free",
            VEYRO_FAST_OPENROUTER_FALLBACK_MODEL="openrouter/free",
        )
        with patch.object(ai, "_MODEL_ROUTER", router), patch(
            "services.ai._openrouter_completion",
            side_effect=ai.ProviderRateLimitError("openrouter", TEXT_FAST),
        ) as completion:
            with self.assertRaises(ai.ProviderRateLimitError):
                ai.complete_text([], request_class=TEXT_FAST)

        completion.assert_called_once()

    def test_openrouter_rate_limit_preserves_the_first_retry_after(self):
        router = self._router()
        with patch.object(ai, "_MODEL_ROUTER", router), patch(
            "services.ai._openrouter_completion",
            side_effect=ai.ProviderRateLimitError("openrouter", TEXT_FAST, retry_after=3),
        ) as completion:
            with self.assertRaises(ai.ProviderRateLimitError) as caught:
                ai.complete_text([], request_class=TEXT_FAST)

        self.assertEqual(caught.exception.retry_after, 3)
        completion.assert_called_once()

    def test_reasoning_429_cools_only_failed_model_and_uses_next_eligible_provider(self):
        cooldown = ProviderCooldown(1, 30)
        candidates = (
            ModelCandidate(
                "openrouter", "openrouter/free", TEXT_REASONING,
                "primary", "free_allocation", True, True, True,
            ),
            ModelCandidate(
                "nvidia", "verified/reasoner", TEXT_REASONING,
                "fallback", "paid_or_unknown", True, True, True,
            ),
        )

        class StubRouter:
            def __init__(self):
                self.cooldown = cooldown

            def candidates(self, _task):
                return candidates

            def route(self, _task):
                return tuple(
                    item for item in candidates
                    if self.cooldown.is_available(item.provider, item.model)
                )

        def dispatch(provider, model, *_args):
            if provider == "openrouter":
                raise ai.ProviderRateLimitError(provider, TEXT_REASONING)
            return "reasoning fallback"

        with patch.object(ai, "_MODEL_ROUTER", StubRouter()), patch(
            "services.ai._run_text_provider", side_effect=dispatch,
        ) as provider_call:
            self.assertEqual(
                ai.complete_text([], request_class=TEXT_REASONING),
                "reasoning fallback",
            )

        self.assertEqual(
            [(call.args[0], call.args[1]) for call in provider_call.call_args_list],
            [("openrouter", "openrouter/free"), ("nvidia", "verified/reasoner")],
        )
        self.assertFalse(cooldown.is_available("openrouter", "openrouter/free"))
        self.assertTrue(cooldown.is_available("nvidia", "verified/reasoner"))

    def test_reasoning_cooldown_does_not_remove_fast_gemini_or_other_models(self):
        cooldown = ProviderCooldown(1, 30)
        router = VeyroModelRouter({
            "GEMINI_API_KEY": "gemini-test-key",
            "OPENROUTER_API_KEY": "openrouter-test-key",
        }, cooldown=cooldown)
        cooldown.record_transient_failure("openrouter", "openrouter/free")

        self.assertEqual(
            [(item.provider, item.model) for item in router.route(TEXT_REASONING)],
            [("gemini", ai.DEFAULT_GEMINI_CHAT_MODEL)],
        )
        self.assertEqual(
            [(item.provider, item.model) for item in router.route(TEXT_FAST)],
            [
                ("gemini", "gemini-flash-lite-latest"),
                ("openrouter", "dots-studio/dots-3-note-preview:free"),
            ],
        )

    def test_empty_reasoning_route_returns_retryable_unavailable_error(self):
        class EmptyRouter:
            cooldown = ProviderCooldown()

            @staticmethod
            def candidates(_task):
                return ()

            @staticmethod
            def route(_task):
                return ()

        with patch.object(ai, "_MODEL_ROUTER", EmptyRouter()):
            with self.assertRaises(ai.ProviderUnavailableError) as caught:
                ai.complete_text([], request_class=TEXT_REASONING)

        self.assertEqual(caught.exception.status_code, 503)
        self.assertEqual(caught.exception.stage, TEXT_REASONING)

    def test_normal_and_smart_keep_their_existing_request_classes(self):
        router = self._router()
        with patch.object(ai, "_MODEL_ROUTER", router), patch(
            "services.ai._openrouter_completion",
            return_value=MagicMock(choices=[MagicMock(finish_reason="stop", message=MagicMock(content="ok"))]),
        ) as completion:
            self.assertEqual(ai.complete_text([], request_class=TEXT_GENERAL), "ok")
            self.assertEqual(ai.complete_text([], request_class=TEXT_REASONING), "ok")

        self.assertEqual([call.args[0] for call in completion.call_args_list], [TEXT_GENERAL, TEXT_REASONING])

    @patch("services.model_readiness.model_is_user_eligible", return_value=True)
    def test_local_nvidia_canary_prioritizes_only_verified_lightning(self, _eligible):
        router = self._router(
            NVIDIA_ROUTING_ENABLED="true",
            NVIDIA_LIGHTNING_LOCAL_CANARY_PRIORITY="true",
        )
        for task in (TEXT_FAST, TEXT_GENERAL, TEXT_REASONING):
            candidate = router.route(task)[0]
            self.assertEqual(candidate.provider, "nvidia")
            self.assertEqual(candidate.model, "nvidia/nemotron-3.5-lightning-30b-a3b")

    def test_nvidia_canary_disabled_or_missing_key_keeps_existing_routes(self):
        disabled = self._router(
            NVIDIA_ROUTING_ENABLED="false",
            NVIDIA_LIGHTNING_LOCAL_CANARY_PRIORITY="true",
        )
        no_key = self._router(
            NVIDIA_API_KEY="",
            NVIDIA_ROUTING_ENABLED="true",
            NVIDIA_LIGHTNING_LOCAL_CANARY_PRIORITY="true",
        )
        for router in (disabled, no_key):
            self.assertEqual(
                [candidate.model for candidate in router.route(TEXT_GENERAL)],
                ["openrouter/free"],
            )

    @patch("services.model_readiness.model_is_user_eligible", return_value=True)
    def test_nvidia_canary_unavailability_falls_back_to_existing_provider(self, _eligible):
        router = self._router(
            NVIDIA_ROUTING_ENABLED="true",
            NVIDIA_LIGHTNING_LOCAL_CANARY_PRIORITY="true",
        )

        def dispatch(provider, model, messages, temperature, token_limit, stage):
            if provider == "nvidia":
                raise ai.ProviderUnavailableError("nvidia", stage)
            return "fallback answer"

        with patch.object(ai, "_MODEL_ROUTER", router), patch(
            "services.ai._run_text_provider", side_effect=dispatch
        ) as call:
            self.assertEqual(ai.complete_text([], request_class=TEXT_GENERAL), "fallback answer")

        self.assertEqual([item.args[0] for item in call.call_args_list[:2]], ["nvidia", "openrouter"])
        self.assertTrue(ai.last_result_metadata()["fallback_used"])

    def test_dynamic_openrouter_free_omits_incompatible_reasoning_extension(self):
        response = MagicMock(choices=[MagicMock(finish_reason="stop", message=MagicMock(content="ok"))])
        with patch("services.ai._openrouter_completion", return_value=response) as completion:
            self.assertEqual(
                ai._openrouter_text([], 0, 8, "openrouter/free", TEXT_FAST).final_text,
                "ok",
            )

        self.assertNotIn("extra_body", completion.call_args.kwargs)

    def test_unaccepted_llama_license_is_unavailable_not_accepted(self):
        candidates = self._router().candidates(VISION)
        self.assertFalse(candidates[3].available)
        self.assertEqual(candidates[3].model, "@cf/meta/llama-3.2-11b-vision-instruct")

    def test_openrouter_vision_is_first_with_default_model(self):
        candidates = self._router().candidates(VISION)
        self.assertEqual(candidates[0].provider, "openrouter")
        self.assertEqual(candidates[0].model, "dots-studio/dots-3-note-preview:free")
        self.assertTrue(candidates[0].available)

    def test_openrouter_vision_model_honors_environment_override(self):
        router = self._router(VEYRO_VISION_OPENROUTER_MODEL="provider/vision-override")
        self.assertEqual(router.candidates(VISION)[0].model, "provider/vision-override")

    def test_image_models_are_registered_in_order(self):
        self.assertEqual([x.model for x in self._router().candidates(IMAGE_GENERATION)], [
            "@cf/black-forest-labs/flux-1-schnell", "@cf/leonardo/phoenix-1.0", "@cf/leonardo/lucid-origin",
        ])
        registry = MediaProviderRegistry(env={
            "IMAGE_GENERATION_PROVIDER": "cloudflare",
            "CLOUDFLARE_ACCOUNT_ID": "account", "CLOUDFLARE_AI_TOKEN": "token",
        })
        self.assertEqual(registry.models_for("image"), ())
        self.assertFalse(registry.public_capabilities()["image"])
        enabled_registry = MediaProviderRegistry(env={
            "IMAGE_GENERATION_PROVIDER": "cloudflare",
            "CLOUDFLARE_ACCOUNT_ID": "account", "CLOUDFLARE_AI_TOKEN": "token",
            "CLOUDFLARE_AI_ROUTING_ENABLED": "true",
        })
        self.assertFalse(enabled_registry.public_capabilities()["image"])

    def test_bluesminds_and_bytez_are_optional(self):
        self.assertFalse(VeyroModelRouter({}).provider_configured("bluesminds"))
        self.assertFalse(self._router().provider_routing_enabled("bluesminds"))
        self.assertFalse(VeyroModelRouter({}).provider_configured("bytez"))
        bytez = VeyroModelRouter({
            "BYTEZ_API_KEY": "key", "VIDEO_GENERATION_PROVIDER": "bytez",
            "VIDEO_GENERATION_MODEL": "unverified-video-model",
        })
        self.assertEqual(bytez.route("video_generation"), ())
        self.assertEqual(bytez.candidates("video_generation")[0].cost_class, "paid_or_unknown")
        self.assertFalse(bytez.candidates("video_generation")[0].available)

    def test_cooldown_opens_only_after_repeated_transient_failure(self):
        now = [1.0]
        breaker = ProviderCooldown(2, 20, clock=lambda: now[0])
        breaker.record_transient_failure("cloudflare", "model")
        self.assertTrue(breaker.is_available("cloudflare", "model"))
        breaker.record_transient_failure("cloudflare", "model")
        self.assertFalse(breaker.is_available("cloudflare", "model"))
        now[0] = 22.0
        self.assertTrue(breaker.is_available("cloudflare", "model"))

    @patch("services.ai.requests.post")
    def test_cloudflare_errors_are_sanitized(self, post):
        post.return_value = MagicMock(status_code=401, headers={})
        with self.assertRaises(ai.ProviderAuthenticationError) as caught:
            ai.cloudflare_text([], 0.1, 10, model="@cf/zai-org/glm-4.7-flash")
        self.assertNotIn("token", str(caught.exception).lower())

    @patch("services.ai.requests.post", side_effect=ai.requests.Timeout())
    def test_timeout_is_provider_unavailable(self, _post):
        with self.assertRaises(ai.ProviderUnavailableError):
            ai.cloudflare_text([], 0.1, 10, model="@cf/zai-org/glm-4.7-flash")

    @patch("services.ai.requests.post")
    def test_bluesminds_uses_verified_base_url_and_normalizes_failures(self, post):
        post.return_value = MagicMock(status_code=429, headers={"Retry-After": "1"})
        with patch.object(ai, "BLUESMINDS_API_KEY", "test-key"):
            with self.assertRaises(ai.ProviderRateLimitError):
                ai.bluesminds_text([], 0, 10, "deepseek-v3", "test")
        self.assertTrue(post.call_args.args[0].startswith("https://api.bluesminds.com/v1/chat/completions"))

    @patch("services.ai.requests.post", side_effect=ai.requests.Timeout())
    def test_bluesminds_timeout_is_retryable_and_secret_free(self, _post):
        with patch.object(ai, "BLUESMINDS_API_KEY", "test-key"):
            with self.assertRaises(ai.ProviderUnavailableError) as caught:
                ai.bluesminds_text([], 0, 10, "deepseek-v3", "test")
        self.assertNotIn("test-key", str(caught.exception))

    @patch("services.ai.requests.post")
    def test_bluesminds_5xx_is_retryable_but_invalid_request_is_not(self, post):
        with patch.object(ai, "BLUESMINDS_API_KEY", "test-key"):
            post.return_value = MagicMock(status_code=503, headers={})
            with self.assertRaises(ai.ProviderUnavailableError):
                ai.bluesminds_text([], 0, 10, "deepseek-v3", "test")
            post.return_value = MagicMock(status_code=400, headers={})
            with self.assertRaises(ai.ProviderInvalidRequestError):
                ai.bluesminds_text([], 0, 10, "deepseek-v3", "test")

    @patch("services.media_generation.cloudflare.requests.post")
    def test_media_503_does_not_create_a_fake_artifact(self, post):
        post.return_value = MagicMock(status_code=503)
        with tempfile.TemporaryDirectory() as temporary_directory:
            provider = CloudflareImageProvider("account", "token", media_root=temporary_directory)
            with self.assertRaises(CloudflareMediaError) as caught:
                provider.submit_with_model(
                    MediaGenerationRequest(generation_type="image", prompt="blue cube"),
                    "no-artifact",
                    "@cf/black-forest-labs/flux-1-schnell",
                )
            self.assertEqual(caught.exception.status_code, 503)
            self.assertEqual(list(Path(temporary_directory).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
