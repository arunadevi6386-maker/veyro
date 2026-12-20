"""Contracts for tablet sidebar sync, notice lifetime, and Compact multiline UI."""

from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
NOTICE = (ROOT / "static" / "notice_lifetime.js").read_text(encoding="utf-8")
SPEECH = (ROOT / "static" / "speech_to_text.js").read_text(encoding="utf-8")
STYLE = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
COMPACT = (ROOT / "static" / "composer_compact.css").read_text(encoding="utf-8")
ADMIN = (ROOT / "static" / "admin.js").read_text(encoding="utf-8")
ICON_MOTION = (ROOT / "static" / "icon_motion.js").read_text(encoding="utf-8")
TEMPLATE = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")


def function(name: str, next_name: str) -> str:
    return SCRIPT.split(f"function {name}", 1)[1].split(f"function {next_name}", 1)[0]


@pytest.mark.parametrize("width,mode", [(320, "phone"), (768, "phone"), (800, "tablet"), (1180, "tablet"), (1181, "desktop"), (1440, "desktop")])
def test_shell_boundaries_remain_authoritative(width, mode):
    expected = "phone" if width <= 768 else "tablet" if width <= 1180 else "desktop"
    assert expected == mode
    assert "PHONE_SHELL_MAX_WIDTH = 768" in SCRIPT
    assert "RESPONSIVE_SIDEBAR_MAX_WIDTH = 1180" in SCRIPT


def test_preference_save_immediately_uses_authoritative_sidebar_renderer():
    render = function("renderUserPreferences()", "normaliseComposerMode(value)")
    save = function("saveUserPreference(key, value, control)", "closeSettingsPanel()")
    assert "renderDesktopSidebarPreferences();" in render
    assert save.count("renderUserPreferences();") >= 3
    assert "location.reload" not in save


def test_tablet_full_compact_and_hidden_are_derived_in_one_renderer():
    render = function("renderDesktopSidebarPreferences()", "setupDesktopSidebarResize()")
    width = function("updateSidebarWidthPresentation(width)", "updateDesktopSidebar()")
    assert 'const tablet = shellMode === "tablet"' in render
    assert 'shellMode !== "phone"' in render
    assert 'root.dataset.responsiveSidebarPresentation = hidden ? "hidden" : presentation' in render
    assert 'responsiveShellMode() === "phone"' in width
    assert '"sidebar-width-full"' in width
    assert '"sidebar-width-compact"' in width
    assert '"sidebar-width-collapsed"' in width


def test_tablet_hidden_state_keeps_an_accessible_restore_control():
    menu = SCRIPT.split("mobileMenuBtn.onclick", 1)[1].split("// DESKTOP SIDEBAR STATE", 1)[0]
    assert 'responsiveShellMode() === "tablet"' in menu
    assert 'saveUserPreference("desktop_sidebar_mode", "normal")' in menu
    assert '"Restore and open menu"' in SCRIPT
    assert 'html[data-theme] #sidebar[hidden]' in STYLE


def test_rotation_resize_phone_and_desktop_paths_are_preserved():
    assert "function addMediaQueryChangeListener(query, listener)" in SCRIPT
    assert "addMediaQueryChangeListener(responsiveSidebarQuery" in SCRIPT
    assert 'query.addEventListener("change", listener)' in SCRIPT
    assert "query.addListener(listener)" in SCRIPT
    assert 'window.addEventListener("resize"' in SCRIPT
    assert 'window.addEventListener("orientationchange"' in SCRIPT
    assert "if (isMobileSidebarLayout() || !isPrimaryButton) return" in SCRIPT
    assert "@media (min-width: 1181px)" in (ROOT / "static" / "sidebar_polish.css").read_text(encoding="utf-8")


def test_transient_notice_lifetime_is_exactly_five_seconds_and_identity_safe():
    assert "const DEFAULT_TIMEOUT_MS = 5000" in NOTICE
    assert "const activeNotices = new WeakMap()" in NOTICE
    assert "active !== expected" in NOTICE
    assert "window.clearTimeout(active.timer)" in NOTICE
    assert "finish(surface, active)" in NOTICE


def test_notice_replacement_and_manual_close_clear_the_old_timer():
    show = NOTICE.split("function show(", 1)[1].split("window.VeyroNoticeLifetime", 1)[0]
    assert "clear(surface);" in show
    assert 'className = "veyro-notice-dismiss"' in show
    assert 'addEventListener("click", function () { finish(surface); })' in show
    assert "clear(surface);" in NOTICE.split("function finish", 1)[1].split("function arm", 1)[0]


