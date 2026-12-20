import re
from pathlib import Path

import tinycss2


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
LOGIN_TEMPLATE = (ROOT / "templates" / "login.html").read_text(encoding="utf-8")
REGISTER_TEMPLATE = (ROOT / "templates" / "register.html").read_text(encoding="utf-8")
SCRIPT = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
APPEARANCE = (ROOT / "static" / "appearance.js").read_text(encoding="utf-8")
STYLE = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
THEME_CSS = (ROOT / "static" / "monochrome_theme.css").read_text(encoding="utf-8")
VOICE_CSS = (ROOT / "static" / "voice_mode.css").read_text(encoding="utf-8")


def test_appearance_theme_selector_exposes_system_and_all_four_named_themes():
    assert re.findall(r'data-theme-choice="([^"]+)"', TEMPLATE) == [
        "system",
        "dark",
        "light",
        "glass",
        "monochrome",
    ]
    assert '<span>System</span>' in TEMPLATE
    assert "Black &amp; White" in TEMPLATE
    assert "monochrome_theme.css" in TEMPLATE


def test_monochrome_asset_is_loaded_once_with_the_current_cache_key():
    for template in (TEMPLATE, LOGIN_TEMPLATE, REGISTER_TEMPLATE):
        assert template.count("monochrome_theme.css") == 1
        assert "monochrome-v3" in template


def test_monochrome_selection_uses_existing_persistence_and_root_attributes():
    assert TEMPLATE.index("appearance.js") < TEMPLATE.index("style_v2.css")
    assert '["system", "dark", "light", "glass", "monochrome"]' in APPEARANCE
    assert "root.dataset.themePreference = preference" in APPEARANCE
    assert "root.dataset.theme = resolvedTheme" in APPEARANCE
    assert 'const themeKey = "veyro-theme"' in APPEARANCE
    assert "persist(themeKey, preference)" in APPEARANCE
    assert "VeyroAppearance.applyTheme(theme, persist)" in SCRIPT


def test_auth_surfaces_restore_the_persisted_monochrome_theme():
    for template in (LOGIN_TEMPLATE, REGISTER_TEMPLATE):
        assert '["system", "dark", "light", "glass", "monochrome"].includes(theme)' in template
        assert 'preference === "system"' in template
        assert "monochrome_theme.css" in template


