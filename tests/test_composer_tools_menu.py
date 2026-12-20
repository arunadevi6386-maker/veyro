"""Grouped composer tools menu and synchronized toggle-state contracts."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
SCRIPT = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
COMPACT_CSS = (ROOT / "static" / "composer_compact.css").read_text(encoding="utf-8")
APPEARANCE_TOKENS = (ROOT / "static" / "appearance_tokens.css").read_text(encoding="utf-8")


def tools_menu_markup():
    return TEMPLATE.split('id="attachMenu"', 1)[1].split("</main>", 1)[0]


def test_tools_menu_has_three_ordered_non_action_section_labels():
    menu = tools_menu_markup()
    labels = (
        'id="attachMenuAttachLabel" class="attach-menu-section-label">Attach</div>',
        'id="attachMenuCreateLabel" class="attach-menu-section-label">Create</div>',
        'id="attachMenuPluginsLabel" class="attach-menu-section-label">Tools &amp; Plugins</div>',
    )
    assert all(label in menu for label in labels)
    assert [menu.index(label) for label in labels] == sorted(menu.index(label) for label in labels)
    assert menu.count('class="attach-menu-section" role="group"') == 4
    assert 'aria-label="Generate image or video" data-attach-media hidden' in menu


def test_attach_create_and_plugins_groups_contain_existing_real_actions():
    menu = tools_menu_markup()
    attach_group = menu.split('id="attachMenuAttachLabel"', 1)[1].split(
        'id="attachMenuCreateLabel"', 1
    )[0]
    create_group = menu.split('id="attachMenuCreateLabel"', 1)[1].split(
        'id="attachMenuPluginsLabel"', 1
    )[0]
    plugins_group = menu.split('id="attachMenuPluginsLabel"', 1)[1]
    for action_id in ("attachImage", "attachDocument", "attachCamera"):
        assert f'id="{action_id}"' in attach_group
    for action_id in ("attachGenerateMedia", "generateImage", "generateVideo", "generateVideoWithVoice"):
        assert f'id="{action_id}"' in create_group
    assert 'id="attachPlugins"' in plugins_group
    assert "Plugins &amp; Skills" in plugins_group
    assert 'role="menuitem"' in plugins_group


def test_plugins_menu_item_routes_to_the_existing_skills_panel():
    handler = SCRIPT.split("if (attachPlugins)", 1)[1].split("let composerAttachments", 1)[0]
    assert "closeAttachMenu({ restoreFocus: true });" in handler
    assert "openSkillsPanel(attachBtn);" in handler
    assert "function openSkillsPanel(trigger," in SCRIPT
    assert "if (skillsNav) skillsNav.addEventListener" in SCRIPT
    assert "if (pluginBtn) pluginBtn.addEventListener" in SCRIPT


def test_menu_show_class_is_the_only_open_state_and_drives_button_semantics():
    state_scope = SCRIPT.split("function isAttachMenuOpen()", 1)[1].split(
        "// ATTACH IMAGE", 1
    )[0]
    assert 'classList.contains("show")' in state_scope
    assert 'classList.toggle("show", Boolean(open))' in state_scope
    assert 'classList.toggle("is-menu-open", open)' in state_scope
    assert 'setAttribute("aria-expanded", String(open))' in state_scope
    assert 'open ? "Close tools" : "Open tools"' in state_scope
    assert 'setAttribute("aria-hidden", String(!open))' in state_scope
    assert SCRIPT.count('attachMenu.classList.toggle("show"') == 1
    assert 'attachMenu.classList.remove("show")' not in SCRIPT


def test_escape_outside_click_and_every_action_close_through_one_path():
    escape_scope = SCRIPT.split('if (event.key !== "Escape" || !isAttachMenuOpen())', 1)[1][:180]
    assert "closeAttachMenu({ restoreFocus: true });" in escape_scope

    outside_scope = SCRIPT.split('document.addEventListener("click", function (e)', 1)[1][:420]
    assert "!attachMenu.contains(e.target)" in outside_scope
    assert "!attachBtn.contains(e.target)" in outside_scope
    assert "closeAttachMenu();" in outside_scope

    for handler in ("attachImage.onclick", "attachDocument.onclick", "attachCamera.onclick"):
        assert "closeAttachMenu();" in SCRIPT.split(handler, 1)[1][:240]
    media_scope = SCRIPT.split("function enterMediaComposerMode(mode)", 1)[1][:420]
    assert "closeAttachMenu();" in media_scope


def test_plus_to_x_motion_is_state_driven_without_touching_icon_motion():
    button = TEMPLATE.split('id="attachBtn"', 1)[1].split("</button>", 1)[0]
    assert 'class="composer-tools-glyph" aria-hidden="true"' in button
    assert 'class="composer-tools-glyph-h"' in button
    assert 'class="composer-tools-glyph-v"' in button
    assert 'data-icon-motion="off"' in TEMPLATE
    assert '#attachBtn .composer-tools-glyph' in COMPACT_CSS
    assert "transform: rotate(0deg) scale(1);" in COMPACT_CSS
    assert "transition: transform 420ms" in COMPACT_CSS
    assert '#attachBtn .composer-tools-glyph-h,' in COMPACT_CSS
    assert '#attachBtn .composer-tools-glyph-v {' in COMPACT_CSS
    glyph_css = COMPACT_CSS.split('#attachBtn .composer-tools-glyph {', 1)[1].split(
        '#attachBtn:is(.is-menu-open', 1
    )[0]
    assert "::before" not in glyph_css
    assert "::after" not in glyph_css
    assert "content:" not in glyph_css
    assert "display: block;" in glyph_css
    assert "z-index: 1;" in glyph_css
    assert "background: currentColor;" in glyph_css
    assert '#attachBtn:is(.is-menu-open, [aria-expanded="true"]) .composer-tools-glyph' in COMPACT_CSS
    assert "transform: rotate(45deg) scale(1) !important;" in COMPACT_CSS
    reduced = COMPACT_CSS.split("@media (prefers-reduced-motion: reduce)", 1)[1]
    assert '#attachBtn .composer-tools-glyph' in reduced
    assert "transition: none !important;" in reduced


def test_mobile_compact_plus_has_an_explicit_safari_safe_visible_baseline():
    mobile = COMPACT_CSS.split("@media (max-width: 768px)", 2)[2]
    attach = mobile.split(
        'html[data-composer-mode="compact"] .bottom #attachBtn {', 1
    )[1].split("}", 1)[0]
    glyph = mobile.split(
        'html[data-composer-mode="compact"] .bottom #attachBtn .composer-tools-glyph {', 1
    )[1].split("}", 1)[0]
    bar_selector = (
        'html[data-composer-mode="compact"] .bottom #attachBtn .composer-tools-glyph-h,\n'
        '    html[data-composer-mode="compact"] .bottom #attachBtn .composer-tools-glyph-v {'
    )
    bars = mobile.split(bar_selector, 1)[1].split("}", 1)[0]

    assert "color: var(--surface-muted, #aeb9d0);" in attach
    for declaration in (
        "z-index: 2;",
        "display: block;",
        "visibility: visible;",
        "opacity: 1;",
        "color: inherit;",
    ):
        assert declaration in glyph
    for declaration in (
        "position: absolute;",
        "z-index: 1;",
        "top: 50%;",
        "left: 50%;",
        "display: block;",
        "visibility: visible;",
        "width: 15px;",
        "height: 1.75px;",
        "opacity: 1;",
        "border-radius: 999px;",
        "background-color: currentColor;",
        "transform: translate(-50%, -50%);",
        "transform-origin: center;",
    ):
        assert declaration in bars
    normalized_css = " ".join(COMPACT_CSS.split())
    assert (
        "#attachBtn :is( .composer-tools-glyph-h, .composer-tools-glyph-v )"
        not in normalized_css
    )
    assert "composer-islands-v21" in TEMPLATE


def test_mobile_compact_plus_baseline_covers_standard_iphone_widths():
    mobile_breakpoint = 768
    standard_iphone_widths = (375, 390, 393, 414, 430)
    assert all(width <= mobile_breakpoint for width in standard_iphone_widths)
    assert "@media (max-width: 768px)" in COMPACT_CSS
    mobile = COMPACT_CSS.split("@media (max-width: 768px)", 2)[2]
    for bar in ("composer-tools-glyph-h", "composer-tools-glyph-v"):
        assert f'#attachBtn .{bar}' in mobile
    assert "@media (max-width: 360px)" not in mobile.split(
        '#attachBtn .composer-tools-glyph-v {', 1
    )[0]


def test_tools_menu_is_anchored_to_button_without_viewport_coordinates():
    anchor = TEMPLATE.split('class="composer-tools-anchor"', 1)[1].split(
        'id="pluginBtn"', 1
    )[0]
    assert anchor.index('id="attachBtn"') < anchor.index('id="attachMenu"')
    assert "position: relative;" in COMPACT_CSS.split(".composer-tools-anchor", 1)[1].split("}", 1)[0]
    menu_css = COMPACT_CSS.split(".attach-menu {", 1)[1].split("}", 1)[0]
    assert "position: absolute !important;" in menu_css
    assert "bottom: calc(100% + 10px) !important;" in menu_css
    assert "left: 0 !important;" in menu_css
    assert "transform: none !important;" in menu_css
    assert "50%" not in menu_css
    assert "position: fixed" not in menu_css


def test_grouped_menu_is_responsive_and_normal_composer_handlers_remain():
    assert "max-height: min(520px, calc(100dvh - 32px)) !important;" in COMPACT_CSS
    assert "overflow-y: auto !important;" in COMPACT_CSS
    mobile = COMPACT_CSS.split("@media (max-width: 768px)", 1)[1]
    assert ".attach-menu" in mobile
    assert "calc(100vw - 24px)" in mobile
    assert "min-height: 44px;" in mobile
    for handler in ("attachBtn.onclick", "attachImage.onclick", "attachDocument.onclick", "attachCamera.onclick"):
        assert handler in SCRIPT
    for control_id in ("message", "responseModeControl", "visionBtn", "micBtn", "sendBtn"):
        assert TEMPLATE.count(f'id="{control_id}"') == 1


def test_tools_menu_material_uses_resolved_theme_tokens():
    themed = COMPACT_CSS.split("html[data-theme] .attach-menu {", 1)[1].split("}", 1)[0]
    for token in (
        "var(--workspace-border)",
        "var(--surface-text)",
        "var(--workspace-row-bg)",
        "var(--glass-shadow)",
        "var(--workspace-scrollbar-thumb)",
    ):
        assert token in themed
    assert "linear-gradient" not in themed
    assert "#2b2b2b" not in themed
    assert "#f5f7f9" not in themed
    assert 'html[data-theme="glass"] .attach-menu' in COMPACT_CSS
    hover = COMPACT_CSS.split("html[data-theme] .attach-menu .attach-item:hover", 1)[1].split("}", 1)[0]
    assert "var(--surface-control-hover)" in hover
    assert "gradient" not in hover

    for theme in ("dark", "light"):
        resolved_theme = APPEARANCE_TOKENS.split(f'html[data-theme="{theme}"] {{', 1)[1].split("}", 1)[0]
        for variable in (
            "--surface-text:",
            "--surface-muted:",
            "--surface-control-hover:",
            "--workspace-row-bg:",
            "--workspace-border:",
        ):
            assert variable in resolved_theme
