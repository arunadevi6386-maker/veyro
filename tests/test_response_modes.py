from pathlib import Path
import unittest
import uuid
from unittest.mock import patch

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import (
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
    load_message_records,
    save_message,
    update_user_preferences,
)
from services.ai import MAX_TOKENS, NORMAL_CHAT_MAX_TOKENS, ProviderUnavailableError
from services.model_router import (
    RESPONSE_MODE_FAST,
    RESPONSE_MODE_NORMAL,
    RESPONSE_MODE_SMART,
    TEXT_FAST,
    TEXT_GENERAL,
    TEXT_REASONING,
    normalize_response_mode,
    resolve_effective_text_mode,
    text_request_class_for_effective_mode,
    text_request_class_for_mode,
)


ROOT = Path(__file__).resolve().parents[1]


class ResponseModePolicyTests(unittest.TestCase):
    def test_only_fast_normal_and_smart_are_valid_and_unknown_values_use_normal(self):
        self.assertEqual(normalize_response_mode("fast"), RESPONSE_MODE_FAST)
        self.assertEqual(normalize_response_mode("NORMAL"), RESPONSE_MODE_NORMAL)
        self.assertEqual(normalize_response_mode(" smart "), RESPONSE_MODE_SMART)
        for invalid in (None, "", "medium", "internet", "reasoning", object()):
            self.assertEqual(normalize_response_mode(invalid), RESPONSE_MODE_NORMAL)

    def test_text_policy_maps_fast_normal_and_smart_to_existing_router_classes(self):
        self.assertEqual(text_request_class_for_mode("fast"), TEXT_FAST)
        self.assertEqual(text_request_class_for_mode("normal"), TEXT_GENERAL)
        self.assertEqual(text_request_class_for_mode("smart"), TEXT_REASONING)
        self.assertEqual(text_request_class_for_mode("unexpected"), TEXT_GENERAL)

    def test_effective_mode_is_authoritative_with_legacy_flag_compatibility(self):
        self.assertEqual(
            resolve_effective_text_mode(
                "fast", response_mode="fast", think_enabled=True,
            ),
            "fast",
        )
        self.assertEqual(
            resolve_effective_text_mode(
                None, response_mode="fast", think_enabled=True,
            ),
            "think",
        )
        self.assertEqual(text_request_class_for_effective_mode("fast"), TEXT_FAST)
        self.assertEqual(text_request_class_for_effective_mode("normal"), TEXT_GENERAL)
        for mode in ("smart", "think", "deep_think", "deep_research"):
            self.assertEqual(text_request_class_for_effective_mode(mode), TEXT_REASONING)


class ResponseModeRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email = f"response-mode-{suffix}@example.com"
        create_user("responsemode", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conversation = create_conversation(self.user["id"], "Response mode")
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = self.user["id"]
            session_data["role"] = "user"
            session_data["conversation_id"] = self.conversation

    def tearDown(self):
        delete_user(self.user["id"])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="Mode response")
    def test_ask_uses_validated_fast_normal_and_smart_policy(self, complete, _limited):
        for mode, request_class in (
            ("fast", TEXT_FAST),
            ("normal", TEXT_GENERAL),
            ("smart", TEXT_REASONING),
        ):
            response = self.client.post("/ask", data={
                "message": f"Message for {mode}",
                "response_mode": mode,
                "effective_mode": mode,
            })
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["response_mode"], mode)
            self.assertEqual(response.get_json()["effective_mode"], mode)
            self.assertEqual(complete.call_args.kwargs["request_class"], request_class)

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="Fast response")
    def test_explicit_fast_current_turn_wins_over_stale_think_flag(self, complete, _limited):
        response = self.client.post("/ask", data={
            "message": "hlo",
            "response_mode": "fast",
            "effective_mode": "fast",
            "think_enabled": "true",
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["effective_mode"], "fast")
        self.assertFalse(response.get_json()["think_enabled"])
        self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_FAST)
        self.assertEqual(complete.call_args.kwargs["max_tokens"], NORMAL_CHAT_MAX_TOKENS)
        self.assertNotIn("Think capability: Enabled", complete.call_args.args[0][0]["content"])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="Regenerated fast response")
    def test_regenerate_preserves_its_intended_fast_policy_with_stale_think_setting(self, complete, _limited):
        save_message(self.conversation, "user", "Original question")
        assistant_id = save_message(self.conversation, "assistant", "Original response")
        update_user_preferences(self.user["id"], {"think_enabled": True})

        response = self.client.post("/regenerate_response", json={
            "conversation_id": self.conversation,
            "assistant_message_id": assistant_id,
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_FAST)

    @patch("app.enforce_limit", return_value=None)
    @patch(
        "app.complete_text",
        side_effect=ProviderUnavailableError("configured", TEXT_REASONING, 503),
    )
    def test_empty_reasoning_route_maps_to_clear_retryable_503(self, _complete, _limited):
        response = self.client.post("/ask", data={
            "message": "Reason about this",
            "response_mode": "smart",
            "effective_mode": "smart",
        })

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json(), {
            "error": "AI service timed out or is unavailable. Please try again.",
            "error_code": "ai_service_unavailable",
            "retryable": True,
        })

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="Normal response")
    def test_missing_or_invalid_mode_safely_uses_normal(self, complete, _limited):
        for payload in ({"message": "No mode"}, {"message": "Bad mode", "response_mode": "medium"}):
            response = self.client.post("/ask", data=payload)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["response_mode"], "normal")
            self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_GENERAL)

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="Budget response")
    def test_fast_and_normal_use_the_latency_bounded_budget_without_changing_smart(self, complete, _limited):
        fast = self.client.post("/ask", data={
            "message": "Fast budget check",
            "response_mode": "fast",
        })
        self.assertEqual(fast.status_code, 200)
        self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_FAST)
        self.assertEqual(complete.call_args.kwargs["max_tokens"], NORMAL_CHAT_MAX_TOKENS)

        normal = self.client.post("/ask", data={
            "message": "Normal budget check",
            "response_mode": "normal",
        })
        self.assertEqual(normal.status_code, 200)
        self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_GENERAL)
        self.assertEqual(complete.call_args.kwargs["max_tokens"], NORMAL_CHAT_MAX_TOKENS)
        self.assertEqual(normal.get_json()["think_enabled"], False)
        self.assertEqual(normal.get_json()["deep_research_enabled"], False)

        smart = self.client.post("/ask", data={
            "message": "Smart budget check",
            "response_mode": "smart",
        })
        self.assertEqual(smart.status_code, 200)
        self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_REASONING)
        self.assertEqual(complete.call_args.kwargs["max_tokens"], MAX_TOKENS)

    @patch("app.enforce_limit", return_value=None)
    @patch("app.ensure_final_user_facing_text", side_effect=lambda text: text)
    @patch("app.complete_text", return_value="Safe normal answer")
    @patch("app.build_deep_research_context")
    def test_normal_is_one_safe_persisted_generation_without_think_or_deep(self, deep_research, complete, safety, _limited):
        response = self.client.post("/ask", data={
            "message": "Explain unit testing briefly",
            "response_mode": "normal",
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(complete.call_count, 1)
        self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_GENERAL)
        self.assertEqual(complete.call_args.kwargs["max_tokens"], NORMAL_CHAT_MAX_TOKENS)
        self.assertNotIn("Think capability: Enabled", complete.call_args.args[0][0]["content"])
        self.assertNotIn("Deep Research capability: Enabled", complete.call_args.args[0][0]["content"])
        deep_research.assert_not_called()
        safety.assert_called_once_with("Safe normal answer")
        self.assertEqual(
            [record["role"] for record in load_message_records(self.conversation)],
            ["user", "assistant"],
        )

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="Smart search response")
    @patch("app.build_search_context", return_value=("Prompt with web context", [{"title": "Source"}]))
    def test_smart_policy_preserves_search_capability_routing(self, search_context, complete, _limited):
        response = self.client.post("/ask", data={
            "message": "Find current information",
            "response_mode": "smart",
        })
        self.assertEqual(response.status_code, 200)
        search_context.assert_called_once()
        self.assertEqual(complete.call_args.kwargs["request_class"], TEXT_REASONING)
        self.assertEqual(complete.call_args.args[0][-1]["content"], "Prompt with web context")