def test_theme_uses_neutral_tokens_without_a_global_visual_filter():
    root_scope = THEME_CSS.split('html[data-theme="monochrome"] {', 1)[1].split("}", 1)[0]

    assert "--surface-bg: #090909" in root_scope
    assert "--surface-text: #f7f7f7" in root_scope
    assert "--surface-control: #1d1d1d" in root_scope
    assert "--workspace-bg: #111111" in root_scope
    assert "--accent-color: #f4f4f4 !important" in root_scope
    grayscale_scopes = [
        scope.strip()
        for scope in re.findall(r"([^{}]+)\{[^{}]*grayscale\(", THEME_CSS)
    ]
    assert grayscale_scopes == [
        'html[data-theme="monochrome"] .veyro-voice-orb__image'
    ]
    assert "invert(" not in THEME_CSS
    assert "\n:root {" not in THEME_CSS

    for match in re.finditer(r"#([0-9a-fA-F]{6})", THEME_CSS):
        red, green, blue = (match.group(1)[index:index + 2] for index in (0, 2, 4))
        if red != green or green != blue:
            line = THEME_CSS[:match.start()].count("\n") + 1
            assert match.group(0).lower() == "#4f8cff", f"colored literal on line {line}"

    for match in re.finditer(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", THEME_CSS):
        red, green, blue = match.groups()
        assert red == green == blue


def test_existing_accent_preference_drives_approved_monochrome_islands():
    assert 'const accentKey = "veyro-accent"' in APPEARANCE
    assert 'persist(accentKey, accent)' in APPEARANCE
    assert 'root.style.setProperty("--send-accent-color", accent)' in APPEARANCE
    assert "monochrome-accent" not in SCRIPT

    for selector in (
        ".new-chat-btn",
        "#skillsNav.menu-item.active",
        ".sidebar .recent-chat.active",
        ".sidebar-account-avatar, .settings-account-avatar",
        ".message.user .user-message-text-bubble",
    ):
        selector_scope = THEME_CSS.split(selector, 1)[1].split("}", 1)[0]
        assert "var(--send-accent-color, #4f8cff)" in selector_scope


def test_send_uses_saved_accent_while_voice_and_other_composer_controls_remain_neutral():
    assert 'html[data-theme="monochrome"] .bottom .send-btn' in THEME_CSS
    assert "--accent-color: var(--send-accent-color, #4f8cff)" in THEME_CSS
    assert 'root.style.setProperty("--send-accent-foreground", accentForeground(accent, hover))' in APPEARANCE
    assert "color: var(--send-accent-foreground, #ffffff)" in THEME_CSS
    assert '.send-btn[data-primary-action="voice"]' in THEME_CSS
    voice_scope = THEME_CSS.split('.send-btn[data-primary-action="voice"] {', 1)[1].split("}", 1)[0]
    assert "var(--send-accent-color" not in voice_scope
    assert "background: #242424" in voice_scope
    assert 'html[data-theme="monochrome"] .bottom :is(' in THEME_CSS
    for control in ("#attachBtn", "#micBtn", "#visionBtn", "#responseModeButton", "#pluginBtn"):
        assert control in THEME_CSS


def test_non_send_accent_backed_controls_have_a_readable_monochrome_pair():
    contrast_scope = THEME_CSS.split("Accent-backed controls need their own contrast pair", 1)[1].split(
        'html[data-theme="monochrome"] :is(\n    .chat-input-modal,', 1
    )[0]
    for selector in (
        ".chat-input-modal-save",
        ".settings-profile-save",
        ".subscription-primary-button",
        ".break-reminder-primary",
        ".subscription-limit-primary",
        ".media-generation-submit",
        ".report-response-actions button:last-child",
        ".settings-voice-options button.is-active",
    ):
        assert selector in contrast_scope
    assert ".new-chat-btn" not in contrast_scope
    assert "background: var(--monochrome-primary-bg)" in contrast_scope
    assert "color: var(--monochrome-primary-text)" in contrast_scope

    toggle_css = (ROOT / "static" / "liquid_toggle.css").read_text(encoding="utf-8")
    thumb = toggle_css.split(".liquid-toggle-thumb {", 1)[1].split("}", 1)[0]
    assert "background: #fff;" in thumb
    assert "opacity: 1;" in thumb
    assert "background-color: var(--send-accent-color, var(--accent-color, #4f8cff));" in toggle_css


def test_independent_component_palettes_have_terminal_monochrome_overrides():
    for selector in (
        ".recent-chat-tag",
        ".image-lightbox",
        ".image-lightbox-action",
        ".chat-input-modal-icon",
        ".chat-input-modal-field:focus",
        ".report-response-overlay",
        ".attachment-error",
        ".utility-clock-face",
        ".utility-progress-ring, .utility-reminder-dial",
        ".utility-field",
        ".login-page .login-card",
        ".login-page .input-box:focus-within",
    ):
        assert selector in THEME_CSS

    assert ".media-generation-job:is(" in THEME_CSS
    for status in ("failed", "unavailable", "completed"):
        assert f'[data-status="{status}"]' in THEME_CSS
    assert '#visionBtn[data-speech-control="cancel"]' in THEME_CSS
    assert ")::before {" in THEME_CSS


def test_theme_stylesheet_does_not_own_responsive_geometry_or_overlay_stacking():
    layout_properties = (
        "display",
        "position",
        "inset",
        "z-index",
        "width",
        "height",
        "margin",
        "padding",
        "overflow",
        "transform",
    )
    for property_name in layout_properties:
        assert not re.search(rf"^\s*{re.escape(property_name)}\s*:", THEME_CSS, re.MULTILINE)


def test_voice_and_utility_presentations_have_monochrome_coverage():
    for selector in (
        ".utility-progress-ring",
        ".utility-reminder-dial",
        ".utility-clock-hand",
        ".calendar-day-selected",
    ):
        assert selector in THEME_CSS

    for selector in (
        ".voice-mode-panel",
        ".veyro-voice-orb",
        ".veyro-voice-plasma-1",
        ".voice-mode-record",
        ".voice-mode-mini",
        ".voice-mode-content::-webkit-scrollbar-thumb",
        ".voice-mode-privacy-note",
    ):
        assert selector in THEME_CSS

    assert 'html[data-theme="monochrome"] .voice-mode-overlay' in THEME_CSS
    assert 'html[data-theme="monochrome"] :is(.voice-mode-panel, .voice-mode-mini)' in THEME_CSS
    assert 'html[data-theme="monochrome"] .voice-mode-overlay[data-state="listening"] .voice-mode-record' in THEME_CSS


def test_identified_consistency_overrides_are_all_monochrome_scoped():
    identified_components = (
        ".status-subscription .status-dot",
        ".ask-veyro-selection-action",
        ".generate-prompt-btn",
        ".chat-input-modal-card",
        ".chat-delete-modal-confirm",
        ".subscription-panel-card",
        ".subscription-plan-card",
        ".subscription-select-button",
        ".voice-mode-panel",
        ".veyro-voice-orb",
        ".voice-mode-record",
        ".voice-mode-content::-webkit-scrollbar-thumb",
        ".voice-mode-mini",
    )
    rules = [
        (" ".join(tinycss2.serialize(rule.prelude).split()), tinycss2.serialize(rule.content))
        for rule in tinycss2.parse_stylesheet(THEME_CSS, skip_comments=True, skip_whitespace=True)
        if rule.type == "qualified-rule"
    ]

    for component in identified_components:
        selectors = [selector for selector, _ in rules if component in selector]
        assert selectors, f"missing monochrome override for {component}"
        assert all(selector.startswith('html[data-theme="monochrome"]') for selector in selectors)


def test_accidental_cross_theme_semantic_layer_was_removed():
    for token in (
        "--theme-modal-surface",
        "--theme-modal-border",
        "--theme-modal-backdrop",
        "--theme-focus-shadow",
        "--theme-danger-bg",
        "--voice-panel-surface",
        "--voice-glow",
    ):
        assert token not in STYLE
        assert token not in VOICE_CSS

    assert 'html[data-theme="dark"] .subscription-panel-card' in STYLE
    assert "--subscription-panel-bg: rgba(22, 29, 44, .98)" in STYLE
    assert 'html[data-theme="light"] .subscription-panel-card' in STYLE
    assert "--subscription-panel-bg: rgba(248, 251, 255, .98)" in STYLE
    assert 'html[data-theme="glass"] .subscription-panel-card' in STYLE
    assert "--subscription-panel-bg: rgba(246, 250, 255, .88)" in STYLE

    assert "background: rgba(0, 0, 0, 0.58)" in STYLE
    assert "background: rgba(0, 0, 0, 0.68)" in STYLE
    assert "background: #b83c45" in STYLE
    assert "background: #cf4b55" in STYLE


def test_non_monochrome_voice_keeps_its_independent_colored_palette():
    for original_color in (
        "rgba(124, 140, 255",
        "rgba(110, 231, 255",
        "rgba(180, 124, 255",
        "rgba(255, 115, 205",
        "rgba(255, 108, 205",
        "#80a8ff",
        "#5669cc",
    ):
        assert original_color in VOICE_CSS

    assert 'data-theme="monochrome"' not in VOICE_CSS
    for shared_palette_token in (
        "--voice-panel-surface",
        "--voice-control-surface",
        "--voice-ring",
        "--voice-glow",
        "--voice-orb-deep",
    ):
        assert shared_palette_token not in VOICE_CSS


def test_identified_controls_define_complete_monochrome_interaction_states():
    for selector in (
        ".ask-veyro-selection-action:is(:hover, :focus-visible)",
        ".ask-veyro-selection-action:active",
        ".generate-prompt-btn:is(:hover, :focus-visible):not(:disabled)",
        ".generate-prompt-btn:active:not(:disabled)",
        ".generate-prompt-btn:disabled",
        ".chat-input-modal-field:focus",
        ".subscription-current-button",
        ".subscription-select-button",
    ):
        assert selector in THEME_CSS

    for selector in (
        ".voice-mode-mini:focus-within",
        ".voice-mode-content::-webkit-scrollbar-thumb",
    ):
        assert selector in THEME_CSS
    assert ".voice-mode-close," in THEME_CSS
    assert "):is(:hover, :focus-visible)" in THEME_CSS


def test_theme_stylesheets_parse_without_css_errors():
    for stylesheet in (STYLE, THEME_CSS, VOICE_CSS):
        errors = [
            rule
            for rule in tinycss2.parse_stylesheet(stylesheet, skip_comments=True, skip_whitespace=True)
            if rule.type == "error"
        ]
        assert not errors


def test_relevant_routes_reference_the_neutral_brand_favicon():
    favicon = (ROOT / "static" / "favicon.svg").read_text(encoding="utf-8")
    for template in (TEMPLATE, LOGIN_TEMPLATE, REGISTER_TEMPLATE):
        assert "favicon.svg" in template
    assert 'viewBox="0 0 64 64"' in favicon
    assert '<path d="M13 15h11l8 25' in favicon


def test_user_message_and_sidebar_accent_treatments_keep_readable_text():
    approved_scope = THEME_CSS.split("Approved accent islands reuse", 1)[1].split(
        "Messages, markdown, attachments", 1
    )[0]
    assert "color: #ffffff" in approved_scope
    assert "color-mix(in srgb, var(--send-accent-color" in approved_scope
    assert ".recent-chat:not(.active):is(:hover, :focus-visible)" in approved_scope
    assert ".recent-chat:focus-visible" in approved_scope

    message_scope = THEME_CSS.split(
        'html[data-theme="monochrome"] .message.user .bubble:not(.user-message-shell)', 1
    )[1].split('html[data-theme="monochrome"] .message.ai .text', 1)[0]
    assert ".user-message-text-bubble" in message_scope
    assert "var(--send-accent-color, #4f8cff)" in message_scope
    assert "color: #ffffff" in message_scope


def test_existing_accent_picker_is_not_replaced_or_visually_masked():
    assert TEMPLATE.count('id="accentColorPicker"') == 1
    assert TEMPLATE.count('class="accent-swatch"') == 6
    assert 'aria-label="Red"' in TEMPLATE
    assert "saved(accentKey)" in APPEARANCE
    assert "persist(accentKey, accent)" in APPEARANCE
    assert 'html[data-theme="monochrome"] .accent-swatch' not in THEME_CSS
    assert 'html[data-theme="monochrome"] .accent-color-picker' not in THEME_CSS


def test_accent_is_confined_to_approved_islands_and_other_themes_are_not_targeted():
    assert "--accent-color: #f4f4f4 !important" in THEME_CSS
    for existing_theme in ("dark", "light", "glass", "system"):
        assert f'data-theme="{existing_theme}"' not in THEME_CSS
    assert "\n:root {" not in THEME_CSS

    for selector in (
        ".bottom :is(\n    #attachBtn",
        ".utility-widget",
        ".report-response-dialog, .response-source-item",
    ):
        scope = THEME_CSS.split(selector, 1)[1].split("}", 1)[0]
        assert "var(--send-accent-color" not in scope

    assert "var(--send-accent-color" not in VOICE_CSS

    accent_selectors = {
        " ".join(tinycss2.serialize(rule.prelude).split())
        for rule in tinycss2.parse_stylesheet(THEME_CSS, skip_comments=True, skip_whitespace=True)
        if rule.type == "qualified-rule" and "--send-accent-color" in tinycss2.serialize(rule.content)
    }
    assert accent_selectors == {
        'html[data-theme="monochrome"] :is( .settings-nav-item.is-active, .appearance-theme-option.active, .interface-segmented button[aria-pressed="true"] )',
        'html[data-theme="monochrome"] .new-chat-btn',
        'html[data-theme="monochrome"] .new-chat-btn:is(:hover, :focus-visible)',
        'html[data-theme="monochrome"] #skillsNav.menu-item.active',
        'html[data-theme="monochrome"] #skillsNav.menu-item:is(:hover, :focus-visible)',
        'html[data-theme="monochrome"] .sidebar .recent-chat:not(.active):is(:hover, :focus-visible)',
        'html[data-theme="monochrome"] .sidebar .recent-chat.active, html[data-theme="monochrome"] .sidebar .recent-chat.active:hover',
        'html[data-theme="monochrome"] .sidebar .recent-chat:focus-visible',
        'html[data-theme="monochrome"] :is(.sidebar-account-avatar, .settings-account-avatar)',
        'html[data-theme="monochrome"] .message.user .bubble:not(.user-message-shell), html[data-theme="monochrome"] .message.user .user-message-text-bubble',
        'html[data-theme="monochrome"] .bottom .send-btn:is( [data-primary-action="send"], [data-primary-action="media"], [data-primary-action="sending"], [data-primary-action="recording"], [data-primary-action="finalizing"], .is-sending, .is-sent )',
        'html[data-theme="monochrome"][data-composer-mode="compact"] .bottom #sendBtn:is( [data-primary-action="send"], [data-primary-action="media"], [data-primary-action="sending"], [data-primary-action="recording"], [data-primary-action="finalizing"], .is-sending, .is-sent )::before',
    }
