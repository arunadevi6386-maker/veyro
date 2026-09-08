from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class MediaGenerationFrontendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        cls.script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

    def test_attachment_menu_exposes_only_the_three_public_media_actions(self):
        for action_id in ("generateImage", "generateVideo", "generateVideoWithVoice"):
            self.assertIn(f'id="{action_id}"', self.html)
        self.assertIn('data-media-mode="image"', self.html)
        self.assertIn('data-media-mode="video"', self.html)
        self.assertIn('data-media-mode="video_with_voice"', self.html)
        self.assertNotIn("Generate voice", self.html)
        self.assertNotIn('data-media-mode="voice"', self.html)

    def test_generate_image_has_a_distinct_image_and_sparkle_icon(self):
        image_action = self.html.split('id="generateImage"', 1)[1].split("</button>", 1)[0]
        upload_action = self.html.split('id="attachImage"', 1)[1].split("</button>", 1)[0]
        self.assertIn('class="media-generate-image-icon"', image_action)
        self.assertIn("fa-image", image_action)
        self.assertIn("fa-sparkles", image_action)
        self.assertNotIn("fa-wand-magic-sparkles", image_action)
        self.assertNotIn('media-generate-image-icon', upload_action)
        self.assertIn(".media-generate-image-icon", self.css)

    def test_panel_has_accessible_neutral_video_narration_fields(self):
        self.assertIn('id="mediaGenerationPanel"', self.html)
        self.assertIn('role="dialog"', self.html)
        self.assertIn('aria-modal="true"', self.html)
        for field in ("mediaNarrationText", "mediaNarrationLanguage", "mediaNarrationProfile", "useMyScript"):
            self.assertIn(f'id="{field}"', self.html)
        self.assertNotIn("Talk to Veyro", self.html)
        panel = self.html.split('id="mediaGenerationPanel"', 1)[1].split('id="imageLightbox"', 1)[0]
        self.assertNotIn("Voice chat", panel)

    def test_mic_is_speech_to_text_only_not_voice_chat(self):
        microphone = self.html.split('id="micBtn"', 1)[1].split("</button>", 1)[0]
        self.assertNotIn("disabled", microphone)
        self.assertIn('data-composer-quick-action-source="speech"', microphone)
        self.assertIn('data-speech-state="idle"', microphone)
        self.assertIn('title="Start voice input"', microphone)
        self.assertIn('aria-label="Start voice input"', microphone)
        self.assertNotIn("voiceMode", self.script)

    def test_frontend_uses_only_neutral_media_endpoints_and_safe_rendering(self):
        for endpoint in (
            "/api/media/capabilities",
            "/api/media/generations",
            "/api/media/generations/${encodeURIComponent(jobId)}",
        ):
            self.assertIn(endpoint, self.script)
        self.assertIn("narration_text", self.script)
        self.assertIn("duration_seconds", self.script)
        self.assertIn("if (seedValue) payload.seed", self.script)
        self.assertIn("textContent", self.script)
        self.assertNotIn("MEDIA_INFERENCE_BASE_URL", self.script)
        self.assertNotIn("MEDIA_INFERENCE_API_KEY", self.script)
        self.assertNotIn("media_provider_not_configured\"", self.html)

    def test_disabled_state_polling_and_cancel_behavior_are_user_friendly(self):
        self.assertIn("Media generation is not available yet.", self.script)
        self.assertIn("MEDIA_POLL_INTERVAL_MS = 6000", self.script)
        self.assertIn("cancellation_supported === true", self.script)
        self.assertIn("stopMediaGenerationPolling", self.script)
        self.assertIn("MutationObserver", self.script)
        self.assertIn("Cancellation is not available for this request.", self.script)

    def test_existing_attachment_menu_and_normal_chat_paths_remain(self):
        for attachment_id in ("attachImage", "attachDocument", "attachCamera"):
            self.assertIn(f'id="{attachment_id}"', self.html)
        self.assertIn('fetch("/ask"', self.script)
        self.assertIn(".media-generation-panel", self.css)
        self.assertIn("@media (max-width: 768px)", self.css)

    def test_generation_uses_the_main_composer_without_a_second_prompt(self):
        self.assertIn('id="message"', self.html)
        self.assertIn('id="mediaComposerMode"', self.html)
        self.assertNotIn('id="mediaPrompt"', self.html)
        self.assertIn("function enterMediaComposerMode(mode)", self.script)
        self.assertIn("function submitComposerMediaGeneration()", self.script)
        self.assertIn("await submitComposerMediaGeneration();", self.script)
        self.assertIn("clearSelectedContext();", self.script)
        self.assertIn("resetComposerMediaMode();", self.script)
        self.assertIn('addMessage("You", payload.prompt, "user", { mediaMode: submittedMode })', self.script)

    def test_accepted_media_request_resets_only_transient_composer_state(self):
        submit_scope = self.script.split("async function submitComposerMediaGeneration()", 1)[1]
        submit_scope = submit_scope.split("if (mediaGenerationForm)", 1)[0]
        reset_scope = self.script.split("function resetComposerAfterAcceptedMediaSend()", 1)[1]
        reset_scope = reset_scope.split("function enterMediaComposerMode", 1)[0]

        self.assertIn("if (!payload)", submit_scope)
        self.assertIn("Attachments cannot be included with media generation.", submit_scope)
        self.assertIn("resetComposerAfterAcceptedMediaSend();", submit_scope)
        self.assertLess(
            submit_scope.index('addMessage("You", payload.prompt, "user", { mediaMode: submittedMode })'),
            submit_scope.index("resetComposerAfterAcceptedMediaSend();"),
        )
        self.assertIn("resetComposerAfterAcceptedSend();", reset_scope)
        self.assertIn("resetComposerMediaMode();", reset_scope)
        self.assertIn('setMediaGenerationStatus("");', reset_scope)
        self.assertIn('showAttachmentError("");', reset_scope)

    def test_mobile_drawer_rounds_only_its_exposed_right_edge(self):
        self.assertIn("html[data-theme] .sidebar.mobile-open", self.css)
        self.assertIn("border-radius: 0 18px 18px 0", self.css)


if __name__ == "__main__":
    unittest.main()