def test_notice_clear_without_state_and_repeated_clear_are_safe():
    clear = NOTICE.split("function clear(surface)", 1)[1].split("function finish", 1)[0]
    assert "const active = activeNotices.get(surface);" in clear
    assert "if (!active) return;" in clear
    assert clear.index("if (!active) return;") < clear.index("active.timer")
    assert "active?.timer !== null" not in clear


def test_runtime_state_is_initialized_before_send_and_compact_bindings():
    send_binding = SCRIPT.index("sendBtn.onclick = handleSendButtonClick")
    for declaration in (
        "let askInFlight = false;",
        "let pendingTouchSendCompatibilityClick = false;",
        "let pendingMobileCompactPrimaryClick = false;",
        "let mobileCompactPrimaryGesture = null;",
        "let primaryComposerActionUpdateQueued = false;",
    ):
        assert SCRIPT.count(declaration) == 1
        assert SCRIPT.index(declaration) < send_binding
    assert SCRIPT.index("const MOBILE_COMPACT_PRIMARY_HOLD_MS = 300;") < send_binding


def test_prompt_startup_render_waits_for_its_authoritative_state():
    startup_call = SCRIPT.index("\nupdateGeneratePromptAvailability();\n")
    assert SCRIPT.index("const PROMPT_GENERATION_TRIVIAL_INPUTS") < startup_call
    assert SCRIPT.index("let composerAttachments = [];") < startup_call


def test_icon_motion_arrow_branch_uses_local_icon_class_names():
    motion = ICON_MOTION.split("function motionFor(icon, control)", 1)[1].split("function durationFor", 1)[0]
    assert 'const names = icon.getAttribute("class") || "";' in motion
    assert "/left/.test(names)" in motion


def test_send_binding_and_compact_gesture_handlers_remain_installed():
    binding = SCRIPT.split("if (sendBtn) {", 1)[1].split("if (input) {", 1)[0]
    assert "sendBtn.onclick = handleSendButtonClick;" in binding
    for handler in (
        "handleSendButtonPointerDown",
        "handleMobileCompactPrimaryPointerMove",
        "handleMobileCompactPrimaryPointerUp",
        "cancelMobileCompactPrimaryGesture",
        "handleMobileCompactPrimaryKeydown",
    ):
        assert handler in binding


def test_workspace_script_dependency_order_is_single_and_stable():
    assets = ("notice_lifetime.js", "script_v2.js", "speech_to_text.js", "icon_motion.js")
    positions = [TEMPLATE.index(asset) for asset in assets]
    assert positions == sorted(positions)
    for asset in assets:
        assert TEMPLATE.count(asset) == 1


def test_persistent_is_explicit_and_recoverable_surfaces_remain_transient():
    arm = NOTICE.split("function arm", 1)[1].split("function show", 1)[0]
    assert "if (!persistent)" in arm
    assert "persistent = false" in NOTICE
    for surface in ("attachmentError", "settingsError", "subscriptionError", "subscriptionLimitNotice"):
        assert f"surface: {surface}" in SCRIPT
    assert "persistent: true" not in SCRIPT


def test_reload_required_notice_is_explicit_persistent_and_refreshable():
    show = NOTICE.split("function show(", 1)[1].split("window.VeyroNoticeLifetime", 1)[0]
    assert "reloadRequired = false" in show
    assert "const noticePersistent = reloadRequired || persistent" in show
    assert 'label: "Refresh"' in show
    assert 'ariaLabel: "Refresh Veyro"' in show
    assert "window.location.reload()" in show
    assert 'surface.dataset.noticeReloadRequired = "true"' in show
    assert '.veyro-notice-surface[data-notice-reload-required="true"]' in STYLE
    assert ".veyro-notice-action" in STYLE


def test_successful_ask_contract_mismatch_is_the_reload_required_runtime_path():
    send = function("sendMessage(options = {})", "showChatActionMenu(chatItem, chatButton, includeDelete = false)")
    assert "if (!res.ok)" in send
    assert "const successContractIsUsable" in send
    for field in ("data.reply", "data.conversation_id", "data.user_message_id", "data.assistant_message_id"):
        assert field in send
    blocking = send.split("if (!successContractIsUsable)", 1)[1].split("if (isPersistedDatabaseId", 1)[0]
    assert "{ reloadRequired: true }" in blocking
    assert "Retrying could duplicate the send" in blocking
    assert "reloadRequired" not in send.split("if (!res.ok)", 1)[1].split("const successContractIsUsable", 1)[0]


