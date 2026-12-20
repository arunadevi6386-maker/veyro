"""Edge coverage for the shared switch and its existing consumers."""

import json
import os
from pathlib import Path

import pytest

expect = pytest.importorskip("playwright.sync_api").expect


SETTINGS_SWITCHES = {
    "general": ("sendWithEnterSetting", "confirmChatDeleteSetting", "autoScrollLatestSetting"),
    "typewriter": ("typewriterEnabledSetting", "typewriterSpotlightSetting", "typewriterSoundSetting", "hapticFeedbackSetting"),
    "keyboard": ("keyboardShortcutsEnabled",),
}


def evidence_path(name):
    root = os.environ.get("VEYRO_LIQUID_TOGGLE_EVIDENCE")
    if not root:
        return None
    target = Path(root) / name
    target.parent.mkdir(exist_ok=True, parents=True)
    return target


def capture(page, name, target=None):
    path = evidence_path(f"screenshots/{name}.png")
    if path:
        (target or page).screenshot(path=path)


def open_settings(page, section, *, mobile=False):
    if mobile:
        page.locator("#mobileMenuBtn").click()
    page.locator("#settingsBtn").click()
    tab = page.locator(f'[data-settings-section="{section}"]')
    tab.click()
    expect(page.locator(f'[data-settings-panel="{section}"]')).to_be_visible()


SWITCH_STYLE = """node => {
    const track = node.matches("input") ? node.nextElementSibling : node.querySelector(".liquid-toggle-track");
    const thumb = track.firstElementChild;
    const paint = getComputedStyle(node.matches("input") ? node : track);
    const cap = getComputedStyle(thumb);
    const matrix = new DOMMatrixReadOnly(cap.transform);
    const base = track.getBoundingClientRect();
    return {
        track: [base.width, base.height, paint.borderRadius],
        thumb: [thumb.offsetWidth, thumb.offsetHeight, cap.borderRadius],
        inset: [thumb.offsetLeft, thumb.offsetTop],
        thumbColor: cap.backgroundColor,
        thumbOpacity: cap.opacity,
        trackColor: paint.backgroundColor,
        dx: matrix.m41,
    };
}"""


def assert_switch_geometry(control):
    style = control.evaluate(SWITCH_STYLE)
    assert style["track"] == [74, 36, "22px"]
    assert style["thumb"] == [34, 28, "18px"]
    assert style["inset"] == [4, 4]
    assert style["thumbColor"] == "rgb(255, 255, 255)"
    assert style["thumbOpacity"] == "1"
    return style


def test_all_switch_surfaces_and_excluded_selectors(ui):
    page, _, errors = ui
    page.set_viewport_size({"width": 1440, "height": 900})
    page.emulate_media(reduced_motion="reduce")
    assert page.locator("[data-liquid-toggle]").count() == 10
    open_settings(page, "general")
    seen = []
    for section, ids in SETTINGS_SWITCHES.items():
        page.locator(f'[data-settings-section="{section}"]').click()
        panel = page.locator(f'[data-settings-panel="{section}"]')
        expect(panel).to_be_visible()
        expect(panel.get_by_role("switch")).to_have_count(len(ids))
        for identifier in ids:
            control = panel.locator(f"#{identifier}")
            expect(control).to_have_attribute("role", "switch")
            assert_switch_geometry(control)
            seen.append(identifier)
        capture(page, f"settings-{section}-desktop")
    assert len(seen) == 8
    page.locator('[data-settings-section="interface"]').click()
    expect(page.locator("#settingsInterfaceSection").get_by_role("switch")).to_have_count(0)
    expect(page.locator('[data-interface-setting="composer_mode"]')).to_have_count(2)
    page.locator("#settingsClose").click()
    page.locator("#responseModeButton").click()
    popover = page.locator("#responseModePopover")
    expect(popover.get_by_role("slider")).to_have_count(1)
    expect(popover.locator("[data-response-mode-label]")).to_have_text(["Fast", "Normal", "Smart"])
    expect(popover.get_by_role("switch")).to_have_count(2)
    for name in ("Think", "Deep Research"):
        control = popover.get_by_role("switch", name=name, exact=True)
        expect(control).to_have_attribute("aria-checked", "false")
        assert_switch_geometry(control)
    capture(page, "response-capabilities")
    think = popover.get_by_role("switch", name="Think", exact=True)
    think.press("Space")
    expect(popover).to_be_hidden()
    page.wait_for_function("!savingSettings.size && userPreferences.think_enabled === true")
    page.locator("#responseModeButton").click()
    expect(think).to_have_attribute("aria-checked", "true")
    think.press("Space")
    page.wait_for_function("!savingSettings.size && !userPreferences.think_enabled")
    page.evaluate("""text => {
        hideWelcome();
        addMessage("AI", text, "ai");
    }""", "```javascript\nconst sample = 1;\n```")
    page.locator('[data-code-action="more"]').click()
    page.get_by_role("menuitem", name="Appearance", exact=True).click()
    dialog = page.get_by_role("dialog", name="Customize code appearance")
    expect(dialog.get_by_role("combobox")).to_have_count(3)
    expect(dialog.get_by_role("switch")).to_have_count(2)
    for key, name in (("lineNumbers", "Line numbers"), ("wordWrap", "Wrap long lines")):
        control = dialog.get_by_role("switch", name=name, exact=True)
        assert_switch_geometry(control)
        control.check()
        expect(dialog.locator(f'[data-code-preference="{key}"]')).to_be_checked()
    capture(page, "code-appearance")
    assert errors == []


