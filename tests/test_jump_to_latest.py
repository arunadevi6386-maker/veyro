"""Contract coverage for the main-chat Jump to latest control."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


class JumpToLatestContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        cls.script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

    def control_state(self, *, scroll_height, scroll_top, client_height, generating=False):
        """Mirror the intentionally small DOM-state rule used by the client."""
        distance = max(0, scroll_height - scroll_top - client_height)
        visible = scroll_height > client_height and distance > 160
        return visible, visible and generating

    def bottom_anchor_target(self, *, scroll_height, client_height, bottom_distance):
        max_scroll_top = max(0, scroll_height - client_height)
        return max(0, min(max_scroll_top, max_scroll_top - bottom_distance))

    def should_capture_bottom_anchor(self, bottom_distance):
        return bottom_distance <= 160

    def test_exactly_one_accessible_button_is_in_the_composer_region(self):
        self.assertEqual(self.template.count('id="jumpToLatest"'), 1)
        button = re.search(r'<button\s+id="jumpToLatest"[\s\S]*?</button>', self.template)
        self.assertIsNotNone(button)
        self.assertIn('type="button"', button.group(0))
        self.assertIn('aria-label="Jump to latest message"', button.group(0))

        composer_start = self.template.index('<div class="composer-region">')
        button_start = self.template.index('id="jumpToLatest"')
        footer_start = self.template.index('<footer class="bottom">', composer_start)
        self.assertLess(composer_start, button_start)
        self.assertLess(button_start, footer_start)

    def test_button_is_not_part_of_hidden_composer_or_media_panels(self):
        button_start = self.template.index('id="jumpToLatest"')
        edit_start = self.template.index('id="editResendNotice"')
        media_start = self.template.index('id="mediaGenerationPanel"')
        self.assertLess(button_start, edit_start)
        self.assertLess(button_start, media_start)

    def test_near_bottom_threshold_and_visibility_cases_are_deterministic(self):
        self.assertEqual(self.control_state(scroll_height=1000, scroll_top=800, client_height=200), (False, False))
        self.assertEqual(self.control_state(scroll_height=1000, scroll_top=650, client_height=200), (False, False))
        self.assertEqual(self.control_state(scroll_height=1000, scroll_top=630, client_height=200), (True, False))
        self.assertEqual(self.control_state(scroll_height=1000, scroll_top=630, client_height=200, generating=True), (True, True))
        self.assertEqual(self.control_state(scroll_height=200, scroll_top=0, client_height=200), (False, False))

    def test_completion_and_manual_return_to_bottom_keep_expected_state(self):
        self.assertEqual(self.control_state(scroll_height=1400, scroll_top=800, client_height=300, generating=True), (True, True))
        self.assertEqual(self.control_state(scroll_height=1400, scroll_top=800, client_height=300, generating=False), (True, False))
        self.assertEqual(self.control_state(scroll_height=1400, scroll_top=1100, client_height=300), (False, False))

    def test_bottom_anchor_keeps_latest_content_visible_when_chat_height_shrinks(self):
        # Closed chat is at bottom: 1600 - (1000 + 600) = 0. When keyboard
        # reduces the scrollport to 320px, the latest edge remains visible.
        self.assertEqual(
            self.bottom_anchor_target(scroll_height=1600, client_height=320, bottom_distance=0),
            1280,
        )

    def test_near_bottom_distance_is_preserved_without_forcing_scrolled_up_reader(self):
        self.assertEqual(
            self.bottom_anchor_target(scroll_height=1600, client_height=320, bottom_distance=120),
            1160,
        )
        # A reader farther than Veyro's established threshold has no anchor.
        self.assertFalse(self.should_capture_bottom_anchor(320))

    def test_script_uses_one_shared_distance_helper_and_existing_auto_scroll_intent(self):
        for token in (
            'const CHAT_LATEST_THRESHOLD_PX = 160;',
            'function getChatDistanceFromLatest()',
            'function updateJumpToLatestState()',
            'function scheduleJumpToLatestStateUpdate()',
            'function isChatGenerationActive()',
            'getChatDistanceFromLatest() > CHAT_LATEST_THRESHOLD_PX',
            'getChatDistanceFromLatest() <= CHAT_LATEST_THRESHOLD_PX',
            '(!userPreferences.auto_scroll_latest || !chatWasNearLatest)',
            'function captureMobileKeyboardOpenAnchor()',
            'function reconcileMobileKeyboardOpenAnchor()',
        ):
            self.assertIn(token, self.script)

    def test_generation_tracks_normal_ask_regenerate_and_terminal_cleanup(self):
        self.assertIn('(activeAskRequest && !activeAskRequest.finished)', self.script)
        self.assertIn('regeneratingAssistantMessages.size', self.script)
        self.assertIn('function showTyping(requestState)', self.script)
        self.assertIn('function hideTyping(requestState)', self.script)
        self.assertIn('function setAssistantRegenerationBusy(message, regenerateButton, isBusy)', self.script)
        self.assertGreaterEqual(self.script.count('scheduleJumpToLatestStateUpdate();'), 8)

    def test_click_targets_the_chat_scroller_not_the_window_or_body(self):
        start = self.script.index('function jumpToLatestMessage()')
        end = self.script.index('function scrollChatToLatest(', start)
        jump_handler = self.script[start:end]
        self.assertIn('chat.scrollTo({', jump_handler)
        self.assertIn('top: chat.scrollHeight', jump_handler)
        self.assertIn('behavior: reduceMotion ? "auto" : "smooth"', jump_handler)
        self.assertIn('chat.scrollTop = chat.scrollHeight;', jump_handler)
        self.assertIn('window.requestAnimationFrame(function () {', jump_handler)
        self.assertEqual(jump_handler.count('if (!isChatNearLatest()) {'), 1)
        self.assertNotIn('window.scrollTo', jump_handler)
        self.assertNotIn('document.body', jump_handler)

    def test_css_keeps_the_control_composer_anchored_and_theme_aware(self):
        for token in (
            '.jump-to-latest {',
            'position: absolute;',
            'bottom: calc(100% + 12px);',
            'left: 50%;',
            'html[data-theme="dark"] .jump-to-latest',
            'html[data-theme="light"] .jump-to-latest',
            'html[data-theme="glass"] .jump-to-latest',
            '.jump-to-latest.is-generating i',
            '@media (prefers-reduced-motion: reduce)',
            '.jump-to-latest:focus-visible',
        ):
            self.assertIn(token, self.css)

    def test_mobile_control_has_touch_target_and_follows_keyboard_composer_region(self):
        mobile_start = self.css.index('@media (max-width: 768px) {', self.css.index('JUMP TO LATEST'))
        mobile_css = self.css[mobile_start:self.css.index('html[data-theme] #chat', mobile_start)]
        self.assertIn('.composer-region {', mobile_css)
        self.assertIn('transform: translateY(calc(-1 * var(--keyboard-offset, 0px)))', mobile_css)
        self.assertIn('.mobile-chat-actions .jump-to-latest {', mobile_css)
        self.assertIn('width: 44px;', mobile_css)
        self.assertIn('height: 44px;', mobile_css)

    def test_mobile_button_stays_above_the_legacy_footer_hit_layer(self):
        mobile_start = self.css.index('@media (max-width: 768px) {', self.css.index('JUMP TO LATEST'))
        mobile_css = self.css[mobile_start:self.css.index('html[data-theme] #chat', mobile_start)]
        self.assertIn('z-index: 20000 !important;', self.css)
        self.assertIn('isolation: isolate;', mobile_css)
        self.assertIn('.composer-region > .bottom {', mobile_css)
        self.assertIn('z-index: 1 !important;', mobile_css)
        self.assertIn('z-index: 2;', mobile_css)
        self.assertIn('pointer-events: auto;', mobile_css)
        self.assertIn('touch-action: manipulation;', mobile_css)
        self.assertIn('.mobile-chat-actions {', mobile_css)
        self.assertIn('pointer-events: none;', mobile_css)
        self.assertIn('.mobile-chat-actions .jump-to-latest {', mobile_css)
        self.assertIn('.mobile-chat-actions .ask-veyro-selection-action {', mobile_css)

    def test_mobile_hit_test_fix_preserves_the_single_native_click_path(self):
        self.assertEqual(self.script.count('jumpToLatest.addEventListener("click", jumpToLatestMessage);'), 1)
        self.assertNotIn('jumpToLatest.addEventListener("touchstart"', self.script)
        self.assertNotIn('jumpToLatest.addEventListener("touchend"', self.script)

    def test_mobile_ask_and_jump_share_one_composer_action_row(self):
        for token in (
            'const mobileChatActions = document.getElementById("mobileChatActions");',
            'function isInteractiveFloatingActionTarget(',
            'function getAskVeyroActionHost()',
            'target.closest("button, input, textarea, select, a, [role=button]")',
            'const actionHost = getAskVeyroActionHost();',
        ):
            self.assertIn(token, self.script)
        self.assertIn('id="mobileChatActions"', self.template)
        self.assertIn('class="mobile-chat-actions"', self.template)
        self.assertIn('.mobile-chat-actions {', self.css)
        self.assertIn('.ask-veyro-selection-action {', self.css)
        self.assertIn('pointer-events: auto;', self.css)

    def test_mobile_jump_is_centered_independently_of_the_left_ask_action(self):
        mobile_start = self.css.index('@media (max-width: 768px) {', self.css.index('JUMP TO LATEST'))
        mobile_css = self.css[mobile_start:self.css.index('html[data-theme] #chat', mobile_start)]
        jump_css = mobile_css.split('.mobile-chat-actions .jump-to-latest {', 1)[1].split('}', 1)[0]

        self.assertIn('position: absolute;', jump_css)
        self.assertIn('left: 50%;', jump_css)
        self.assertIn('transform: translateX(-50%);', jump_css)
        self.assertNotIn('margin-left: auto;', jump_css)
        self.assertNotIn('justify-content: space-between;', mobile_css)

    def test_later_prompt_polish_does_not_override_the_above_composer_anchor(self):
        jump_section = self.css[self.css.index('JUMP TO LATEST'):]
        mobile_css = jump_section.split('@media (max-width: 768px) {', 1)[1]
        action_row = mobile_css.split('.mobile-chat-actions {', 1)[1].split('}', 1)[0]
        prompt_polish = self.css[self.css.index('ASK VEYRO + GENERATE PROMPT ALIGNMENT'):]

        self.assertIn('bottom: calc(100% + 10px);', action_row)
        self.assertNotIn('top: 8px !important;', prompt_polish)
        self.assertNotIn('top: 2px !important;', prompt_polish)

    def test_mobile_ask_pill_keeps_its_label_readable_without_affecting_jump_center(self):
        mobile_start = self.css.index('@media (max-width: 768px) {', self.css.index('JUMP TO LATEST'))
        mobile_css = self.css[mobile_start:self.css.index('html[data-theme] #chat', mobile_start)]
        ask_css = mobile_css.split('.mobile-chat-actions .ask-veyro-selection-action {', 1)[1].split('}', 1)[0]

        for token in (
            'flex: 0 0 auto;',
            'width: max-content;',
            'white-space: nowrap;',
            'min-height: 40px;',
            'padding: 0 12px;',
            'background: color-mix(',
            'max-width: calc(50% - 32px);',
        ):
            self.assertIn(token, ask_css)
        self.assertNotIn('text-overflow: ellipsis;', ask_css)

    def test_mobile_ask_is_not_placed_from_selection_rect_while_desktop_is(self):
        start = self.script.index('function positionAskVeyroSelectionAction(action, rect)')
        end = self.script.index('function activateAskVeyroSelection', start)
        positioner = self.script[start:end]
        mobile_scope = positioner.split('if (mobile) {', 1)[1].split('const bounds = action.getBoundingClientRect();', 1)[0]
        desktop_scope = positioner.split('const bounds = action.getBoundingClientRect();', 1)[1]
        self.assertNotIn('rect.top', mobile_scope)
        self.assertIn('rect.top', desktop_scope)
        self.assertIn('action.style.removeProperty("top")', mobile_scope)


if __name__ == "__main__":
    unittest.main()
