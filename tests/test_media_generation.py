import unittest
import uuid

import app as app_module
from database import create_conversation, create_user, delete_user, get_user_by_email
from services.media_generation.models import (
    GeneratedArtifact,
    ProviderCapabilities,
    ProviderSubmission,
)
from services.media_generation.providers import MediaComposer, MediaProvider
from services.media_generation.registry import MediaProviderRegistry
from services.media_generation.service import MediaGenerationService, parse_generation_request


class FakeMediaProvider(MediaProvider):
    identifier = "fake"

    def __init__(self, capabilities):
        self.capabilities = capabilities

    def submit(self, request, job_id):
        artifact_type = "image" if request.generation_type == "image" else "video"
        return ProviderSubmission(
            status="completed",
            provider_job_id=f"fake-{job_id}",
            progress=100,
            artifacts=(GeneratedArtifact(
                artifact_type=artifact_type,
                mime_type="image/png" if artifact_type == "image" else "video/mp4",
                storage_key=f"test-only/{job_id}",
                byte_size=12,
                width=64 if artifact_type == "image" else None,
                height=64 if artifact_type == "image" else None,
            ),),
        )

    def cancel(self, provider_job_id):
        return True


class PendingFakeMediaProvider(FakeMediaProvider):
    def submit(self, request, job_id):
        return ProviderSubmission(
            status="processing",
            provider_job_id=f"pending-{job_id}",
            progress=25,
        )


class FakeComposer(MediaComposer):
    available = True

    def compose(self, request, job_id, video_provider, video_audio_provider):
        return ProviderSubmission(
            status="completed",
            provider_job_id=f"composed-{job_id}",
            progress=100,
            artifacts=(GeneratedArtifact(
                artifact_type="video", mime_type="video/mp4",
                storage_key=f"test-only/{job_id}.mp4", duration_seconds=3,
            ),),
        )


class MediaGenerationRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app_module.app.test_client()
        self.original_service = app_module.media_generation_service
        suffix = uuid.uuid4().hex[:10]
        self.email_a = f"media-a-{suffix}@example.com"
        self.email_b = f"media-b-{suffix}@example.com"
        create_user(f"mediaa{suffix}", self.email_a, "test-pass-123")
        create_user(f"mediab{suffix}", self.email_b, "test-pass-123")
        self.user_a = get_user_by_email(self.email_a)
        self.user_b = get_user_by_email(self.email_b)
        self.conv_a = create_conversation(self.user_a["id"], "Media A")

    def tearDown(self):
        app_module.media_generation_service = self.original_service
        delete_user(self.user_a["id"])
        delete_user(self.user_b["id"])

    def _login(self, user):
        with self.client.session_transaction() as sess:
            sess["user_id"] = user["id"]
            sess["role"] = "user"
            sess["conversation_id"] = self.conv_a

    def _fake_service(self, *, video_native_audio=False, composed=False, pending=False):
        capabilities = ProviderCapabilities(
            image_generation=True,
            video_generation=True,
            video_audio_generation=True,
            video_native_audio=video_native_audio,
            async_generation=True,
            cancellation=True,
        )
        provider = (PendingFakeMediaProvider if pending else FakeMediaProvider)(capabilities)
        env = {
            "IMAGE_GENERATION_PROVIDER": "fake",
            "VIDEO_GENERATION_PROVIDER": "fake",
            "VIDEO_AUDIO_PROVIDER": "fake",
        }
        return MediaGenerationService(MediaProviderRegistry(
            {"fake": provider}, FakeComposer() if composed else None, env,
        ))

    def test_disabled_capabilities_are_safe_and_have_no_secrets(self):
        self._login(self.user_a)
        response = self.client.get("/api/media/capabilities")
        self.assertEqual(response.status_code, 200)
        capabilities = response.get_json()["capabilities"]
        self.assertFalse(capabilities["image"])
        self.assertFalse(capabilities["video"])
        self.assertFalse(capabilities["video_with_voice"])
        self.assertNotIn("voice_generation", capabilities)
        self.assertNotIn("key", str(capabilities).lower())
        self.assertNotIn("url", str(capabilities).lower())
        inference_only = MediaProviderRegistry(env={
            "MEDIA_INFERENCE_BASE_URL": "https://private.example",
            "MEDIA_INFERENCE_API_KEY": "not-a-real-key",
        })
        self.assertFalse(inference_only.public_capabilities()["image"])
        self.assertFalse(inference_only.public_capabilities()["video"])
        self.assertFalse(inference_only.public_capabilities()["video_with_voice"])

    def test_generation_requires_login(self):
        response = self.client.post("/api/media/generations", json={"type": "image", "prompt": "x"})
        self.assertEqual(response.status_code, 401)

    def test_public_generation_types_are_accepted_structurally(self):
        for generation_type in ("image", "video", "video_with_voice"):
            parsed = parse_generation_request({"type": generation_type, "prompt": "x"})
            self.assertEqual(parsed.generation_type, generation_type)

    def test_standalone_voice_and_invalid_fields_are_rejected(self):
        self._login(self.user_a)
        standalone_voice = self.client.post("/api/media/generations", json={"type": "voice", "prompt": "x"})
        bad_field = self.client.post("/api/media/generations", json={"type": "image", "prompt": "x", "width": 99})
        misplaced_narration = self.client.post("/api/media/generations", json={
            "type": "image", "prompt": "x", "narration_text": "not applicable",
        })
        stale_field = self.client.post("/api/media/generations", json={
            "type": "video", "prompt": "x", "duration": 5,
        })
        self.assertEqual(standalone_voice.status_code, 400)
        self.assertEqual(standalone_voice.get_json()["error_code"], "unsupported_generation_type")
        self.assertEqual(bad_field.status_code, 400)
        self.assertEqual(bad_field.get_json()["error_code"], "invalid_generation_request")
        self.assertEqual(misplaced_narration.status_code, 400)
        self.assertEqual(stale_field.status_code, 400)

    def test_disabled_provider_accepts_a_terminal_failed_job_without_fake_media(self):
        self._login(self.user_a)
        for generation_type in ("image", "video", "video_with_voice"):
            response = self.client.post("/api/media/generations", json={
                "type": generation_type, "prompt": "sunset",
            })
            self.assertEqual(response.status_code, 202)
            job = response.get_json()["generation"]
            self.assertEqual(job["status"], "failed")
            self.assertEqual(job["error_code"], "media_provider_not_configured")
            self.assertEqual(job["artifacts"], [])

    def test_fake_provider_job_artifact_and_owner_isolation(self):
        app_module.media_generation_service = self._fake_service()
        self._login(self.user_a)
        created = self.client.post("/api/media/generations", json={
            "type": "image", "prompt": "test image", "conversation_id": self.conv_a,
        })
        self.assertEqual(created.status_code, 202)
        job = created.get_json()["generation"]
        self.assertEqual(job["status"], "completed")
        self.assertTrue(job["cancellation_supported"])
        self.assertEqual(len(job["artifacts"]), 1)
        self.assertEqual(job["artifacts"][0]["storage_key"], f"test-only/{job['job_id']}")
        self._login(self.user_b)
        self.assertEqual(self.client.get(f"/api/media/generations/{job['job_id']}").status_code, 403)
        self.assertEqual(self.client.post(f"/api/media/generations/{job['job_id']}/cancel").status_code, 403)

    def test_pending_fake_job_can_be_cancelled_once_by_its_owner(self):
        app_module.media_generation_service = self._fake_service(pending=True)
        self._login(self.user_a)
        created = self.client.post("/api/media/generations", json={
            "type": "video", "prompt": "test video", "duration_seconds": 5,
        })
        self.assertEqual(created.status_code, 202)
        job = created.get_json()["generation"]
        self.assertEqual(job["status"], "processing")
        cancelled = self.client.post(f"/api/media/generations/{job['job_id']}/cancel")
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.get_json()["generation"]["status"], "cancelled")

    def test_video_with_voice_native_audio_path(self):
        app_module.media_generation_service = self._fake_service(video_native_audio=True)
        self._login(self.user_a)
        result = self.client.get("/api/media/capabilities").get_json()["capabilities"]
        self.assertTrue(result["video_with_voice"])
        self.assertEqual(app_module.media_generation_service.registry.plan_for("video_with_voice").kind, "native_audio")

    def test_video_with_voice_composed_pipeline_path(self):
        app_module.media_generation_service = self._fake_service(composed=True)
        self._login(self.user_a)
        result = self.client.get("/api/media/capabilities").get_json()["capabilities"]
        self.assertTrue(result["video_with_voice"])
        self.assertEqual(app_module.media_generation_service.registry.plan_for("video_with_voice").kind, "composed")

    def test_media_generation_does_not_add_legacy_voice_routes_and_realtime_is_explicit(self):
        routes = [rule.rule.lower() for rule in app_module.app.url_map.iter_rules()]
        for unsupported_feature in ("voice-chat", "voice-conversation"):
            self.assertFalse(any(unsupported_feature in route for route in routes))
        self.assertIn("/api/speech/transcriptions", routes)
        self.assertIn("/api/voice/realtime/session", routes)
        self.assertIn("/api/voice/realtime/turn", routes)


if __name__ == "__main__":
    unittest.main()