def test_exact_motion_directions_press_and_rapid_retarget(ui):
    page, _, errors = ui
    page.set_viewport_size({"width": 1440, "height": 900})
    open_settings(page, "typewriter")
    control = page.locator("#typewriterSpotlightSetting")
    field = control.locator("..")
    page.emulate_media(reduced_motion="reduce")
    control.uncheck()
    page.emulate_media(reduced_motion="no-preference")
    track_transition = control.evaluate("node => getComputedStyle(node).transitionDuration")
    assert track_transition == "0.14s"
    page.evaluate("""() => {
        window.toggleAnimations = [];
        const animate = Element.prototype.animate;
        Element.prototype.animate = function (frames, options) {
            const animation = animate.call(this, frames, options);
            if (this.matches('.liquid-toggle-thumb')) {
                animation.pause();
                animation.currentTime = 0;
                toggleAnimations.push({animation, frames, options});
            }
            return animation;
        };
    }""")
    page.mouse.move(*control.evaluate("node => {const b=node.getBoundingClientRect(); return [b.x+b.width/2,b.y+b.height/2];}"))
    page.mouse.down()
    press = page.evaluate("toggleAnimations.at(-1).options.duration")
    assert press == 65
    page.evaluate("toggleAnimations.at(-1).animation.currentTime=65")
    thumb_matrix = """node => {
        const thumb = node.nextElementSibling.firstElementChild;
        const matrix = new DOMMatrixReadOnly(getComputedStyle(thumb).transform);
        return [matrix.m41, matrix.m11, matrix.m22];
    }"""
    assert control.evaluate(thumb_matrix) == pytest.approx([0, 1.12, .90], abs=.001)
    capture(page, "thumb-pressed", field)
    page.mouse.up()
    expect(control).to_be_checked()
    assert page.evaluate("toggleAnimations.at(-1).options.duration") == 240

    measured = {"pointer_down_ms": press, "track_transition_ms": 140, "directions": []}
    directions = (
        ("on", [0, 10, 34, 31, 32], [1.12, .90]),
        ("off", [32, 22, -2, 1, 0], [1, 1]),
    )
    for direction, positions, start_scale in directions:
        frames = []
        if direction == "off":
            # A keyup triggers normal native activation. Leave the press at
            # zero progress so the movement starts from its resting geometry.
            control.press("Space")
            expect(control).not_to_be_checked()
        assert page.evaluate("toggleAnimations.at(-1).options.duration") == 240
        assert page.evaluate("toggleAnimations.at(-1).frames.map(frame => frame.offset)") == [0, .24, .63, .82, 1]
        for progress, x, sx, sy in zip((0, .24, .63, .82, 1), positions,
                                        (start_scale[0], 1.35, .91, 1.04, 1),
                                        (start_scale[1], .83, 1.08, .97, 1)):
            page.evaluate("time => toggleAnimations.at(-1).animation.currentTime = time", progress * 240)
            pose = control.evaluate(thumb_matrix)
            assert pose == pytest.approx([x, sx, sy], abs=.015)
            style = assert_switch_geometry(control)
            frames.append({"progress": progress, "position": pose[0], "scale_x": pose[1], "scale_y": pose[2]})
            assert style["track"] == [74, 36, "22px"]
            capture(page, f"switch-{direction}-{round(progress * 100):03}", field)
        measured["directions"].append({"direction": direction, "duration_ms": 240, "frames": frames})
        page.evaluate("toggleAnimations.at(-1).animation.finish()")
        page.wait_for_function("!document.querySelector('#typewriterSpotlightSetting + span span').getAnimations().length")

    control.click()
    page.evaluate("toggleAnimations.at(-1).animation.currentTime = 75")
    before = control.evaluate(thumb_matrix)
    control.click()
    expect(control).not_to_be_checked()
    after = control.evaluate(thumb_matrix)
    assert before == pytest.approx(after, abs=.015)
    page.evaluate("toggleAnimations.at(-1).animation.finish()")
    expect(control).not_to_be_checked()
    assert control.evaluate(thumb_matrix) == pytest.approx([0, 1, 1])
    measured["rapid_retarget"] = {"before": before, "after": after, "settled": [0, 1, 1]}
    if path := evidence_path("animation-metrics.json"):
        path.write_text(json.dumps(measured, indent=2) + "\n", encoding="utf-8")
    assert errors == []


