"""Regression contracts for the iPhone Safari send-button dismissal race."""

import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class IosSendButtonComposerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

    def test_return_key_keeps_its_existing_send_path_without_dismissal_intent(self):
        keydown = self.script.split('input.addEventListener("keydown", function (e) {', 1)[1].split("    input.addEventListener(\"input\"", 1)[0]
        self.assertIn("sendMessage();", keydown)
        self.assertNotIn("beginSendButtonKeyboardDismissal", keydown)
        self.assertNotIn("input.blur()", keydown)

    def test_touch_send_owns_the_canonical_send_before_keyboard_dismissal(self):
        send_scope = self.script.split("if (sendBtn) {", 1)[1].split("if (input) {", 1)[0]
        pointer_handler = self.script.split("function handleSendButtonPointerDown(event)", 1)[1].split("function handleSendButtonClick(event)", 1)[0]
        self.assertIn("sendBtn.onclick = handleSendButtonClick", send_scope)
        self.assertIn('sendBtn.addEventListener("pointerdown", handleSendButtonPointerDown', send_scope)
        self.assertIn('sendBtn.addEventListener("touchstart", handleSendButtonPointerDown', send_scope)
        self.assertIn("event.preventDefault();", pointer_handler)
        self.assertIn("if (!isTouchActivation)", pointer_handler)
        self.assertIn("pendingTouchSendCompatibilityClick = false", pointer_handler)
        self.assertLess(pointer_handler.index("sendMessage();"), pointer_handler.index("beginSendButtonKeyboardDismissal();"))

    def test_send_dismissal_delegates_to_the_shared_keyboard_state_controller(self):
        dismissal = self.script.split("function beginSendButtonKeyboardDismissal()", 1)[1].split("function measureComposerHeight()", 1)[0]
        self.assertIn("document.activeElement !== input", dismissal)
        self.assertIn("window.innerWidth > 768", dismissal)
        self.assertIn("beginMobileKeyboardDismissal();", dismissal)

    def test_touch_compatibility_click_cannot_double_send_but_keyboard_click_still_works(self):
        click_handler = self.script.split("function handleSendButtonClick(event)", 1)[1].split("function measureComposerHeight()", 1)[0]
        self.assertIn("pendingTouchSendCompatibilityClick && event.detail !== 0", click_handler)
        self.assertIn("pendingTouchSendCompatibilityClick = false", click_handler)
        self.assertIn("closeMessageActionMenu();", click_handler)
        self.assertIn("sendMessage();", click_handler)
        self.assertIn("event.detail !== 0", click_handler)

    def test_touch_send_rejects_empty_or_invalid_drafts_before_dismissing(self):
        sendability = self.script.split("function composerHasSendableContent()", 1)[1].split("function hasValidComposerSendDraft()", 1)[0]
        validation = self.script.split("function hasValidComposerSendDraft()", 1)[1].split("function handleSendButtonPointerDown(event)", 1)[0]
        self.assertIn("if (message === \"\" && !composerAttachments.length) return false", sendability)
        self.assertIn("composerSelectedContext && message === \"\"", sendability)
        self.assertIn("attachmentKind(attachment.file)", sendability)
        self.assertIn("attachment.file.size === 0", sendability)
        self.assertIn("!askInFlight && composerHasSendableContent()", validation)

    def test_touch_send_uses_the_existing_snapshot_path_before_dismissal(self):
        pointer_handler = self.script.split("function handleSendButtonPointerDown(event)", 1)[1].split("function handleSendButtonClick(event)", 1)[0]
        send_scope = self.script.split("async function sendMessage(options = {})", 1)[1].split("// CHAT ACTION MENU", 1)[0]
        self.assertLess(pointer_handler.index("sendMessage();"), pointer_handler.index("beginSendButtonKeyboardDismissal();"))
        self.assertLess(
            send_scope.index("detachComposerAttachmentsForRequest()"),
            send_scope.index("createImmutableRequestSnapshot(message, attachments, responseMode)"),
        )
        self.assertIn("selected_context", send_scope)
        self.assertIn("snapshot.selectedContext", send_scope)
        self.assertIn("askInFlight", self.script.split("function hasValidComposerSendDraft()", 1)[1].split("function handleSendButtonPointerDown", 1)[0])

    def test_stale_keyboard_open_viewport_measurements_cannot_restore_the_offset(self):
        decision = self.script.split("function mobileViewportSampleDecision(sample)", 1)[1].split("function beginMobileKeyboardOpening", 1)[0]
        self.assertIn("MOBILE_KEYBOARD_STATE.DISMISSING", decision)
        self.assertIn("delta < -8", decision)
        self.assertIn("opposite_direction_unconfirmed", decision)
        self.assertIn("STABILITY_CONFIRMATION", self.script)

    def test_viewport_events_are_frame_coalesced_and_the_blur_timer_is_removed(self):
        scheduler = self.script.split('function scheduleMobileViewportSync(eventName = "SYNC")', 1)[1].split("function beginSendButtonKeyboardDismissal()", 1)[0]
        self.assertIn("mobileViewportSyncFrame !== null", scheduler)
        self.assertIn("window.requestAnimationFrame", scheduler)
        self.assertIn("window.cancelAnimationFrame", self.script)
        self.assertNotIn("setTimeout(syncMobileViewportHeight, 120)", self.script)
        listeners = self.script.split("if (window.visualViewport)", 1)[1].split("window.addEventListener(\n    \"resize\"", 1)[0]
        self.assertEqual(listeners.count('scheduleMobileViewportSync("VV_RESIZE");'), 1)
        self.assertEqual(listeners.count('scheduleMobileViewportSync("VV_SCROLL");'), 1)
        self.assertNotIn("syncMobileVisualViewportPan", listeners)
        self.assertIn("scheduleMobileVisibleFrameWrite(pendingMobileViewportSample);", scheduler)
        self.assertIn("function scheduleMobileVisibleFrameWrite(sample)", self.script)

    def test_transition_generation_and_dismissal_reject_stale_state_after_raw_frame_writing(self):
        scheduler = self.script.split('function scheduleMobileViewportSync(eventName = "SYNC")', 1)[1].split("function beginSendButtonKeyboardDismissal()", 1)[0]
        viewport = self.script.split("function syncMobileViewportHeight(sample = null)", 1)[1].split("if (window.visualViewport)", 1)[0]
        self.assertIn("let mobileViewportGeneration = 0", self.script)
        self.assertIn("mobileViewportSampleDecision(sample)", scheduler)
        self.assertIn("scheduleMobileVisibleFrameWrite(pendingMobileViewportSample);", scheduler)
        self.assertIn("STALE_VIEWPORT_SAMPLE", scheduler)
        self.assertLess(
            self.script.index("function mobileViewportSampleDecision(sample)"),
            self.script.index("function syncMobileViewportHeight(sample = null)"),
        )

    def test_ordered_samples_reject_rapid_reversal_geometry_before_writing(self):
        scheduler = self.script.split('function scheduleMobileViewportSync(eventName = "SYNC")', 1)[1].split("function beginSendButtonKeyboardDismissal", 1)[0]
        viewport = self.script.split("function syncMobileViewportHeight(sample = null)", 1)[1].split("if (window.visualViewport)", 1)[0]
        self.assertIn("let mobileViewportSampleSequence = 0", self.script)
        self.assertIn("let lastAppliedMobileViewportSampleSequence = 0", self.script)
        self.assertIn("function captureMobileViewportSample", self.script)
        self.assertIn("function mobileViewportSampleStillCurrent", self.script)
        self.assertIn("pendingMobileViewportSample = captureMobileViewportSample(eventName);", scheduler)
        self.assertIn("STALE_VIEWPORT_SAMPLE", scheduler)
        self.assertIn("syncMobileViewportHeight(sample);", scheduler)
        self.assertIn("STALE_OPENING_CLOSE_SAMPLE", viewport)
        self.assertIn("visibleFrameHeightChanged", viewport)
        self.assertLess(scheduler.index("scheduleMobileVisibleFrameWrite("), scheduler.index("mobileViewportSampleDecision(sample)"))

    def test_progressive_fallback_and_safe_area_composer_rules_remain_intact(self):
        self.assertIn("if (window.visualViewport)", self.script)
        self.assertIn('window.addEventListener("resize", function () { scheduleMobileViewportSync("WINDOW_RESIZE"); });', self.script)
        self.assertIn("env(safe-area-inset-bottom)", self.css)
        self.assertIn("transform: translateY(calc(-1 * var(--keyboard-offset, 0px)))", self.css)


if __name__ == "__main__":
    unittest.main()
