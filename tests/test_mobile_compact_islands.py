"""Focused contracts for Compact composer's split islands and phone rail."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
SCRIPT = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
CSS = (ROOT / "static" / "composer_compact.css").read_text(encoding="utf-8")
WORKSPACE_CSS = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")


def function_scope(name: str, next_name: str) -> str:
    return SCRIPT.split(f"function {name}", 1)[1].split(f"function {next_name}", 1)[0]


def phone_css() -> str:
    marker = "/* Phone Compact is a single composer system presented as two materials."
    return CSS.split(marker, 1)[1]


def desktop_css() -> str:
    start = "/* Desktop Compact uses the same two-island composition"
    end = "/* Phone Compact is a single composer system presented as two materials."
    return CSS.split(start, 1)[1].split(end, 1)[0]


def test_01_primary_action_uses_voice_for_an_empty_idle_composer():
    state = function_scope("primaryComposerActionState()", "schedulePrimaryComposerActionUpdate()")
    activate = function_scope("activateMobileCompactPrimaryAction()", "beginMobileCompactPrimaryGesture(event)")
    assert 'return composerHasSendableContent() ? "send" : "voice"' in state
    assert 'if (state === "voice") return handleVoiceEntry()' in activate
    assert 'invokeMobileCompactQuickAction("speech")' not in activate


def test_02_empty_compact_initially_renders_the_voice_icon():
    button = TEMPLATE.split('id="sendBtn"', 1)[1].split("</button>", 1)[0]
    assert 'data-primary-action="voice"' in button
    assert 'fa-wave-square' in button
    render = function_scope("renderPrimaryComposerAction()", "setMobileCompactGestureState(state)")
    assert 'if (state === "voice")' in render
    assert 'icon.className = "fa-solid fa-wave-square"' in render


def test_03_empty_primary_tap_uses_only_the_isolated_voice_entry():
    activate = function_scope("activateMobileCompactPrimaryAction()", "beginMobileCompactPrimaryGesture(event)")
    voice = function_scope("handleVoiceEntry()", "handleSendButtonPointerDown(event)")
    assert 'if (state === "voice") return handleVoiceEntry()' in activate
    assert "VeyroVoiceMode?.open" in voice
    assert "VeyroSpeechToText" not in voice


def test_04_empty_hold_gesture_still_opens_the_rail_without_invoking_it():
    begin = function_scope("beginMobileCompactPrimaryGesture(event)", "mobileCompactQuickActionAtPoint(clientX, clientY)")
    assert 'MOBILE_COMPACT_PRIMARY_HOLD_MS = 300' in SCRIPT
    assert 'window.setTimeout' in begin
    assert 'openMobileCompactActionRail()' in begin
    assert 'invokeMobileCompactQuickAction' not in begin


def test_05_sendable_text_uses_the_existing_send_path():
    sendability = function_scope("composerHasSendableContent()", "hasValidComposerSendDraft()")
    activate = function_scope("activateMobileCompactPrimaryAction()", "beginMobileCompactPrimaryGesture(event)")
    assert 'const message = input.value.trim()' in sendability
    assert "sendMessage()" in activate
    assert "beginSendButtonKeyboardDismissal()" in activate


def test_06_valid_attachment_without_text_is_sendable():
    sendability = function_scope("composerHasSendableContent()", "hasValidComposerSendDraft()")
    assert 'message === "" && !composerAttachments.length' in sendability
    assert 'composerAttachments.some' in sendability
    assert 'attachmentKind(attachment.file)' in sendability


def test_07_arrows_require_empty_idle_state_and_closed_rail():
    scope = phone_css()
    assert 'data-primary-action="voice"' in scope
    assert '[data-gesture-state="idle"] .mobile-compact-gesture-hint' in scope
    assert 'opacity: .2' in scope


def test_08_sendability_update_removes_the_idle_arrow_condition():
    render = function_scope("renderPrimaryComposerAction()", "setMobileCompactGestureState(state)")
    assert 'mobileCompactActionCluster.dataset.primaryAction = state' in render
    assert 'sendBtn.dataset.primaryAction = state' in render
    assert 'if (state === "voice")' in render
    assert 'schedulePrimaryComposerActionUpdate()' in SCRIPT


def test_09_rail_contains_only_vision_and_enabled_speech():
    rail = TEMPLATE.split('id="mobileCompactActionRail"', 1)[1].split('id="sendBtn"', 1)[0]
    assert rail.count('data-mobile-compact-quick-action=') == 2
    assert 'data-mobile-compact-quick-action="vision"' in rail
    assert 'data-mobile-compact-quick-action="speech"' in rail
    assert 'fa-paper-plane' not in rail
    speech = rail.split('data-mobile-compact-quick-action="speech"', 1)[1].split("</button>", 1)[0]
    assert "disabled" not in speech
    assert 'data-speech-state="idle"' in speech


def test_10_no_large_gesture_or_focus_selection_surface_is_painted():
    scope = phone_css()
    assert '.input-box:focus-within::after' not in scope
    assert '.input-box:has(#message:focus)::after' not in scope
    assert 'gesture-target' not in scope
    assert 'debug-selection' not in scope


def test_11_drag_selection_feedback_is_local_to_one_rail_option():
    scope = phone_css()
    selector = '.mobile-compact-quick-action:is(:hover, :focus-visible, .is-selected)'
    selected = scope.split(selector, 1)[1].split('}', 1)[0]
    assert 'transform: scale(1.04)' in selected
    assert 'box-shadow: 0 0 0 1px' in selected
    assert '.input-box.is-selected' not in scope


def test_12_ios_touch_callout_is_suppressed_on_gesture_surfaces():
    scope = phone_css()
    assert scope.count('-webkit-touch-callout: none') >= 3
    assert '-webkit-user-select: none' in scope
    assert '-webkit-user-drag: none' in scope
    assert '["contextmenu", "dragstart"]' in SCRIPT


def test_13_callout_suppression_does_not_disable_chat_selection_globally():
    scope = phone_css()
    assert '.message.user' not in scope
    assert '.message.ai' not in scope
    assert '#chat {' not in scope.split('-webkit-touch-callout: none', 1)[0]
    callout_owner = SCRIPT.split('["contextmenu", "dragstart"]', 1)[1].split("\n});", 1)[0]
    assert "mobileCompactActionCluster?.addEventListener" in callout_owner
    assert "document.addEventListener" not in callout_owner


def test_14_mobile_clear_gap_has_no_parent_paint_or_blur():
    scope = phone_css()
    box = scope.split('.bottom .input-box {', 1)[1].split('}', 1)[0]
    island = scope.split('.bottom .input-box::after {', 1)[1].split('}', 1)[0]
    assert 'background: transparent !important' in box
    assert 'backdrop-filter: none !important' in box
    assert '--mobile-compact-action-size: 52px' in box
    assert '--mobile-compact-island-gap: var(--compact-island-gap)' in box
    assert '--compact-island-gap: clamp(22px, 6vw, 34px)' in scope
    assert 'min-height: 52px !important' in box
    assert 'var(--mobile-compact-island-gap)' in island


def test_15_desktop_compact_has_main_and_separate_send_islands():
    scope = desktop_css()
    assert '@media (min-width: 769px)' in scope
    assert '--desktop-compact-action-size: 54px' in scope
    assert '--desktop-compact-island-gap: var(--compact-island-gap)' in scope
    assert '--compact-island-gap: 16px' in scope
    assert '.input-box::after' in scope
    assert 'background: transparent !important' in scope
    assert 'grid-column: 7' in scope


def test_16_desktop_main_island_keeps_mode_vision_and_mic():
    scope = desktop_css()
    assert '#responseModeControl' in scope
    assert '#visionBtn' in scope
    assert '#micBtn' in scope
    for control_id in ("responseModeControl", "visionBtn", "micBtn"):
        assert f'id="{control_id}"' in TEMPLATE


def test_17_desktop_has_no_gesture_rail_or_arrow_presentation():
    scope = desktop_css()
    assert '.mobile-compact-action-rail' not in scope
    assert '.mobile-compact-gesture-hint' not in scope
    defaults = CSS.split('html[data-composer-mode="compact"] .bottom {', 1)[0]
    assert '.mobile-compact-action-rail,' in defaults
    assert 'display: none' in defaults


def test_18_normal_composer_remains_outside_split_island_rules():
    assert 'html:not([data-composer-mode="compact"])' not in CSS
    for scope in (desktop_css(), phone_css()):
        assert 'html[data-composer-mode="compact"]' in scope


def test_19_mode_and_grouped_plus_menu_are_unchanged():
    popover = TEMPLATE.split('id="responseModePopover"', 1)[1].split('id="visionBtn"', 1)[0]
    for label in ("Fast", "Normal", "Smart"):
        assert f">{label}<" in popover
    assert "Model:" not in popover
    menu = TEMPLATE.split('id="attachMenu"', 1)[1].split('id="pluginBtn"', 1)[0]
    for label in ("Attach", "Image", "Document", "Camera", "Create", "Generate image", "Generate video", "Video + Voice", "Plugins &amp; Skills"):
        assert label in menu
    assert '.is-menu-open, [aria-expanded="true"]' in CSS


def test_20_viewport_keyboard_and_reduced_motion_contracts_remain_intact():
    assert 'function mobileViewportSampleDecision(sample)' in SCRIPT
    assert 'function syncMobileViewportHeight(sample = null)' in SCRIPT
    assert 'scheduleMobileVisibleFrameWrite(pendingMobileViewportSample)' in SCRIPT
    assert 'const MOBILE_KEYBOARD_STATE = Object.freeze({' in SCRIPT
    reduced = CSS.split('@media (prefers-reduced-motion: reduce)', 1)[1]
    assert '.mobile-compact-action-rail' in reduced
    assert '.mobile-compact-gesture-hint' in reduced
    assert 'animation: none !important' in reduced


def test_21_compact_helpers_are_reserved_to_the_main_island_side():
    for scope in (desktop_css(), phone_css()):
        prompt = scope.split('.prompt-generation-utility,', 1)[1].split('}', 1)[0]
        assert 'padding-right: calc(var(--compact-action-size) + var(--compact-island-gap))' in prompt
    desktop_jump = desktop_css().split('.jump-to-latest {', 1)[1].split('}', 1)[0]
    phone_jump = phone_css().split('.jump-to-latest {', 1)[1].split('}', 1)[0]
    assert 'right: auto' in desktop_jump
    assert 'left: calc(50% - ((var(--compact-action-size) + var(--compact-island-gap)) / 2))' in desktop_jump
    assert 'transform: translateX(-50%)' in desktop_jump
    assert 'right: auto' in phone_jump
    assert 'transform: translateX(-50%)' in phone_jump


def test_22_phone_compact_composer_overlays_the_chat_presentation_layer():
    scope = phone_css()
    overlay = scope.split('.composer-region,', 1)[1].split('}', 1)[0]
    chat = scope.split('html[data-composer-mode="compact"] #chat,', 1)[1].split('}', 1)[0]
    assert 'position: absolute !important' in overlay
    assert 'bottom: 0' in overlay
    assert 'pointer-events: none' in overlay
    assert 'var(--compact-composer-scroll-clearance)' in chat
    assert 'var(--compact-composer-aux-height, 0px)' in chat


def test_23_send_button_has_one_full_size_visible_surface():
    shared = CSS.split('@media (min-width: 769px)', 1)[0]
    surface = shared.split('.bottom #sendBtn::before {', 1)[1].split('}', 1)[0]
    button = shared.split('.bottom #sendBtn {', 1)[1].split('}', 1)[0]
    cluster = shared.split('.bottom .mobile-compact-action-cluster {', 1)[1].split('}', 1)[0]
    assert 'inset: 0 !important' in surface
    assert 'border-radius: 50%' in surface
    assert 'background: transparent !important' in button
    assert 'box-shadow: none !important' in button
    assert 'background: transparent' in cluster
    assert 'box-shadow: none' in cluster


def test_24_main_and_send_outer_heights_match_at_both_phone_breakpoints():
    scope = phone_css()
    box = scope.split('.bottom .input-box {', 1)[1].split('}', 1)[0]
    action = scope.split('.bottom #sendBtn {', 1)[1].split('}', 1)[0]
    narrow = CSS.split('@media (max-width: 360px)', 1)[1].split('@keyframes', 1)[0]
    assert '--mobile-compact-action-size: 52px' in box
    assert 'min-height: 52px !important' in box
    assert 'height: var(--mobile-compact-action-size)' in action
    assert '--mobile-compact-action-size: 48px' in narrow
    assert 'min-height: 48px !important' in narrow


def test_25_main_island_controls_share_an_explicit_horizontal_rhythm():
    scope = phone_css()
    box = scope.split('.bottom .input-box {', 1)[1].split('}', 1)[0]
    text = scope.split('.bottom #message {', 1)[1].split('}', 1)[0]
    mode = scope.split('.bottom #responseModeControl {', 1)[1].split('}', 1)[0]
    assert '50px' in box
    assert 'minmax(0, 1fr)' in box
    assert 'padding: 11px 2px' in text
    assert 'margin: 0 8px 0 5px' in mode


def test_26_hidden_mobile_topbar_releases_the_chat_scrollport_height():
    scope = phone_css()
    hidden_scope = scope.split('[data-mobile-topbar-visible="false"]')
    assert all('.mobile-visible-frame > #chat' not in rule for rule in hidden_scope[1:])
    assert 'margin-top: calc(44px + env(safe-area-inset-top)) !important' not in scope


def test_27_native_message_selection_and_ask_veyro_remain_enabled():
    native_selection = WORKSPACE_CSS.split('.message.user.native-text-selection .bubble,', 1)[1].split('}', 1)[0]
    assert '-webkit-user-select: text' in native_selection
    assert 'user-select: text' in native_selection
    assert '-webkit-touch-callout: default' in native_selection
    assert 'function activateAskVeyroSelection(action)' in SCRIPT
    assert 'document.addEventListener("selectionchange"' in SCRIPT
    assert 'user-select: none' not in CSS.split('html[data-composer-mode="compact"] #chat,', 1)[1].split('}', 1)[0]


def test_28_send_and_hold_gesture_contracts_are_unchanged():
    activate = function_scope("activateMobileCompactPrimaryAction()", "beginMobileCompactPrimaryGesture(event)")
    hold = function_scope("beginMobileCompactPrimaryGesture(event)", "mobileCompactQuickActionAtPoint(clientX, clientY)")
    assert 'state !== "send" && state !== "media"' in activate
    assert 'sendMessage()' in activate
    assert 'MOBILE_COMPACT_PRIMARY_HOLD_MS = 300' in SCRIPT
    assert 'window.setTimeout' in hold
    assert 'openMobileCompactActionRail()' in hold


def test_29_phone_send_surface_blocks_chat_text_without_a_second_shell():
    scope = phone_css()
    surface = scope.split('.bottom #sendBtn::before {', 1)[1].split('}', 1)[0]
    voice = scope.split('.bottom #sendBtn[data-primary-action="voice"] {', 1)[1].split('}', 1)[0]
    button = scope.split('.bottom #sendBtn {', 1)[1].split('}', 1)[0]
    assert 'background: var(--workspace-row-bg, #202d42)' in surface
    assert 'backdrop-filter: blur(18px)' in surface
    assert 'opacity: 1' in voice
    assert 'display: grid !important' in button
    assert 'place-items: center' in button


def test_30_phone_helpers_and_aux_stack_stay_above_the_typebar():
    scope = phone_css()
    actions = scope.split('.mobile-chat-actions {', 1)[1].split('}', 1)[0]
    prompt = scope.split('.prompt-generation-utility {', 1)[1].split('}', 1)[0]
    ask = scope.split('.mobile-chat-actions .ask-veyro-selection-action {', 1)[1].split('}', 1)[0]
    jump = scope.split('.mobile-chat-actions .jump-to-latest {', 1)[1].split('}', 1)[0]
    assert 'bottom: calc(100% + 8px)' in actions
    assert 'position: absolute' not in prompt
    assert 'pointer-events: none' in prompt
    assert 'padding-right: calc(var(--compact-action-size) + var(--compact-island-gap))' in actions
    assert 'max-width: calc(100% - var(--compact-helper-button-width) - var(--compact-helper-gap))' in ask
    assert 'bottom: calc(100% + var(--compact-helper-gap))' in jump
    assert 'left: calc((100% - var(--compact-action-size) - var(--compact-island-gap)) / 2)' in jump


def test_31_phone_blur_is_scoped_to_ask_veyro_and_generate_prompt():
    scope = phone_css()
    ask = scope.split('.mobile-chat-actions .ask-veyro-selection-action {', 1)[1].split('}', 1)[0]
    generate = scope.split('.generate-prompt-btn {', 1)[1].split('}', 1)[0]
    gap_surface = scope.split('.bottom .input-box {', 1)[1].split('}', 1)[0]
    for button in (ask, generate):
        assert 'background: color-mix(in srgb, var(--workspace-row-bg, #202d42) 92%, transparent)' in button
        assert 'backdrop-filter: blur(18px)' in button
        assert '-webkit-backdrop-filter: blur(18px)' in button
    assert 'backdrop-filter: none !important' in gap_surface


def test_32_desktop_main_and_send_use_one_material_and_height_family():
    scope = desktop_css()
    box = scope.split('.bottom .input-box {', 1)[1].split('}', 1)[0]
    main = scope.split('.bottom .input-box::after {', 1)[1].split('}', 1)[0]
    send = scope.split('.bottom #sendBtn::before {', 1)[1].split('}', 1)[0]
    assert 'min-height: 54px !important' in box
    assert 'background: var(--desktop-compact-surface)' in main
    assert 'box-shadow: var(--desktop-compact-shadow)' in main
    assert 'background: var(--desktop-compact-surface)' in send
    assert 'box-shadow: var(--desktop-compact-shadow)' in send


def test_33_desktop_controls_have_comfortable_explicit_columns():
    scope = desktop_css()
    box = scope.split('.bottom .input-box {', 1)[1].split('}', 1)[0]
    mode = scope.split('.bottom #responseModeControl {', 1)[1].split('}', 1)[0]
    assert '54px' in box
    assert 'minmax(76px, max-content)' in box
    assert box.count('52px') >= 2
    assert 'margin: 0 8px 0 10px' in mode
    assert ':is(#visionBtn, #micBtn)' in scope


def test_34_desktop_helper_wrappers_are_unpainted_and_controls_are_frosted():
    scope = desktop_css()
    wrappers = scope.split('html[data-composer-mode="compact"] :is(', 1)[1].split('}', 1)[0]
    generate = scope.split('.generate-prompt-btn {', 1)[1].split('}', 1)[0]
    ask = scope.split('.ask-veyro-selection-action {', 1)[1].split('}', 1)[0]
    assert 'background: transparent !important' in wrappers
    assert 'box-shadow: none !important' in wrappers
    for control in (generate, ask):
        assert 'var(--workspace-row-bg, #202d42)' in control
        assert 'backdrop-filter: blur(18px)' in control


def test_35_desktop_helper_hierarchy_is_centered_over_main_island():
    scope = desktop_css()
    prompt = scope.split('.prompt-generation-utility {', 1)[1].split('}', 1)[0]
    jump = scope.split('.jump-to-latest {', 1)[1].split('}', 1)[0]
    assert 'justify-content: center' in prompt
    assert 'padding-right: calc(var(--compact-action-size) + var(--compact-island-gap))' in scope
    assert 'bottom: calc(100% + 8px)' in jump
    assert 'left: calc(50% - ((var(--compact-action-size) + var(--compact-island-gap)) / 2))' in jump


def test_36_desktop_polish_does_not_enter_phone_compact_scope():
    scope = phone_css()
    assert '--desktop-compact-surface' not in scope
    assert '--desktop-compact-border' not in scope
    assert '--desktop-compact-shadow' not in scope


def test_37_desktop_compact_composer_overlays_chat_with_safe_scroll_clearance():
    scope = desktop_css()
    overlay = scope.split('.composer-region {', 1)[1].split('}', 1)[0]
    chat = scope.split('html[data-composer-mode="compact"] #chat {', 1)[1].split('}', 1)[0]
    assert 'position: absolute !important' in overlay
    assert 'bottom: 0' in overlay
    assert 'pointer-events: none' in overlay
    assert '--desktop-compact-scroll-clearance: 180px' in chat
    assert 'var(--desktop-compact-scroll-clearance)' in chat
    assert 'var(--compact-composer-aux-height, 0px)' in chat


def test_38_desktop_gap_stays_clear_and_jump_surface_is_subtle_without_moving():
    scope = desktop_css()
    box = scope.split('.bottom .input-box {', 1)[1].split('}', 1)[0]
    jump = scope.split('.jump-to-latest {', 1)[1].split('}', 1)[0]
    assert 'background: transparent !important' in box
    assert 'backdrop-filter: none !important' in box
    assert '--compact-island-gap: 16px' in scope
    assert 'bottom: calc(100% + 8px)' in jump
    assert 'left: calc(50% - ((var(--compact-action-size) + var(--compact-island-gap)) / 2))' in jump
    assert 'background: color-mix(in srgb, var(--surface-control) 18%, transparent)' in jump
    assert 'box-shadow: 0 2px 7px' in jump
    assert 'backdrop-filter: blur(10px)' in jump