def test_reload_action_does_not_change_default_transient_notice_semantics():
    arm = NOTICE.split("function arm", 1)[1].split("function show", 1)[0]
    assert "const DEFAULT_TIMEOUT_MS = 5000" in NOTICE
    assert "if (!persistent)" in arm
    assert "reloadRequired = false" in NOTICE
    assert "persistent = false" in NOTICE


def test_existing_popup_paths_share_the_lifetime_controller():
    assert "VeyroNoticeLifetime?.arm(skillsPanel" in SCRIPT
    assert "showVeyroNotice({" in SCRIPT
    assert "window.VeyroNoticeLifetime.show" in SPEECH
    assert "window.VeyroNoticeLifetime.show" in ADMIN
    assert "skillsPanelNoticeTimer" not in SCRIPT
    assert "subscriptionLimitNoticeTimer" not in SCRIPT


def test_compact_auxiliaries_move_to_one_stack_and_normal_homes_are_retained():
    placement = function("syncComposerNoticePlacement()", "compactTextareaHasMultipleVisualLines()")
    state_placement = function("syncComposerStatePlacement()", "updateCompactComposerAuxHeight()")
    assert 'id="compactComposerAuxStack"' in TEMPLATE
    assert 'id="composerNoticeLane"' in TEMPLATE
    assert 'id="composerStateLane"' in TEMPLATE
    assert "composerNoticeHomes" in SCRIPT
    assert "composerNoticeLane.appendChild(surface)" in placement
    assert "marker.parentNode?.insertBefore(surface, marker)" in placement
    assert "composerStateHomes" in SCRIPT
    assert "composerStateLane.appendChild(surface)" in state_placement
    assert "marker.parentNode?.insertBefore(surface, marker)" in state_placement
    assert 'document.documentElement.dataset.composerMode === "compact"' in placement
    lane = COMPACT.split("/* Normal keeps every existing surface", 1)[1].split("/* Measured 2+ visual lines", 1)[0]
    assert "position: absolute" not in lane
    assert "transform: translateX" not in lane
    assert "margin: 0 auto" in lane
    assert ".composer-state-lane" in lane

    attachment_position = TEMPLATE.index('id="composerAttachmentLane"')
    notice_position = TEMPLATE.index('id="composerNoticeLane"')
    state_position = TEMPLATE.index('id="composerStateLane"')
    composer_position = TEMPLATE.index('class="input-box"')
    assert attachment_position < notice_position < state_position < composer_position


def test_compact_notice_lane_covers_desktop_mobile_and_tablet_without_send_overlap():
    lane = COMPACT.split("/* Normal keeps every existing surface", 1)[1].split("/* Measured 2+ visual lines", 1)[0]
    assert "padding: 0 calc(var(--compact-action-size) + var(--compact-island-gap)) 8px 0" in lane
    assert "pointer-events: none" in lane
    assert "pointer-events: auto" in lane
    assert "--compact-composer-aux-height" in COMPACT
    assert "--compact-local-attachment-clearance" not in COMPACT
    assert "--compact-local-notice-clearance" not in COMPACT
    measure = function("updateCompactComposerAuxHeight()", "compactTextareaHasMultipleVisualLines()")
    assert "getBoundingClientRect().height" in measure
    assert 'root.style.setProperty("--compact-composer-aux-height"' in measure
    assert "@media (min-width: 769px)" in COMPACT
    assert "@media (max-width: 768px)" in COMPACT
    assert "@media (min-width: 769px) and (max-width: 1180px)" in STYLE


def test_every_known_compact_composer_auxiliary_has_an_upper_stack_path():
    notice_homes = SCRIPT.split("const composerNoticeHomes = [", 1)[1].split("]", 1)[0]
    state_homes = SCRIPT.split("const composerStateHomes = [", 1)[1].split("]", 1)[0]
    for surface in ("promptGenerationHint", "attachmentError", 'document.getElementById("speechStatus")'):
        assert surface in notice_homes
    for surface in ("editResendNotice", "selectedContextChip", "mediaComposerMode"):
        assert surface in state_homes

    stack = TEMPLATE.split('id="compactComposerAuxStack"', 1)[1].split('class="input-box"', 1)[0]
    for surface_id in (
        "promptGenerationUtility",
        "composerAttachmentLane",
        "composerNoticeLane",
        "composerStateLane",
    ):
        assert f'id="{surface_id}"' in stack

    assert "composerAttachmentLane.appendChild(imagePreview)" in SCRIPT
    assert "syncComposerNoticePlacement();" in function("renderInterfacePreferences()", "normaliseInterfaceSize(value)")
    assert "syncComposerStatePlacement();" in function("renderInterfacePreferences()", "normaliseInterfaceSize(value)")
    assert '.bottom .attach-menu {' in COMPACT
    assert '.bottom .response-mode-popover {' in COMPACT
    assert "var(--compact-composer-aux-height, 0px)" in COMPACT