class ResponseModeFrontendTests(unittest.TestCase):
    def test_composer_has_a_collapsed_control_and_one_main_popup_slider(self):
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        control_start = template.index('class="response-mode-control"')
        control_end = template.index('id="visionBtn"')
        control_scope = template[control_start:control_end]
        button_scope = control_scope.split('id="responseModeButton"', 1)[1].split("</button>", 1)[0]
        self.assertIn('id="responseModeLabel">Normal</span>', button_scope)
        self.assertIn('aria-haspopup="menu"', button_scope)
        self.assertIn('id="responseModePopover"', control_scope)
        self.assertNotIn('id="responseModeBar"', template)
        self.assertNotIn('response-mode-item', control_scope)
        self.assertNotIn('data-response-mode="', control_scope)
        self.assertNotIn('responseModeMenu', control_scope)
        self.assertIn('id="responseModeSlider"', control_scope)
        self.assertIn('min="0" max="2" step="1"', control_scope)
        self.assertEqual(control_scope.count('data-response-mode-label="'), 3)
        self.assertIn('id="responseModeOpticalSlider"', control_scope)
        self.assertIn('viewBox="0 0 360 83"', control_scope)
        self.assertEqual(control_scope.count('class="response-mode-dot"'), 3)
        self.assertIn('feDisplacementMap', control_scope)
        self.assertIn('class="response-mode-capabilities"', control_scope)
        self.assertIn('id="thinkToggle"', control_scope)
        self.assertIn('id="deepResearchToggle"', control_scope)
        self.assertNotIn('response-mode-advanced', control_scope)

    def test_popup_slider_persists_closes_reliably_and_has_theme_mobile_contracts(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        response_mode_script = script.split("function closeResponseModePopover", 1)[1].split("function setEditResendMode", 1)[0]
        response_mode_css = css.split(".response-mode-control", 1)[1].split('html[data-theme="dark"] .response-mode-popover', 1)[0]
        self.assertIn('RESPONSE_MODE_STORAGE_KEY = "veyro-response-mode"', script)
        self.assertIn('responseMode = normaliseResponseMode(localStorage.getItem(RESPONSE_MODE_STORAGE_KEY));', script)
        self.assertIn('formData.append("response_mode", snapshot.responseMode);', script)
        self.assertIn('formData.append("effective_mode", snapshot.effectiveMode);', script)
        self.assertIn('responseMode: normaliseResponseMode(selectedResponseMode)', script)
        self.assertIn('effectiveMode: currentEffectiveTextMode()', script)
        self.assertIn('responseModeButton.addEventListener("click"', script)
        self.assertIn('responseModeSlider.addEventListener("input"', script)
        self.assertIn('responseModeSelectIndex(index);', script)
        self.assertIn('requestAnimationFrame(frame)', script)
        self.assertIn('createResponseModeDisplacementTexture', script)
        self.assertIn('feDisplacementMap', (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8"))
        set_mode_scope = script.split("function setResponseMode", 1)[1].split("try {\n    responseMode", 1)[0]
        self.assertIn("effectiveTextModeOverride = responseMode", set_mode_scope)
        self.assertIn('saveUserPreference("think_enabled", false', set_mode_scope)
        self.assertIn('localStorage.setItem(RESPONSE_MODE_STORAGE_KEY, responseMode)', set_mode_scope)
        self.assertIn('document.addEventListener("pointerdown"', response_mode_script)
        self.assertIn('!responseModeControl?.contains(event.target)', response_mode_script)
        self.assertIn('event.key === "Escape"', response_mode_script)
        self.assertIn('closeResponseModePopover();', script.split("async function sendMessage(options = {})", 1)[1][:300])
        self.assertNotIn("positionResponseModePopover", response_mode_script)
        self.assertNotIn("getBoundingClientRect", response_mode_script)
        self.assertNotIn("responseModePopover.style.", response_mode_script)
        self.assertIn("position: absolute;", response_mode_css)
        self.assertIn("right: 0;", response_mode_css)
        self.assertIn("bottom: calc(100% + 8px);", response_mode_css)
        self.assertIn('.response-mode-optical-slider', response_mode_css)
        self.assertIn('.response-mode-lens-rim', response_mode_css)
        self.assertIn('touch-action: none;', response_mode_css)
        self.assertNotIn('linear-gradient(to right, var(--accent-color)', response_mode_css)
        self.assertNotIn('::-webkit-slider-thumb', response_mode_css)
        self.assertIn('html[data-theme="dark"] .response-mode-popover', css)
        self.assertIn('background: #182337;', css)
        self.assertIn('html[data-theme="light"] .response-mode-popover', css)
        self.assertIn('background: #f8fbff;', css)
        glass_scope = css.split('html[data-theme="glass"] .response-mode-popover', 1)[1].split("}", 1)[0]
        self.assertIn("var(--glass-alpha)", glass_scope)
        self.assertIn("backdrop-filter: blur(var(--glass-blur))", glass_scope)
        response_mode_scope = css.split("COMPOSER RESPONSE MODES", 1)[1].split("FINAL ICON, MODE PILL + RECENT CHAT POLISH", 1)[0]
        mobile_scope = response_mode_scope.rsplit("@media (max-width: 768px)", 1)[1]
        self.assertIn("width: min(360px, calc(100vw - 24px));", mobile_scope)
        self.assertIn("max-width: calc(100vw - 24px);", mobile_scope)
        self.assertIn(".response-mode-optical-slider", mobile_scope)

    def test_visible_response_mode_pill_scales_without_resizing_the_composer_hit_area(self):
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        polish_scope = css.split("FINAL ICON, MODE PILL + RECENT CHAT POLISH", 1)[1]
        self.assertIn("font-size: calc(13px * var(--veyro-text-scale)) !important;", polish_scope)
        self.assertIn("font-size: calc(10px * var(--veyro-icon-scale)) !important;", polish_scope)
        self.assertIn(".response-mode-button::before", polish_scope)
        self.assertIn('html[data-icon-size="small"] .response-mode-button::before { inset: 3px 4px; }', polish_scope)
        self.assertIn('html[data-icon-size="large"] .response-mode-button::before { inset: -1px -2px; }', polish_scope)
        self.assertIn("pointer-events: none;", polish_scope)
        self.assertIn("border-color: transparent !important;", polish_scope)
        self.assertNotIn("height:", polish_scope.split(".response-mode-button {", 1)[1].split("}", 1)[0])


if __name__ == "__main__":
    unittest.main()
