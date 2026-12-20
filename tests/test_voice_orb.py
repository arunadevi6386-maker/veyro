from hashlib import sha256
from pathlib import Path
import unittest

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "assets" / "voice-orb"
PUBLIC_ROOT = ROOT / "static" / "voice" / "orb"
ASSETS = {
    "idle": "veyro_idle_professional_v2.gif",
    "listening": "veyro_listening_professional_v2.gif",
    "thinking": "veyro_thinking_professional_v2.gif",
    "speaking": "veyro_speaking_professional_v2.gif",
}
APPROVED_SHA256 = {
    "idle": "02212f3550084f1cd7bc8b65bbe9af69fc86d0317a1f48d88cceffd76f90d909",
    "listening": "fe01b28c7b1cd182160cda280ed8d97fcf26cf09f45294de8ae660188ac1a4c6",
    "thinking": "575d1d4830cf9e9c8b3f0f3af2f241cdcecf6836ff8e0fe227cf1059dcba5409",
    "speaking": "0edf33a33251775fd9fbeda91ca8412a8dbe0fcde90e7878b8742c34fa652cb1",
}


class VoiceOrbAssetTests(unittest.TestCase):
    def test_approved_source_and_public_gifs_exist_and_match_byte_for_byte(self):
        for visual, source_name in ASSETS.items():
            with self.subTest(visual=visual):
                source = SOURCE_ROOT / source_name
                public = PUBLIC_ROOT / f"{visual}.gif"
                self.assertTrue(source.is_file(), source)
                self.assertTrue(public.is_file(), public)
                source_bytes = source.read_bytes()
                public_bytes = public.read_bytes()
                self.assertTrue(source_bytes.startswith((b"GIF87a", b"GIF89a")))
                self.assertEqual(int.from_bytes(source_bytes[6:8], "little"), 600)
                self.assertEqual(int.from_bytes(source_bytes[8:10], "little"), 750)
                self.assertEqual(public_bytes, source_bytes)
                self.assertEqual(sha256(public_bytes).digest(), sha256(source_bytes).digest())
                self.assertEqual(sha256(source_bytes).hexdigest(), APPROVED_SHA256[visual])

    def test_derived_orb_only_apng_assets_preserve_animation_and_clean_transparency(self):
        for visual in ASSETS:
            with self.subTest(visual=visual):
                derived = PUBLIC_ROOT / f"{visual}.png"
                self.assertTrue(derived.is_file(), derived)
                with Image.open(derived) as animation:
                    self.assertEqual(animation.size, (360, 360))
                    self.assertEqual(animation.n_frames, 28)
                    self.assertEqual(animation.info.get("loop"), 0)
                    self.assertEqual(animation.info.get("duration"), 60.0)
                    for frame_index in range(animation.n_frames):
                        animation.seek(frame_index)
                        rgba = animation.convert("RGBA")
                        alpha = rgba.getchannel("A")
                        self.assertEqual(rgba.getpixel((0, 0))[3], 0)
                        for y in range(0, rgba.height, 4):
                            for x in range(0, rgba.width, 4):
                                radius = ((x - 180) ** 2 + (y - 180) ** 2) ** 0.5
                                if radius > 155:
                                    self.assertEqual(alpha.getpixel((x, y)), 0)
                                elif radius > 140 and alpha.getpixel((x, y)) > 16:
                                    self.assertGreaterEqual(max(rgba.getpixel((x, y))[:3]), 120)
                    animation.seek(0)
                    rgba = animation.convert("RGBA")
                    alpha = rgba.getchannel("A")
                    for y in range(rgba.height):
                        for x in range(rgba.width):
                            radius = ((x - 180) ** 2 + (y - 180) ** 2) ** 0.5
                            if radius > 155:
                                self.assertEqual(alpha.getpixel((x, y)), 0)
                            elif radius > 140 and alpha.getpixel((x, y)) > 16:
                                self.assertGreaterEqual(max(rgba.getpixel((x, y))[:3]), 120)


class VoiceOrbIntegrationContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        cls.mode = (ROOT / "static" / "voice_mode.js").read_text(encoding="utf-8")
        cls.controller = (ROOT / "static" / "voice_session_controller.js").read_text(encoding="utf-8")
        cls.realtime = (ROOT / "static" / "realtime_voice.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "voice_mode.css").read_text(encoding="utf-8")
        cls.renderer = (ROOT / "static" / "veyro_voice_orb.js").read_text(encoding="utf-8")
        cls.renderer_css = (ROOT / "static" / "veyro_voice_orb.css").read_text(encoding="utf-8")
        cls.monochrome = (ROOT / "static" / "monochrome_theme.css").read_text(encoding="utf-8")
        cls.appearance = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        cls.appearance_preferences = (ROOT / "static" / "appearance.js").read_text(encoding="utf-8")

    def test_template_has_one_renderer_host_without_demo_or_duplicate_microphone(self):
        self.assertEqual(self.template.count('id="voiceModeOrb"'), 1)
        self.assertNotIn('id="voiceModeOrbImage"', self.template)
        self.assertEqual(self.template.count('class="veyro-voice-orb"'), 1)
        self.assertIn("veyro_voice_orb.css", self.template)
        self.assertIn("veyro_voice_orb.js", self.template)
        self.assertNotIn("getUserMedia", self.renderer)
        self.assertNotIn("MediaRecorder", self.renderer)
        for legacy_layer in (
            "veyro-voice-orb-halo",
            "veyro-voice-orb-ring",
            "veyro-voice-plasma",
            "veyro-voice-core",
            "veyro-voice-bars",
        ):
            self.assertNotIn(legacy_layer, self.template)

    def test_native_state_labels_are_real_text_outside_the_animation(self):
        voice_content = self.template.split('<div class="voice-mode-content">', 1)[1].split(
            '<section class="voice-mode-transcript"', 1
        )[0]
        self.assertIn('id="voiceModeActionLabel"', voice_content)
        self.assertIn('id="voiceModeStatus"', voice_content)
        self.assertLess(voice_content.index('id="voiceModeOrb"'), voice_content.index('id="voiceModeActionLabel"'))
        self.assertLess(voice_content.index('id="voiceModeStatus"'), voice_content.index('id="voiceModeRecord"'))
        self.assertIn(".voice-mode-identity p {", self.css)
        self.assertIn(".voice-mode-action-label {", self.css)
        self.assertNotIn('data-voice-orb-external-status="true"]) .voice-mode-status', self.css)
        for copy in (
            '[STATE.READY]: ["Veyro", "Ready when you are"]',
            '[STATE.LISTENING]: ["Listening…", "Speak now"]',
            '[STATE.AI_THINKING]: ["Thinking…", "Just a moment"]',
            '[STATE.SPEAKING]: ["Veyro is speaking", "Tap to interrupt"]',
        ):
            self.assertIn(copy, self.mode)
        self.assertIn("actionLabel.textContent = copy[0]", self.mode)
        self.assertIn("status.textContent = hasUniqueStatus && options.status ? options.status : copy[1]", self.mode)

    def test_renderer_uses_one_local_texture_and_has_no_demo_state_timers(self):
        self.assertEqual(self.mode.count('/static/voice/orb/idle.png?v=orb-liquid-v1'), 1)
        self.assertIn('textureImage.src = options.textureUrl', self.renderer)
        self.assertIn('powerPreference: "low-power"', self.renderer)
        self.assertNotIn("setInterval", self.renderer)
        self.assertNotIn("connectInputStream", self.renderer)

    def test_controller_states_map_to_the_approved_visuals(self):
        expected = {
            "idle": "idle",
            "connecting": "idle",
            "listening": "listening",
            "user_speaking": "listening",
            "processing": "thinking",
            "ai_speaking": "speaking",
            "interrupting": "listening",
            "reconnecting": "thinking",
            "error": "error",
            "closed": "idle",
        }
        mapping = self.mode.split("const VOICE_ORB_STATE_MAP", 1)[1].split("});", 1)[0]
        for state, visual in expected.items():
            self.assertIn(f'{state}: "{visual}"', mapping)

    def test_same_visual_returns_before_notifying_renderer(self):
        setter = self.mode.split("function setVoiceOrbState(sessionState)", 1)[1].split(
            "document.addEventListener", 1
        )[0]
        self.assertLess(
            setter.index("if (nextVisual === currentVoiceOrbVisual) return false;"),
            setter.index("voiceOrbRenderer?.setState(nextVisual);"),
        )

    def test_controller_is_the_single_state_source_for_the_orb(self):
        self.assertIn('new CustomEvent("veyro:voice-session-statechange"', self.controller)
        self.assertIn(
            'document.addEventListener("veyro:voice-session-statechange"',
            self.mode,
        )
        self.assertNotIn("class VoiceOrb", self.mode)
        self.assertIn("window.VeyroVoiceOrb.create", self.mode.replace("?.", "."))

    def test_interruption_publishes_listening_visual_before_followup_work(self):
        interrupt = self.mode.split("function interruptForUserSpeech", 1)[1].split(
            "async function speechServiceError", 1
        )[0]
        self.assertLess(interrupt.index("sessionController?.interrupt();"), interrupt.index("abortOwnedAsk"))
        self.assertIn('interrupting: "listening"', self.mode)
        self.assertIn('detail.type === "interrupted"', self.mode)

    def test_close_resets_through_the_existing_session_lifecycle(self):
        close = self.mode.split("function close()", 1)[1].split("function showError", 1)[0]
        self.assertIn("sessionController?.close();", close)
        self.assertIn('closed: "idle"', self.mode)
        self.assertIn("overlay.hidden = !expanded", self.mode)

    def test_realtime_and_fallback_share_the_same_orb_subscription(self):
        self.assertIn('detail.type === "playing"', self.mode)
        self.assertIn("setState(STATE.SPEAKING", self.mode)
        self.assertIn('document.addEventListener("veyro:voice-session-fallback"', self.mode)
        self.assertIn("sessionController.handleTransportFailure()", self.mode)
        self.assertNotIn("voiceModeOrb", self.realtime)

    def test_real_standard_and_realtime_levels_feed_the_renderer(self):
        self.assertIn('document.addEventListener("veyro:speech-level", handleSpeechLevel)', self.mode)
        self.assertIn("voiceOrbRenderer?.setInputLevel(normalizeOrbLevel(orbRms))", self.mode)
        self.assertIn('new CustomEvent("veyro:voice-input-level"', self.realtime)
        self.assertIn('source: "realtime-webrtc-microphone"', self.realtime)
        self.assertIn('document.addEventListener("veyro:voice-input-level"', self.mode)
        self.assertIn("voiceOrbRenderer?.setInputLevel(level)", self.mode)
        self.assertIn('new CustomEvent("veyro:voice-output-level"', self.realtime)
        self.assertIn('source: "realtime-webrtc"', self.realtime)
        self.assertIn("voiceOrbRenderer?.setOutputLevel(level)", self.mode)
        self.assertNotIn("Math.sin(time * 7", self.renderer)

    def test_authoritative_appearance_tokens_update_live_for_every_theme(self):
        self.assertIn('computed.getPropertyValue("--accent-color")', self.renderer)
        self.assertIn('renderer.style.setProperty("--vy-orb-accent", parsedAccent ? rawAccent : "#4f8cff")', self.renderer)
        self.assertIn('global.addEventListener("veyro:appearance-changed"', self.renderer)
        self.assertIn('attributeFilter: ["data-theme", "data-theme-preference", "style"]', self.renderer)
        self.assertIn('["system", "dark", "light", "glass", "monochrome"]', self.appearance_preferences)
        self.assertIn('window.dispatchEvent(new CustomEvent("veyro:appearance-changed"', self.appearance)
        self.assertNotIn("localStorage", self.renderer)

    def test_css_preserves_aspect_ratio_and_mobile_width(self):
        self.assertIn("aspect-ratio: 1", self.css)
        self.assertIn("width: min(100%, 260px)", self.css)
        self.assertIn("width: min(58vw, 240px)", self.css)
        self.assertIn("width: 100%", self.renderer_css)
        self.assertIn("height: 100%", self.renderer_css)
        self.assertIn("overflow-y: auto", self.css)
        self.assertIn("@media (max-height: 699px)", self.css)
        premium = self.css.split("/* Premium native Voice presentation.", 1)[1]
        desktop = premium.split("@media (max-width: 560px)", 1)[0]
        self.assertIn("overflow: visible", desktop)
        self.assertNotIn("overflow-y: auto", desktop)

    def test_panel_is_compact_and_default_desktop_does_not_scroll(self):
        premium = self.css.split("/* Premium native Voice presentation.", 1)[1]
        desktop = premium.split("@media (max-width: 560px)", 1)[0]
        self.assertIn("width: min(470px, 100%)", desktop)
        self.assertIn("max-height: none", desktop)
        self.assertIn("padding: 24px 34px 30px", desktop)
        self.assertIn(".voice-mode-transcript {\n    display: none", desktop)
        self.assertNotIn("780px", desktop)

    def test_primary_control_is_compact_and_uses_theme_surfaces(self):
        premium = self.css.split("/* Premium native Voice presentation.", 1)[1]
        self.assertIn("width: 62px", premium)
        self.assertIn("height: 62px", premium)
        self.assertIn("width: 58px", premium)
        self.assertNotIn("#eb6371", premium)
        self.assertIn(".voice-mode-mute > span", premium)

    def test_no_external_side_meter_markup_or_active_visualizer_layers(self):
        self.assertNotIn("veyro-voice-bars", self.template)
        self.assertNotIn("veyro-voice-plasma", self.template)
        self.assertNotIn("veyro-voice-orb-ring", self.template)

    def test_reduced_motion_renders_a_static_frame_and_cleanup_is_complete(self):
        self.assertIn('reducedMotion?.matches ? 0 : 1', self.renderer)
        self.assertIn('if (!reducedMotion?.matches) animationFrame', self.renderer)
        self.assertIn("resizeObserver?.disconnect()", self.renderer)
        self.assertIn("intersectionObserver?.disconnect()", self.renderer)
        self.assertIn("appearanceObserver?.disconnect()", self.renderer)
        self.assertIn("stopMicrophoneEnergyMonitor();", self.realtime)
        self.assertIn('voiceOrbRenderer?.setActive(false)', self.mode)
        self.assertIn('voiceOrbRenderer?.destroy()', self.mode)

    def test_renderer_caps_gpu_work_by_state_and_reports_one_pending_loop(self):
        self.assertIn('if (mobile) return 1000 / 30', self.renderer)
        self.assertIn('state === "listening" || state === "speaking"', self.renderer)
        self.assertIn('return 1000 / 20', self.renderer)
        self.assertIn('if (!animationFrame && !destroyed && active && documentVisible && intersecting)', self.renderer)
        self.assertIn('framePending: animationFrame !== 0', self.renderer)

    def test_monochrome_filter_is_strictly_theme_scoped(self):
        self.assertIn(
            'html[data-theme="monochrome"] .vy-voice-orb-renderer canvas',
            self.renderer_css,
        )
        normal_canvas_rule = self.renderer_css.split(".vy-voice-orb-renderer canvas {", 1)[1].split("}", 1)[0]
        self.assertNotIn("grayscale(", normal_canvas_rule)
        self.assertNotIn("saturate(0)", normal_canvas_rule)

    def test_only_voice_asset_versions_were_bumped_for_this_component(self):
        self.assertIn("voice-mode-v6", self.template)
        self.assertIn("voice-session-v4", self.template)
        self.assertIn("voice-mode-v17", self.template)
        self.assertIn("orb='orb-liquid-v1'", self.template)


if __name__ == "__main__":
    unittest.main()