def test_compact_attachment_preview_moves_to_a_reserved_lane_and_normal_restores_home():
    placement = function("syncComposerAttachmentPlacement()", "compactTextareaHasMultipleVisualLines()")
    assert 'id="composerAttachmentLane"' in TEMPLATE
    assert "composerAttachmentHome" in SCRIPT
    assert "composerAttachmentLane.appendChild(imagePreview)" in placement
    assert "composerAttachmentHome.parentNode?.insertBefore(imagePreview, composerAttachmentHome)" in placement
    assert "syncComposerAttachmentPlacement();" in function("renderInterfacePreferences()", "normaliseInterfaceSize(value)")

    lane = COMPACT.split("/* Compact attachments use a real stack row", 1)[1].split("/* Compact notice and state lanes", 1)[0]
    assert ".composer-attachment-lane:not([hidden])" in lane
    stack = COMPACT.split("html[data-composer-mode=\"compact\"] .compact-composer-aux-stack {", 1)[1].split("}", 1)[0]
    assert "calc(var(--compact-action-size) + var(--compact-island-gap))" in stack
    assert "flex-wrap: nowrap" in lane
    assert "overflow-x: auto" in lane
    assert "pointer-events: auto" in lane
    assert "composerAttachmentLane.hidden = !composerAttachments.length" in SCRIPT


def test_multiline_trigger_uses_only_real_text_and_rendered_textarea_height():
    measured = function("compactTextareaHasMultipleVisualLines()", "updateCompactComposerExpansion()")
    assert "input.scrollHeight - padding > lineHeight + 1" in measured
    assert "window.getComputedStyle(input)" in measured
    assert "|| !input.value" in measured
    input_handler = SCRIPT.split(
        'input.addEventListener("input", function () {\n\n        closeMessageActionMenu();', 1
    )[1].split("});", 1)[0]
    assert "updateCompactComposerExpansion();" in input_handler


def test_single_line_grid_stays_intact_and_expanded_state_is_reversible():
    assert "grid-template-columns:" in COMPACT
    assert 'classList.toggle("is-compact-expanded", expanded)' in SCRIPT
    assert 'dataset.compactExpanded = String(expanded)' in SCRIPT
    assert 'document.documentElement.dataset.composerMode !== "compact"' in SCRIPT


def test_composer_expansion_reconciliation_is_idempotent_across_modes():
    update = function("updateCompactComposerExpansion()", "// Device-local wellbeing timing only")
    mode_guard = update.index('document.documentElement.dataset.composerMode !== "compact"')
    assert update.index('classList.remove("is-compact-expanded")') < mode_guard
    assert update.index('dataset.compactExpanded = "false"') < mode_guard
    assert update.index('input.style.height = "auto"') < mode_guard
    assert 'if (input?.value) input.style.height = `${input.scrollHeight}px`' in update
    assert 'if (expanded && input)' in update


def test_media_mode_reconciles_from_textarea_value_not_auxiliary_visibility():
    renderer = function("renderMediaComposerMode()", "resetComposerMediaMode()")
    measured = function("compactTextareaHasMultipleVisualLines()", "updateCompactComposerExpansion()")
    assert "mediaComposerMode.hidden = !active" in renderer
    assert "input.placeholder = active" in renderer
    assert "updateCompactComposerExpansion();" in renderer
    assert "mediaComposerMode" not in measured
    assert "composerInputBox" not in measured


def test_desktop_expanded_layout_has_writing_row_bottom_tools_and_send_island():
    expanded = COMPACT.split("/* Measured 2+ visual lines", 1)[1]
    desktop = expanded.split("@media (min-width: 769px)", 1)[1].split("@media (max-width: 768px)", 1)[0]
    assert ".input-box.is-compact-expanded > #message" in desktop
    assert "width: 100%" in desktop
    assert ".input-box.is-compact-expanded > .input-toolbar" in desktop
    assert "margin-left: auto" in desktop
    assert ".mobile-compact-action-cluster" in desktop
    assert "position: absolute !important" in desktop
    assert "bottom: 0" in desktop


