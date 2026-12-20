"""Contracts for centralized mobile keyboard and composer transitions."""

import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class MobileKeyboardStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        cls.template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")

    def test_one_state_machine_owns_closed_opening_open_and_dismissing(self):
        for state in ("CLOSED", "OPENING", "OPEN", "DISMISSING"):
            self.assertIn(f'{state}: "{state.lower()}"', self.script)
        self.assertIn("function setMobileKeyboardState(nextState)", self.script)
        self.assertIn("document.documentElement.dataset.mobileKeyboardState", self.script)
        self.assertIn("function beginMobileKeyboardDismissal", self.script)

    def test_focus_enters_opening_without_forcing_document_or_chat_scroll(self):
        focus_scope = self.script.split('input.addEventListener("focus", function () {', 1)[1].split('input.addEventListener("blur"', 1)[0]
        viewport_scope = self.script.split("function syncMobileViewportHeight(sample = null)", 1)[1].split("if (window.visualViewport)", 1)[0]
        self.assertIn("MOBILE_KEYBOARD_STATE.OPENING", focus_scope)
        self.assertIn('scheduleMobileViewportSync("FOCUS");', focus_scope)
        self.assertIn("syncMobileKeyboardStateFromViewport(currentSample, inset, stableSize)", viewport_scope)
        self.assertIn("visibleFrameHeightChanged", viewport_scope)
        self.assertNotIn("window.scrollTo", viewport_scope)
        self.assertNotIn("chat.scrollTop", viewport_scope)
        self.assertIn("setMobileKeyboardState(MOBILE_KEYBOARD_STATE.OPEN)", self.script)

    def test_visual_viewport_owns_a_nested_frame_while_the_app_root_stays_stable(self):
        helper = self.script.split("function getMobileVisibleViewportGeometry", 1)[1].split("function beginMobileKeyboardDismissal", 1)[0]
        frame_css = self.css.split("MOBILE VISUAL-VIEWPORT VISIBLE FRAME", 1)[1].split("SIDEBAR TOGGLE INTERACTION STATES", 1)[0]
        self.assertIn("viewport.offsetTop", helper)
        self.assertIn("viewport.offsetLeft", helper)
        self.assertIn("viewport.height", helper)
        self.assertIn("viewport.width", helper)
        self.assertIn('"--veyro-vv-top": geometry.top', helper)
        self.assertIn('"--veyro-vv-left": geometry.left', helper)
        self.assertIn('"--veyro-vv-height": geometry.height', helper)
        self.assertIn('"--veyro-vv-width": geometry.width', helper)
        self.assertIn("root.style.setProperty(property, cssValue)", helper)
        self.assertIn('class="mobile-visible-frame"', self.template)
        self.assertIn("html.veyro-visible-frame .app", frame_css)
        self.assertIn("position: relative !important", frame_css)
        app_scope = frame_css.split("html.veyro-visible-frame .app", 1)[1].split("html.veyro-visible-frame .main", 1)[0]
        self.assertNotIn("position: fixed !important", app_scope)
        self.assertNotIn("--veyro-vv", app_scope)
        self.assertIn("html.veyro-visible-frame .mobile-visible-frame", frame_css)
        self.assertIn("top: var(--veyro-vv-top, 0px) !important", frame_css)
        self.assertIn("height: var(--veyro-vv-height, 100vh) !important", frame_css)
        self.assertIn("html.veyro-visible-frame #chat", frame_css)
        self.assertIn("html.veyro-visible-frame .composer-region", frame_css)

    def test_visual_viewport_mode_removes_full_keyboard_translation_without_removing_fallback(self):
        viewport_scope = self.script.split("function syncMobileViewportHeight(sample = null)", 1)[1].split("if (window.visualViewport)", 1)[0]
        frame_css = self.css.split("MOBILE VISUAL-VIEWPORT VISIBLE FRAME", 1)[1].split("SIDEBAR TOGGLE INTERACTION STATES", 1)[0]
        self.assertIn("The frame height is the only keyboard geometry", viewport_scope)
        self.assertNotIn('classList.toggle("keyboard-open"', viewport_scope)
        self.assertIn("html.veyro-visible-frame .composer-region,", frame_css)
        self.assertIn("transform: none !important", frame_css)
        self.assertIn("margin-bottom: 0 !important", frame_css)
        self.assertIn("transform: translateY(calc(-1 * var(--keyboard-offset, 0px)))", self.css)
        self.assertNotIn("window.scrollTo(0, 0)", self.script)

    def test_nonzero_safari_origin_and_zero_android_origin_share_the_same_geometry_path(self):
        geometry = self.script.split("function getMobileVisibleViewportGeometry", 1)[1].split("function syncMobileVisibleFrame", 1)[0]
        inset = self.script.split("function getKeyboardInset", 1)[1].split("function mobileViewportSampleMatchesClosedHeight", 1)[0]
        decision = self.script.split("function mobileViewportSampleDecision(sample)", 1)[1].split("function scheduleMobileViewportStateStability", 1)[0]
        self.assertIn("top: Number.isFinite(offsetTop) ? offsetTop : 0", geometry)
        self.assertIn("height: Number(viewport.height)", geometry)
        self.assertIn("normalizedHeight: Number(viewport.height) * scale", geometry)
        self.assertIn("getNormalizedMobileVisualViewportHeight(viewport)", inset)
        self.assertNotIn("offsetTop", inset)
        self.assertNotIn("effectiveBottom", decision)
        self.assertIn("sample.normalizedHeight", decision)
        self.assertNotIn("navigator.userAgent", geometry)
        self.assertIn("mobileClosedViewportHeight", self.script)

    def test_reopen_and_orientation_clear_stale_shell_values(self):
        reset = self.script.split("function resetMobileVisibleFrame()", 1)[1].split("function getMobileVisibleViewportGeometry", 1)[0]
        orientation = self.script.rsplit('window.addEventListener(\n    "orientationchange",', 1)[1].split(");\n\nif (input)", 1)[0]
        self.assertIn('"--veyro-vv-top",', reset)
        self.assertIn('"--veyro-vv-height",', reset)
        self.assertIn("root.style.removeProperty(property)", reset)
        self.assertIn("mobileClosedViewportHeight = 0", orientation)
        self.assertIn('scheduleMobileViewportSync("ORIENTATION")', orientation)

    def test_native_done_blur_uses_the_same_dismissal_path(self):
        blur_scope = self.script.split('input.addEventListener("blur", function () {', 1)[1][:600]
        self.assertIn("!pendingMobileKeyboardControl", blur_scope)
        self.assertIn("beginMobileKeyboardDismissal({ blurComposer: false });", blur_scope)

    def test_controls_complete_before_dismissal_and_keep_click_semantics(self):
        activation = self.script.split("function rememberMobileKeyboardControlActivation", 1)[1].split("document.addEventListener(\"pointerdown\"", 1)[0]
        completion = self.script.split("function completeMobileKeyboardControlActivation", 1)[1].split("document.addEventListener(\"pointerdown\"", 1)[0]
        self.assertIn("MOBILE_KEYBOARD_DISMISS_CONTROL_SELECTOR", self.script)
        self.assertIn("pendingMobileKeyboardControl = control", activation)
        self.assertIn("queueMicrotask", completion)
        self.assertIn("beginMobileKeyboardDismissal({ blurComposer: false })", completion)
        self.assertIn('document.addEventListener("click", completeMobileKeyboardControlActivation, true)', self.script)

    def test_named_controls_and_message_actions_are_covered_without_a_global_button_hack(self):
        selector_scope = self.script.split("const MOBILE_KEYBOARD_DISMISS_CONTROL_SELECTOR", 1)[1].split("].join", 1)[0]
        for selector in (
            "#responseModeButton", "#attachBtn", "#pluginBtn", "#themeToggle",
            "#appearanceBtn", ".assistant-response-actions button",
            ".message-action-button", ".message-action-menu-item",
            "[data-feedback-rating]",
        ):
            self.assertIn(selector, selector_scope)
        self.assertNotIn('"button"', selector_scope)

    def test_empty_chat_and_sidebar_dismiss_without_intercepting_messages_or_native_selection(self):
        exclusion = self.script.split("function isNonInteractiveMobileKeyboardDismissTarget", 1)[1].split("function rememberMobileKeyboardControlActivation", 1)[0]
        self.assertIn(".message, .message-action-menu", exclusion)
        self.assertIn("button, a, input, textarea", exclusion)
        self.assertIn("chat.addEventListener(\"pointerdown\"", self.script)
        self.assertIn("sidebar.addEventListener(\"pointerdown\"", self.script)
        self.assertIn("{ passive: true }", self.script)

    def test_viewport_sync_remains_coalesced_optional_and_safe_area_aware(self):
        scheduler = self.script.split('function scheduleMobileViewportSync(eventName = "SYNC")', 1)[1].split("function beginSendButtonKeyboardDismissal", 1)[0]
        listeners = self.script.split("if (window.visualViewport)", 1)[1].split("window.addEventListener(\n    \"resize\"", 1)[0]
        self.assertIn("mobileViewportSyncFrame !== null", scheduler)
        self.assertIn("window.requestAnimationFrame", scheduler)
        self.assertIn("window.cancelAnimationFrame", self.script)
        self.assertIn("if (window.visualViewport)", self.script)
        self.assertEqual(listeners.count('scheduleMobileViewportSync("VV_RESIZE");'), 1)
        self.assertEqual(listeners.count('scheduleMobileViewportSync("VV_SCROLL");'), 1)
        self.assertIn("scheduleMobileVisibleFrameWrite(pendingMobileViewportSample);", scheduler)
        self.assertIn("function scheduleMobileVisibleFrameWrite(sample)", self.script)
        self.assertIn("mobileVisibleFrameWriteRaf", self.script)
        self.assertIn("env(safe-area-inset-bottom)", self.css)
        self.assertIn("var(--keyboard-offset, 0px)", self.css)

    def test_viewport_geometry_reads_precede_one_atomic_deduplicated_write_phase(self):
        viewport_scope = self.script.split("function syncMobileViewportHeight(sample = null)", 1)[1].split("if (window.visualViewport)", 1)[0]
        helper = self.script.split("function formatMobileViewportCssPx", 1)[1].split("function beginMobileKeyboardDismissal", 1)[0]
        frame_scope = self.script.split("function syncMobileVisibleFrame", 1)[1].split("function captureMobileKeyboardOpenAnchor", 1)[0]
        self.assertIn("const MOBILE_VIEWPORT_GEOMETRY_TOLERANCE = 0.5", self.script)
        self.assertIn("lastAppliedMobileVisibleFrame", frame_scope)
        self.assertIn('["top", "left", "height", "width"]', frame_scope)
        self.assertIn("if (!changed)", frame_scope)
        self.assertIn("Object.entries(properties).forEach", frame_scope)
        self.assertIn('"--veyro-vv-top": geometry.top', frame_scope)
        self.assertIn('"--veyro-vv-left": geometry.left', frame_scope)
        for forbidden in ("getBoundingClientRect", "measureComposerHeight", "reconcileMobileKeyboardOpenAnchor", "chat.scrollTop", "setMobileKeyboardState", "mobileViewportSampleDecision"):
            self.assertNotIn(forbidden, frame_scope)
        self.assertNotIn("syncMobileVisibleFrame", viewport_scope)
        self.assertIn("const visibleFrameHeightChanged", viewport_scope)
        self.assertIn("const composerHeightChanged = setMobileComposerHeight(composerHeight);", viewport_scope)

    def test_nonessential_chat_work_waits_for_a_quiet_viewport_frame(self):
        viewport_scope = self.script.split("function syncMobileViewportHeight(sample = null)", 1)[1].split("if (window.visualViewport)", 1)[0]
        post_render = self.script.split("function scheduleMobileViewportPostRender()", 1)[1].split('function scheduleMobileViewportSync', 1)[0]
        self.assertIn("scheduleMobileViewportPostRender();", viewport_scope)
        self.assertNotIn("scheduleJumpToLatestStateUpdate();", viewport_scope)
        self.assertNotIn("window.requestAnimationFrame(function ()", viewport_scope)
        self.assertIn("mobileViewportSyncFrame !== null", post_render)
        self.assertIn("mobileViewportRenderVersion !== renderVersion", post_render)
        self.assertIn("if (mobileViewportTransitionActive) return;", post_render)
        self.assertIn("if (pendingNonessentialChatScroll)", post_render)
        self.assertIn("scheduleJumpToLatestStateUpdate();", post_render)

    def test_bottom_intent_is_captured_before_focus_can_shrink_chat(self):
        focus_scope = self.script.split('input.addEventListener("focus", function () {', 1)[1].split('input.addEventListener("blur"', 1)[0]
        anchor = self.script.split("function captureMobileKeyboardOpenAnchor()", 1)[1].split("function reconcileMobileKeyboardOpenAnchor", 1)[0]
        self.assertLess(focus_scope.index("captureMobileKeyboardOpenAnchor();"), focus_scope.index("beginMobileKeyboardOpening();"))
        self.assertIn("const bottomDistance = getChatDistanceFromLatest();", anchor)
        self.assertIn("bottomDistance <= CHAT_LATEST_THRESHOLD_PX", anchor)
        self.assertIn("shouldStickToBottom", anchor)

    def test_bottom_anchor_reconciles_chat_in_the_geometry_frame_not_quiet_frame(self):
        viewport_scope = self.script.split("function syncMobileViewportHeight(sample = null)", 1)[1].split("if (window.visualViewport)", 1)[0]
        reconcile = self.script.split("function reconcileMobileKeyboardOpenAnchor()", 1)[1].split("function beginMobileKeyboardDismissal", 1)[0]
        self.assertIn("const anchorReconciled = (visibleFrameHeightChanged || composerHeightChanged)", viewport_scope)
        self.assertIn("&& reconcileMobileKeyboardOpenAnchor();", viewport_scope)
        self.assertIn("chat.scrollHeight - chat.clientHeight", reconcile)
        self.assertIn("maxScrollTop - mobileKeyboardOpenAnchor.bottomDistance", reconcile)
        self.assertIn("chat.scrollTop = targetScrollTop", reconcile)
        self.assertNotIn("window.scrollTo", reconcile)
        self.assertNotIn("document.documentElement.scrollTop", reconcile)

    def test_scrolled_up_reading_position_is_not_forced_to_bottom(self):
        reconcile = self.script.split("function reconcileMobileKeyboardOpenAnchor()", 1)[1].split("function beginMobileKeyboardDismissal", 1)[0]
        self.assertIn("!mobileKeyboardOpenAnchor?.shouldStickToBottom", reconcile)
        self.assertIn("return false", reconcile)
        self.assertIn("mobileKeyboardOpenAnchor.shouldStickToBottom = false", self.script)

    def test_transition_states_do_not_write_competing_geometry(self):
        dismissal = self.script.split("function beginMobileKeyboardDismissal", 1)[1].split("function cancelScheduledMobileViewportSync", 1)[0]
        viewport_scope = self.script.split("function syncMobileViewportHeight(sample = null)", 1)[1].split("if (window.visualViewport)", 1)[0]
        self.assertIn("cancelMobileViewportPostRender();", dismissal)
        self.assertNotIn("--veyro-vv-top", dismissal)
        self.assertNotIn("--veyro-vv-height", dismissal)
        self.assertNotIn("syncMobileVisibleFrame", viewport_scope)
        self.assertIn("transition: none !important", self.css.split("MOBILE VISUAL-VIEWPORT VISIBLE FRAME", 1)[1])

    def test_visible_frame_geometry_is_independent_from_size_validation_and_pure_pan_anchor(self):
        frame_scope = self.script.split("function syncMobileVisibleFrame", 1)[1].split("function captureMobileKeyboardOpenAnchor", 1)[0]
        scheduler = self.script.split('function scheduleMobileViewportSync(eventName = "SYNC")', 1)[1].split("function beginSendButtonKeyboardDismissal", 1)[0]
        viewport_scope = self.script.split("function syncMobileViewportHeight(sample = null)", 1)[1].split("if (window.visualViewport)", 1)[0]
        self.assertIn("keyboard-state validation", frame_scope)
        self.assertIn("if (!decision.accepted)", scheduler)
        self.assertIn("scheduleMobileVisibleFrameWrite(pendingMobileViewportSample);", scheduler)
        self.assertLess(scheduler.index("scheduleMobileVisibleFrameWrite("), scheduler.index("mobileViewportSampleDecision(sample)"))
        self.assertIn("only when frame HEIGHT or composer layout changed", viewport_scope)
        self.assertIn("const anchorReconciled = (visibleFrameHeightChanged || composerHeightChanged)", viewport_scope)

    def test_closed_baseline_and_dismissal_require_stable_normalized_closed_geometry(self):
        baseline = self.script.split("function updateMobileClosedViewportHeight", 1)[1].split("function captureMobileViewportSample", 1)[0]
        state = self.script.split("function syncMobileKeyboardStateFromViewport", 1)[1].split("function beginMobileKeyboardOpening", 1)[0]
        stability = self.script.split("function mobileViewportSampleHasStableSize", 1)[1].split("function updateMobileClosedViewportHeight", 1)[0]
        self.assertIn("document.activeElement === input", baseline)
        self.assertIn("MOBILE_KEYBOARD_STATE.CLOSED", baseline)
        self.assertIn("mobileViewportSampleMatchesClosedHeight(sample)", baseline)
        self.assertIn("MOBILE_VIEWPORT_STATE_STABLE_SAMPLE_COUNT", stability)
        self.assertIn("MOBILE_KEYBOARD_STATE.DISMISSING", state)
        self.assertIn("if (!matchesClosedHeight) return false;", state)
        self.assertIn("if (!stableSize)", state)
        self.assertIn("setMobileKeyboardState(MOBILE_KEYBOARD_STATE.CLOSED)", state)

    def test_viewport_debug_is_explicit_safe_and_records_only_geometry(self):
        debug_bootstrap = self.script.split("const VIEWPORT_DEBUG_ENABLED", 1)[1].split("const ACCENT_PRESETS", 1)[0]
        debug_scope = self.script.split("function readViewportDebugRect", 1)[1].split("function resetMobileViewportHeight", 1)[0]
        self.assertIn("const VIEWPORT_DIAGNOSTICS_ENABLED", self.script)
        self.assertIn("data-viewport-diagnostics-enabled", self.template)
        self.assertIn("viewport_diagnostics_enabled=not _hosted_https_environment()", (ROOT / "app.py").read_text(encoding="utf-8"))
        self.assertIn("VIEWPORT_DIAGNOSTICS_ENABLED\n    &&", debug_bootstrap)
        self.assertIn('new URLSearchParams(window.location.search).get("viewportDebug") === "1"', debug_bootstrap)
        self.assertNotIn("viewport-debug-panel", self.template)
        self.assertIn("viewportDebugEvents = viewportDebugEvents.slice(-VIEWPORT_DEBUG_EVENT_LIMIT)", debug_scope)
        self.assertIn("function initialiseViewportDebugPanel()", debug_scope)
        self.assertIn('viewportDebugPanel.className = "viewport-debug-panel"', debug_scope)
        self.assertIn('viewportDebugPanel.setAttribute("aria-hidden", "true")', debug_scope)
        self.assertIn("windowScrollY", debug_scope)
        self.assertIn("rootScrollTop", debug_scope)
        self.assertIn("bodyScrollTop", debug_scope)
        self.assertIn("vvOffsetTop", debug_scope)
        self.assertIn("vvPageTop", debug_scope)
        self.assertIn("keyboardOffset", debug_scope)
        self.assertIn("composerHeight", debug_scope)
        self.assertIn("appCssHeight", debug_scope)
        self.assertIn("mainCssHeight", debug_scope)
        self.assertIn("readViewportDebugRect(\".topbar\")", debug_scope)
        self.assertIn("readViewportDebugRect(\"#chat\")", debug_scope)
        self.assertIn("readViewportDebugRect(\".composer-region\")", debug_scope)
        self.assertIn("visibleViewportShell", debug_scope)
        self.assertIn("visibleHeight", debug_scope)
        self.assertIn("keyboardAnchorActive", debug_scope)
        self.assertIn("chatScrollHeight", debug_scope)
        self.assertIn("mobileViewportDebugCounters", debug_scope)
        for event_name in ("FOCUS", "VV_RESIZE", "VV_SCROLL", "WINDOW_RESIZE", "OPENING", "OPEN", "BLUR", "DISMISSING", "CLOSED"):
            self.assertIn(event_name, self.script)
        self.assertNotIn("input.value", debug_scope)
        self.assertNotIn("message", debug_scope.lower())
        self.assertNotIn("chat.scrollTop", debug_scope)
        self.assertIn(".viewport-debug-panel", self.css)
        debug_css = self.css.split(".viewport-debug-panel", 1)[1].split("}", 1)[0]
        self.assertIn("pointer-events: none", debug_css)

    def test_viewport_trace_is_gesture_opt_in_bounded_and_invisible_during_capture(self):
        trace_scope = self.script.split("function viewportTraceNumber", 1)[1].split("function readViewportDebugRect", 1)[0]
        self.assertIn("const VIEWPORT_TRACE_CAPACITY = 320", self.script)
        self.assertIn("let viewportTraceActive = false", self.script)
        self.assertIn("let viewportTraceEvents = null", self.script)
        self.assertIn("if (!VIEWPORT_DIAGNOSTICS_ENABLED) return false;", trace_scope)
        self.assertIn("if (!VIEWPORT_DIAGNOSTICS_ENABLED) return;", trace_scope)
        self.assertNotIn('get("viewportTrace")', self.script)
        self.assertIn("viewportTraceWriteIndex = (viewportTraceWriteIndex + 1) % VIEWPORT_TRACE_CAPACITY", trace_scope)
        self.assertIn("Math.min(viewportTraceEventCount + 1, VIEWPORT_TRACE_CAPACITY)", trace_scope)
        self.assertIn("if (!viewportTraceActive) return;", trace_scope)
        self.assertIn("if (includeLayout || viewportTraceActive)", trace_scope)
        self.assertNotIn("viewport-trace-panel", self.template)
        for source in ("TRACE_START", "FOCUS", "BLUR", "VV_RESIZE", "VV_SCROLL", "WINDOW_RESIZE", "STATE_CHANGE", "RAF_DECISION", "RAF_APPLY_PRE", "RAF_APPLY_POST", "TRACE_STOP"):
            self.assertIn(source, self.script)

    def test_viewport_trace_records_controller_decisions_and_apply_rects_only_at_raf(self):
        scheduler = self.script.split('function scheduleMobileViewportSync(eventName = "SYNC")', 1)[1].split("function beginSendButtonKeyboardDismissal", 1)[0]
        trace_scope = self.script.split("function viewportTraceNumber", 1)[1].split("function readViewportDebugRect", 1)[0]
        self.assertIn('recordViewportTrace(eventName, pendingMobileViewportSample)', scheduler)
        self.assertIn('recordViewportTrace("RAF_DECISION", sample, decision)', scheduler)
        self.assertIn('recordViewportTrace("RAF_APPLY_PRE", sample, decision, true)', scheduler)
        self.assertIn('recordViewportTrace("RAF_APPLY_POST", sample, { ...decision, applied }, true)', scheduler)
        self.assertIn('viewportTraceRect(".app")', trace_scope)
        self.assertIn('viewportTraceRect(".topbar")', trace_scope)
        self.assertIn('viewportTraceRect(".composer-region")', trace_scope)
        self.assertIn('viewportTraceRect("#chat")', trace_scope)
        self.assertIn("layoutTop: viewportTraceNumber(rect.top + viewportOffsetTop)", trace_scope)
        self.assertIn('"--veyro-vv-bottom"', trace_scope)
        self.assertIn("anchorReconciled: viewportTraceAnchorReconciled", trace_scope)

    def test_viewport_trace_uses_fresh_sessions_for_five_tap_start_then_export(self):
        export_scope = self.script.split("function exportViewportTrace()", 1)[1].split("function initialiseViewportTraceExport()", 1)[0]
        setup_scope = self.script.split("function initialiseViewportTraceExport()", 1)[1].split("function readViewportDebugRect", 1)[0]
        session_scope = self.script.split("function createViewportTraceSessionId()", 1)[1].split("function recordViewportTrace", 1)[0]
        payload_scope = self.script.split("function viewportTracePayload()", 1)[1].split("async function copyViewportTracePayload", 1)[0]
        self.assertIn('id="sidebarBrandName">Veyro</strong>', self.template)
        self.assertIn("viewportTraceActive", export_scope)
        self.assertIn("viewportTraceSessionId", export_scope)
        self.assertIn("viewportTraceSessionStartedAt", export_scope)
        self.assertIn('showSkillsPanelNotice(document.getElementById("sidebarBrandName"), "Viewport trace copied.")', export_scope)
        self.assertIn('document.getElementById("sidebarBrandName")', setup_scope)
        self.assertIn('window.prompt("Copy viewport trace JSON:", payload)', export_scope)
        self.assertIn("discardViewportTraceSession();", export_scope)
        self.assertIn("createViewportTraceSessionId()", session_scope)
        self.assertIn("viewportTraceSessionStartedAt = new Date().toISOString();", session_scope)
        self.assertIn('recordViewportTrace("TRACE_START")', session_scope)
        self.assertIn('recordViewportTrace("TRACE_STOP")', session_scope)
        self.assertIn("viewportTraceEvents = null;", session_scope)
        self.assertIn("viewportTraceBrandTapTimes = [];", session_scope)
        for field in ("traceSessionId", "sessionStartedAt", "capturedAt", "exportedAt", "eventCount"):
            self.assertIn(field, payload_scope)
        self.assertIn("const exportedAt = new Date().toISOString();", payload_scope)
        self.assertIn("const events = viewportTraceEntries();", payload_scope)
        self.assertIn("now - time <= 1600", setup_scope)
        self.assertIn('brand.style.touchAction = "manipulation"', setup_scope)
        self.assertIn("viewportTraceBrandTapTimes.length < 5", setup_scope)
        self.assertIn("window.PointerEvent ? \"pointerup\" : \"touchend\"", setup_scope)
        self.assertIn("if (viewportTraceActive)", setup_scope)
        self.assertIn("stopViewportTraceSession()", setup_scope)
        self.assertIn("exportViewportTrace();", setup_scope)
        self.assertIn("startViewportTraceSession();", setup_scope)
        self.assertIn('showSkillsPanelNotice(brand, "Viewport trace started.")', setup_scope)
        self.assertIn("final-ui-v10", self.template)

    def test_return_path_remains_outside_the_mobile_dismissal_controller(self):
        keydown = self.script.split('input.addEventListener("keydown", function (e) {', 1)[1].split('input.addEventListener("input"', 1)[0]
        self.assertIn("sendMessage();", keydown)
        self.assertNotIn("beginMobileKeyboardDismissal", keydown)
        self.assertNotIn("input.blur()", keydown)


if __name__ == "__main__":
    unittest.main()