def test_touch_theme_persistence_and_disabled_switch(ui, browser, server_url):
    desktop, _, errors = ui
    with browser.new_context(
        viewport={"width": 360, "height": 780}, is_mobile=True, has_touch=True,
        storage_state=desktop.context.storage_state(), reduced_motion="reduce",
    ) as mobile:
        page = mobile.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(server_url)
        open_settings(page, "general", mobile=True)
        control = page.locator("#sendWithEnterSetting")
        expect(control).to_be_checked()
        control.tap()
        expect(control).not_to_be_checked()
        page.wait_for_function("!savingSettings.size && userPreferences.send_with_enter === false")
        assert control.evaluate("node => node.nextElementSibling.firstElementChild.getAnimations().length") == 0
        capture(page, "settings-general-mobile")
        page.reload()
        open_settings(page, "general", mobile=True)
        expect(control).not_to_be_checked()
        disabled = page.locator("#confirmChatDeleteSetting")
        page.evaluate("document.getElementById('confirmChatDeleteSetting').disabled = true")
        expect(disabled).to_be_disabled()
        expect(disabled).to_be_checked()
        target = disabled.bounding_box()
        page.touchscreen.tap(target["x"] + target["width"] / 2, target["y"] + target["height"] / 2)
        expect(disabled).to_be_checked()
        assert_switch_geometry(disabled)

        desktop.reload()
        open_settings(desktop, "general")
        expect(desktop.locator("#sendWithEnterSetting")).not_to_be_checked()
        desktop.emulate_media(reduced_motion="reduce")
        checked = desktop.locator("#autoScrollLatestSetting")
        expect(checked).to_be_checked()
        colors = {}
        for theme in ("dark", "light", "glass", "monochrome", "system"):
            desktop.evaluate("theme => applyTheme(theme)", theme)
            desktop.evaluate("applyAccent('#e1484d')")
            colors[theme] = assert_switch_geometry(checked)
            assert colors[theme]["trackColor"] == "rgb(225, 72, 77)"
            assert colors[theme]["dx"] == 32
            assert assert_switch_geometry(desktop.locator("#sendWithEnterSetting"))["trackColor"] != "rgb(225, 72, 77)"
            capture(desktop, f"settings-theme-{theme}")
        desktop.evaluate("applyAccent('#16a085')")
        assert assert_switch_geometry(checked)["trackColor"] == "rgb(22, 160, 133)"
        desktop.locator("#settingsTypewriterTab").click()
        checked = desktop.locator("#typewriterSpotlightSetting")
        expect(checked).to_be_checked()
        checked.focus()
        desktop.keyboard.press("Space")
        expect(checked).not_to_be_checked()
        expect(checked).to_be_focused()
        assert checked.evaluate("node => getComputedStyle(node.nextElementSibling).outlineStyle") == "solid"
        assert checked.evaluate("node => getComputedStyle(node.nextElementSibling.firstElementChild).transform") in ("matrix(1, 0, 0, 1, 0, 0)", "none")
        if path := evidence_path("theme-metrics.json"):
            path.write_text(json.dumps(colors, indent=2) + "\n", encoding="utf-8")
    assert errors == []
