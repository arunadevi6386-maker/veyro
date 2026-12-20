import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PANEL_JS = (ROOT / "static" / "voice_latency_panel.js").read_text(encoding="utf-8")
PANEL_CSS = (ROOT / "static" / "voice_latency_panel.css").read_text(encoding="utf-8")
INDEX_TEMPLATE = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
CONTROLLER = (ROOT / "static" / "voice_session_controller.js").read_text(encoding="utf-8")


class VoiceLatencyPanelTests(unittest.TestCase):
    def test_panel_is_gated_to_local_benchmark_or_explicit_voice_debug(self):
        self.assertIn('const LOCAL_BENCHMARK_ORIGIN = "http://127.0.0.1:5001"', PANEL_JS)
        self.assertIn('get("voice_debug") === "1"', PANEL_JS)
        self.assertIn("if (!voiceDebug && !localBenchmark) return;", PANEL_JS)

    def test_engine_panel_exposes_actual_output_without_transcript_content(self):
        self.assertIn("window.VeyroVoiceDiagnostics?.engine?.()", PANEL_JS)
        for label in (
            "Active speech engine", "Exact TTS model", "Voice profile / provider voice",
            "Fallback reason", "Time to first audio", "Audible chunks", "Provider switch",
            "Windows/Browser fallback is audible — not neural",
        ):
            self.assertIn(label, PANEL_JS)
        self.assertIn('data-engine="none"', PANEL_JS)
        self.assertIn('[data-engine="browser"]', PANEL_CSS)

    def test_panel_reuses_bounded_diagnostics_api(self):
        self.assertIn("window.VeyroVoiceSession?.diagnostics", PANEL_JS)
        self.assertIn("api.recent", PANEL_JS)
        self.assertIn("diagnosticsApi()?.clear?.()", PANEL_JS)
        self.assertIn("diagnosticsApi()?.events?.()", PANEL_JS)
        self.assertIn("diagnosticsApi()?.compare?.()", PANEL_JS)
        controller_trace = CONTROLLER.split("function trace(event, detail = {})", 1)[1].split(
            "function createSessionId", 1
        )[0]
        self.assertIn("recordDiagnosticEvent", controller_trace)
        self.assertIn('detail.mode === "realtime"', controller_trace)
        self.assertIn("detail.reason", controller_trace)

    def test_required_controls_and_measurement_counts_are_present(self):
        for label in (
            "View Voice Latency Reports",
            "Copy Reports as JSON",
            "Clear Reports",
            "recorded voice turns",
            "available latency measurements",
        ):
            self.assertIn(label, PANEL_JS)
        self.assertIn('viewButton.addEventListener("click"', PANEL_JS)
        self.assertIn('copyButton.addEventListener("click"', PANEL_JS)
        self.assertIn('clearButton.addEventListener("click"', PANEL_JS)

    def test_panel_whitelists_latency_data_without_conversation_content(self):
        for key in (
            "totalFirstPlaybackMs",
            "vadDelayMs",
            "sttDelayMs",
            "llmTtftMs",
            "ttsDelayMs",
            "playbackStartupMs",
        ):
            self.assertIn(key, PANEL_JS)
        for forbidden in ("transcriptEvents", "audioBuffers", "API_KEY", "microphone recording"):
            self.assertNotIn(forbidden, PANEL_JS)
        self.assertNotIn("correlationId", PANEL_JS)
        for classification in ("actual", "proxy", "estimated", "missing"):
            self.assertIn(classification, PANEL_JS)

    def test_panel_uses_existing_theme_surface_tokens(self):
        for token in (
            "--surface-text",
            "--surface-bg",
            "--surface-control",
            "--surface-border",
            "--accent-color",
        ):
            self.assertIn(token, PANEL_CSS)

    def test_panel_loads_after_diagnostics_controller(self):
        controller = INDEX_TEMPLATE.index("voice_session_controller.js")
        panel = INDEX_TEMPLATE.index("voice_latency_panel.js")
        self.assertLess(controller, panel)
        self.assertIn("voice_latency_panel.css", INDEX_TEMPLATE)


if __name__ == "__main__":
    unittest.main()
