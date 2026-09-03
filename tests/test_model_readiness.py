import os
import shutil
import tempfile
import time
import unittest
from unittest.mock import patch

import database as database_module
from app import app
from database import CURRENT_TERMS_VERSION, connect_db, create_user, get_user_by_email, init_db
from services.admin_repository import (
    migrate_admin_schema,
    update_ai_model_capability_readiness,
    update_ai_model_readiness,
)
from services.model_readiness import (
    COOLDOWN,
    HEALTHY,
    MODELS_BY_KEY,
    REGISTERED_MODELS,
    model_is_user_eligible,
    model_status,
    run_model_smoke_test,
    set_nvidia_capability_routing,
    set_user_routing,
)
from services.model_router import ProviderCooldown, TEXT_FAST, TEXT_REASONING, TRANSLATION, VeyroModelRouter


class ModelReadinessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_database = database_module.DATABASE
        cls.root = tempfile.mkdtemp(prefix="veyro-model-readiness-")
        database_module.DATABASE = os.path.join(cls.root, "readiness.db")
        init_db()
        migrate_admin_schema()
        create_user("administrator", "models-admin@example.test", "Valid-test-password-123!", "2026-08-22T00:00:00+00:00", CURRENT_TERMS_VERSION)
        create_user("member", "models-user@example.test", "Valid-test-password-123!", "2026-08-22T00:00:00+00:00", CURRENT_TERMS_VERSION)
        cls.admin = get_user_by_email("models-admin@example.test")
        cls.user = get_user_by_email("models-user@example.test")
        conn = connect_db()
        try:
            conn.execute("UPDATE users SET role = 'admin' WHERE id = ?", (cls.admin["id"],))
            conn.commit()
        finally:
            conn.close()
        migrate_admin_schema()
        app.config.update(TESTING=True)

    @classmethod
    def tearDownClass(cls):
        database_module.DATABASE = cls.original_database
        shutil.rmtree(cls.root, ignore_errors=True)

    def setUp(self):
        conn = connect_db()
        try:
            conn.execute("DELETE FROM ai_model_readiness")
            conn.execute("DELETE FROM ai_model_capability_readiness")
            conn.commit()
        finally:
            conn.close()
        self.env = {
            "CLOUDFLARE_ACCOUNT_ID": "account",
            "CLOUDFLARE_AI_TOKEN": "token",
            "BLUESMINDS_API_KEY": "key",
            "CLOUDFLARE_AI_ROUTING_ENABLED": "true",
            "BLUESMINDS_ROUTING_ENABLED": "true",
        }
        self.client = app.test_client()

    def login(self, user):
        conn = connect_db()
        version = conn.execute("SELECT session_version FROM users WHERE id = ?", (user["id"],)).fetchone()[0]
        conn.close()
        token = "model-readiness-csrf-token-0123456789"
        with self.client.session_transaction() as session:
            session.update({"user_id": user["id"], "role": user["role"], "session_version": version, "authenticated_at": int(time.time()), "reauthenticated_at": int(time.time()), "admin_csrf_token": token})
        return token

    def test_all_registered_models_have_safe_defaults(self):
        self.assertEqual(len(REGISTERED_MODELS), 21)
        self.assertEqual(len({model.key for model in REGISTERED_MODELS}), 21)
        status = model_status("bluesminds_glm_51", env=self.env)
        self.assertTrue(status["configured"])
        self.assertFalse(status["live_verified"])
        self.assertFalse(status["user_eligible"])

    def test_unverified_model_cannot_be_enabled_or_routed(self):
        with self.assertRaisesRegex(ValueError, "Live verification required"):
            set_user_routing("cloudflare_glm_47_flash", True, self.admin["id"], env=self.env)
        router = VeyroModelRouter({**self.env, "OPENROUTER_API_KEY": "existing"})
        self.assertEqual([candidate.model for candidate in router.route(TEXT_FAST)], [
            "openrouter/free", "dots-studio/dots-3-note-preview:free",
        ])

    def test_nvidia_lightning_requires_verification_and_explicit_routing_enablement(self):
        key = "nvidia_nemotron_35_lightning"
        nvidia_env = {
            **self.env,
            "NVIDIA_API_KEY": "test-key",
            "NVIDIA_ROUTING_ENABLED": "true",
            "OPENROUTER_API_KEY": "existing",
        }
        router = VeyroModelRouter(nvidia_env)
        self.assertNotIn(
            "nvidia/nemotron-3.5-lightning-30b-a3b",
            [candidate.model for candidate in router.route(TEXT_FAST)],
        )

        update_ai_model_readiness(key, health_state=HEALTHY, live_verified=True)
        status = set_user_routing(key, True, self.admin["id"], env=nvidia_env)
        self.assertTrue(status["user_eligible"])
        self.assertIn(
            "nvidia/nemotron-3.5-lightning-30b-a3b",
            [candidate.model for candidate in router.route(TEXT_FAST)],
        )

    def test_nvidia_lightning_is_unconfigured_without_the_api_key(self):
        status = model_status("nvidia_nemotron_35_lightning", env=self.env)
        self.assertFalse(status["configured"])
        self.assertFalse(status["user_eligible"])

    def test_nvidia_capability_readiness_cannot_unlock_a_sibling_capability(self):
        env = {**self.env, "NVIDIA_API_KEY": "test-key", "NVIDIA_ROUTING_ENABLED": "true"}
        key = "nvidia_riva_translate"
        with self.assertRaisesRegex(ValueError, "Capability live verification"):
            set_nvidia_capability_routing(key, "translation", True, self.admin["id"], env=env)
        update_ai_model_capability_readiness(
            key, "translation", health_state=HEALTHY, live_verified=True,
            checked=True, succeeded=True, updated_by=self.admin["id"],
        )
        enabled = set_nvidia_capability_routing(key, "translation", True, self.admin["id"], env=env)
        self.assertTrue(enabled["user_eligible"])
        self.assertTrue(model_is_user_eligible("nvidia", "nvidia/riva-translate-4b-instruct-v2", env=env, task=TRANSLATION))
        self.assertFalse(model_is_user_eligible("nvidia", "nvidia/nemotron-3-embed-1b", env=env, task="embedding"))

    @patch("services.model_readiness.nvidia_lightning_think_live_verified", return_value=False)
    def test_nvidia_lightning_think_route_stays_gated_until_capability_is_verified(self, _think_verified):
        key = "nvidia_nemotron_35_lightning"
        nvidia_env = {
            **self.env,
            "NVIDIA_API_KEY": "test-key",
            "NVIDIA_ROUTING_ENABLED": "true",
        }
        update_ai_model_readiness(key, health_state=HEALTHY, live_verified=True)
        set_user_routing(key, True, self.admin["id"], env=nvidia_env)
        router = VeyroModelRouter(nvidia_env)
        self.assertNotIn(
            "nvidia/nemotron-3.5-lightning-30b-a3b",
            [candidate.model for candidate in router.route(TEXT_REASONING)],
        )

    def test_nvidia_lightning_think_route_is_eligible_after_capability_verification(self):
        key = "nvidia_nemotron_35_lightning"
        nvidia_env = {
            **self.env,
            "NVIDIA_API_KEY": "test-key",
            "NVIDIA_ROUTING_ENABLED": "true",
        }
        update_ai_model_readiness(key, health_state=HEALTHY, live_verified=True)
        set_user_routing(key, True, self.admin["id"], env=nvidia_env)
        router = VeyroModelRouter(nvidia_env)
        self.assertIn(
            "nvidia/nemotron-3.5-lightning-30b-a3b",
            [candidate.model for candidate in router.route(TEXT_REASONING)],
        )

    def test_healthy_verified_model_can_be_enabled_and_cooldown_removes_it(self):
        key = "cloudflare_glm_47_flash"
        update_ai_model_readiness(key, health_state=HEALTHY, live_verified=True, updated_by=self.admin["id"])
        status = set_user_routing(key, True, self.admin["id"], env=self.env)
        self.assertTrue(status["user_eligible"])
        self.assertTrue(model_is_user_eligible("cloudflare", MODELS_BY_KEY[key].model_id, env=self.env))
        now = [0.0]
        breaker = ProviderCooldown(1, 20, clock=lambda: now[0])
        breaker.record_transient_failure("cloudflare", MODELS_BY_KEY[key].model_id)
        self.assertEqual(model_status(key, env=self.env, cooldown=breaker)["health_state"], COOLDOWN)
        now[0] = 21.0
        self.assertTrue(model_status(key, env=self.env, cooldown=breaker)["user_eligible"])

    def test_provider_routing_must_be_enabled_before_user_intent_can_be_set(self):
        key = "cloudflare_glm_47_flash"
        update_ai_model_readiness(key, health_state=HEALTHY, live_verified=True)
        disabled_provider = {**self.env, "CLOUDFLARE_AI_ROUTING_ENABLED": "false"}
        with self.assertRaisesRegex(ValueError, "Provider routing is disabled"):
            set_user_routing(key, True, self.admin["id"], env=disabled_provider)

    def test_retryable_smoke_failure_persists_cooldown_and_never_enables_users(self):
        key = "bluesminds_deepseek_r1"
        with patch("services.ai._run_text_provider", side_effect=TimeoutError()):
            status = run_model_smoke_test(key, self.admin["id"], env=self.env)
        self.assertEqual(status["health_state"], COOLDOWN)
        self.assertFalse(status["live_verified"])
        self.assertFalse(status["user_eligible"])
        self.assertTrue(status["cooldown_until"])

    def test_successful_admin_smoke_recovers_model_but_keeps_users_off(self):
        key = "bluesminds_deepseek_r1"
        with patch("services.ai._run_text_provider", return_value="VEYRO_OK"):
            status = run_model_smoke_test(key, self.admin["id"], env=self.env)
        self.assertEqual(status["health_state"], HEALTHY)
        self.assertTrue(status["live_verified"])
        self.assertFalse(status["user_routing_enabled"])

    def test_llama_license_required_is_never_eligible(self):
        key = "cloudflare_llama_vision"
        update_ai_model_readiness(key, health_state=HEALTHY, live_verified=True, user_routing_enabled=True)
        status = model_status(key, env=self.env)
        self.assertFalse(status["license_ready"])
        self.assertFalse(status["user_eligible"])

    def test_admin_endpoints_are_sanitized_and_normal_users_are_denied(self):
        self.assertEqual(self.client.get("/admin/api/v1/ai-models").status_code, 401)
        self.login(self.user)
        self.assertEqual(self.client.get("/admin/api/v1/ai-models").status_code, 403)
        self.client = app.test_client()
        token = self.login(self.admin)
        response = self.client.get("/admin/api/v1/ai-models")
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(len(body["data"]), 21)
        self.assertNotIn("api_key", str(body).lower())
        self.assertNotIn("authorization", str(body).lower())
        blocked = self.client.patch(
            "/admin/api/v1/ai-models/cloudflare_glm_47_flash/user-routing",
            json={"enabled": True, "provider": "attacker", "model": "anything"},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(blocked.status_code, 400)
        self.assertEqual(
            self.client.patch(
                "/admin/api/v1/ai-models/not-registered/user-routing",
                json={"enabled": False},
                headers={"X-CSRF-Token": token},
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post("/admin/api/v1/ai-models/bluesminds_deepseek_r1/test").status_code,
            403,
        )


if __name__ == "__main__":
    unittest.main()
