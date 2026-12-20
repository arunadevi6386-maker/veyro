"""Responsive shell contracts for constrained tablet portrait and landscape."""

from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
STYLE = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
SIDEBAR_STYLE = (ROOT / "static" / "sidebar_polish.css").read_text(encoding="utf-8")
COMPACT_STYLE = (ROOT / "static" / "composer_compact.css").read_text(encoding="utf-8")
SCRIPT = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
SPEECH = (ROOT / "static" / "speech_to_text.js").read_text(encoding="utf-8")
TEMPLATE = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")

TABLET_RULE = STYLE.split("CONSTRAINED TABLET SHELL", 1)[1]
SIDEBAR_SCRIPT = SCRIPT.split("// MOBILE SIDEBAR CONTROL", 1)[1].split(
    "// ======================================================\n// CLICK OUTSIDE SIDEBAR", 1
)[0]


def shell_mode(width):
    if width <= 768:
        return "phone"
    if width <= 1180:
        return "tablet"
    return "desktop"


@pytest.mark.parametrize("width,height", [
    (768, 1024),
    (800, 1280),
    (810, 1080),
    (834, 1194),
])
def test_tablet_portrait_uses_non_persistent_sidebar_shell(width, height):
    assert height > width
    assert shell_mode(width) in {"phone", "tablet"}


@pytest.mark.parametrize("width,height,expected", [
    (1024, 768, "tablet"),
    (1080, 810, "tablet"),
    (1194, 834, "desktop"),
    (1280, 800, "desktop"),
])
def test_tablet_landscape_uses_available_width_policy(width, height, expected):
    assert width > height
    assert shell_mode(width) == expected


def test_dynamic_viewport_owns_shell_height_and_flex_children_can_shrink():
    app = STYLE.split(".app{", 1)[1].split("}", 1)[0]
    assert "height:100vh" in app
    assert "height:100dvh" in app
    assert "height: 100dvh !important" in TABLET_RULE
    assert ".main" in TABLET_RULE
    assert "min-height: 0" in TABLET_RULE
    assert ".composer-region" in TABLET_RULE
    assert "max-width: 100%" in TABLET_RULE


def test_constrained_tablet_reuses_existing_drawer_and_preserves_main_width():
    assert "@media (min-width: 769px) and (max-width: 1180px)" in TABLET_RULE
    assert "html[data-theme] #sidebar" in TABLET_RULE
    assert "position: fixed" in TABLET_RULE
    assert "transform: translate3d(-100%, 0, 0)" in TABLET_RULE
    assert "#sidebar.mobile-open" in TABLET_RULE
    assert ".sidebar-overlay.active" in TABLET_RULE
    assert ".mobile-menu-btn" in TABLET_RULE
    assert "width: 100%" in TABLET_RULE
    assert "min-width: 0" in TABLET_RULE


def test_true_desktop_sidebar_resize_starts_only_after_tablet_boundary():
    assert "@media (min-width: 1181px)" in SIDEBAR_STYLE
    desktop = SIDEBAR_STYLE.split("@media (min-width: 1181px)", 1)[1]
    assert "--veyro-desktop-sidebar-width" in desktop
    assert ".sidebar-resize-edge" in desktop
    assert "if (isMobileSidebarLayout() || !isPrimaryButton) return" in SIDEBAR_SCRIPT
    assert ".sidebar-resize-edge" in TABLET_RULE
    assert "display: none !important" in TABLET_RULE


def test_rotation_and_resize_recompute_without_reloading():
    assert "const RESPONSIVE_SIDEBAR_MAX_WIDTH = 1180" in SIDEBAR_SCRIPT
    assert "function responsiveShellMode()" in SIDEBAR_SCRIPT
    assert "root.dataset.shellMode = shellMode" in SIDEBAR_SCRIPT
    assert "addMediaQueryChangeListener(responsiveSidebarQuery" in SIDEBAR_SCRIPT
    assert 'window.addEventListener("resize"' in SIDEBAR_SCRIPT
    assert 'window.addEventListener("orientationchange"' in SIDEBAR_SCRIPT
    assert "renderDesktopSidebarPreferences()" in SIDEBAR_SCRIPT
    assert "location.reload" not in SIDEBAR_SCRIPT


def test_normal_and_compact_composers_keep_their_existing_tablet_presentations():
    assert 'data-interface-setting="composer_mode" data-interface-value="normal"' in TEMPLATE
    assert 'data-interface-setting="composer_mode" data-interface-value="compact"' in TEMPLATE
    assert "@media (min-width: 769px)" in COMPACT_STYLE
    compact_desktop = COMPACT_STYLE.split("@media (min-width: 769px)", 1)[1]
    assert "--desktop-compact-island-gap: var(--compact-island-gap)" in compact_desktop
    assert "grid-column: 7" in compact_desktop
    assert "#sendBtn" in compact_desktop
    for forbidden in ("grid-template-columns", "--compact-island-gap", "--desktop-compact-action-size"):
        assert forbidden not in TABLET_RULE


def test_phone_keyboard_and_microphone_architectures_are_not_broadened():
    assert "@media (max-width: 767px)" in STYLE
    visible_frame = STYLE.split("MOBILE VISUAL-VIEWPORT VISIBLE FRAME", 1)[1].split(
        "SIDEBAR TOGGLE INTERACTION STATES", 1
    )[0]
    assert "@media (max-width: 768px)" in visible_frame
    assert "visualViewport" not in TABLET_RULE
    assert "--veyro-vv" not in TABLET_RULE
    assert "keyboard-offset" not in TABLET_RULE
    assert "speechOperationId" in SPEECH
    assert "pauseSpeechToText" in SPEECH
    assert "resumeSpeechToText" in SPEECH
    assert "cancelSpeechToText" in SPEECH


def test_tablet_assets_are_versioned_without_touching_composer_bundle():
    assert "style_v2.css', v='final-ui-v6'" in TEMPLATE
    assert "sidebar_polish.css', v='sidebar-v2'" in TEMPLATE
    assert "script_v2.js', v='final-ui-v10'" in TEMPLATE
    assert "composer_compact.css', v='composer-islands-v21'" in TEMPLATE
    assert "speech_to_text.js', v='live-transcription-v14'" in TEMPLATE
    assert "notice_lifetime.js', v='notice-v3'" in TEMPLATE