def test_mobile_expanded_layout_keeps_only_plus_and_mode_permanent():
    mobile = COMPACT.split("/* Measured 2+ visual lines", 1)[1].split("@media (max-width: 768px)", 1)[1]
    phone_base = COMPACT.split("/* Phone Compact is a single composer system", 1)[1].split("@media (max-width: 360px)", 1)[0]
    assert ".input-box.is-compact-expanded > #message" in mobile
    assert ".input-box.is-compact-expanded .left-tools" in mobile
    assert ".input-box.is-compact-expanded #responseModeControl" in mobile
    assert "#visionBtn" in phone_base and "#micBtn" in phone_base
    assert "display: none !important" in phone_base
    assert "bottom: 0" in mobile


def test_long_text_attachments_gap_and_horizontal_bounds_are_preserved():
    assert "max-height: 120px" in COMPACT
    assert "max-height: 88px" in COMPACT
    assert ".attachment-preview" in COMPACT
    assert "box-sizing: border-box" in COMPACT.split("/* Measured 2+ visual lines", 1)[1]
    assert "inset: 0 calc(var(--desktop-compact-action-size) + var(--desktop-compact-island-gap)) 0 0" in COMPACT
    assert "inset: 0 calc(var(--mobile-compact-action-size) + var(--mobile-compact-island-gap)) 0 0" in COMPACT


def test_response_menu_rows_are_structurally_non_overlapping_for_every_theme():
    menu = STYLE.split(".message-action-menu {", 1)[1].split(".message-action-menu-scrim", 1)[0]
    list_layout = STYLE.split(".message-action-menu-list {", 1)[1].split(".message-action-menu-row", 1)[0]
    row = STYLE.split(".message-action-menu-row {", 1)[1].split(".message-action-menu-scrim", 1)[0]
    builder = function("showMessageActionMenu(anchor, actions, options = {})", "setupMobileUserLongPress")
    assert "display: block" in menu
    assert "display: block" in list_layout
    assert "display: grid" not in list_layout
    assert "min-height: 44px" in row
    assert "position: static" in row
    assert 'row.className = "message-action-menu-row message-action-menu-item"' in builder
    assert 'row.setAttribute("role", "menuitem")' in builder
    assert 'icon.className = `message-action-menu-icon fa-${action.icon}`' in builder
    assert 'icon.setAttribute("aria-hidden", "true")' in builder
    assert 'label.className = "message-action-menu-label"' in builder
    assert "row.appendChild(icon)" in builder
    assert "row.appendChild(label)" in builder
    assert "list.appendChild(row)" in builder
    assert "inspectMessageActionMenuGeometry(menu)" in builder


def test_response_menu_wrapper_uses_the_opaque_theme_surface_without_parent_opacity():
    base = STYLE.split(".message-action-menu {", 1)[1].split("}", 1)[0]
    assert "background: var(--response-dialog-surface, #1b2638)" in base
    assert "opacity:" not in base
    assert STYLE.count("background: var(--response-dialog-surface") >= 7
    phone_light = STYLE.split("PHONE-ONLY COMPOSER / MESSAGE MENU REGRESSION FIXES", 1)[1]
    phone_light = phone_light.split('html[data-theme="light"] .message-action-menu {', 1)[1].split("}", 1)[0]
    assert "background: var(--response-dialog-surface, #f8fbff)" in phone_light
    assert "linear-gradient" not in phone_light
    assert "var(--glass-alpha" not in phone_light


def test_mic_and_safari_safe_plus_contracts_remain_present():
    assert "speechOperationId" in SPEECH
    for name in ("pauseSpeechToText", "resumeSpeechToText", "cancelSpeechToText"):
        assert name in SPEECH
    assert "#attachBtn .composer-tools-glyph-h" in COMPACT
    assert "#attachBtn .composer-tools-glyph-v" in COMPACT
    assert "#attachBtn :is(\n        .composer-tools-glyph-h" not in COMPACT
    assert 'data-mobile-compact-quick-action="speech"' in TEMPLATE


def test_relevant_assets_are_bumped_once():
    assert "style_v2.css', v='final-ui-v6'" in TEMPLATE
    assert "script_v2.js', v='final-ui-v10'" in TEMPLATE
    assert "composer_compact.css', v='composer-islands-v21'" in TEMPLATE
    assert "speech_to_text.js', v='live-transcription-v14'" in TEMPLATE
    assert "notice_lifetime.js', v='notice-v3'" in TEMPLATE
    assert "icon_motion.js', v='one-shot-v2'" in TEMPLATE
