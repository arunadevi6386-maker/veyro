"""Exercise the native composer on the local app with installed Edge."""

import json
from statistics import median

import pytest
from PIL import Image

from test_premium_liquid_glass_edge import _capture, _sign_in, _tap
from test_voice_edge_cdp import installed_edge_page


GEOMETRY = """(() => {
    const field = document.getElementById('message');
    const box = field.closest('.input-box');
    const rect = node => {
        const {x, y, width, height} = node.getBoundingClientRect();
        return [x, y, width, height].map(value => Math.round(value * 10) / 10);
    };
    const css = getComputedStyle(field);
    return {
        field: rect(field), box: rect(box), padding: css.padding,
        margin: css.margin, lineHeight: css.lineHeight,
        tracks: getComputedStyle(box).gridTemplateColumns,
        mode: rect(document.getElementById('responseModeControl')),
    };
})()"""
PULSE = "input.getAnimations().find(animation => animation.id === 'veyro-typewriter-feedback')"
PRESSURE = "Number(getComputedStyle(input).getPropertyValue('--veyro-typewriter-pressure'))"
TAP = "arm.getAnimations().find(animation => animation.id === 'veyro-typebar-tap')"
STRIKE = "arm.getAnimations().find(animation => animation.id === 'veyro-typebar-strike')"


@pytest.fixture(autouse=True)
def reset_edge_media(installed_edge_page):
    yield
    page, _ = installed_edge_page
    page.call("Emulation.setEmulatedMedia", {"features": []}, session_id=page.session_id)


def _insert(page, value):
    page.call("Input.insertText", {"text": value}, session_id=page.session_id)


def _key(page, key, code, number, modifiers=0):
    params = {"key": key, "code": code, "windowsVirtualKeyCode": number, "modifiers": modifiers}
    text = "\r" if key == "Enter" else ""
    page.call("Input.dispatchKeyEvent", {"type": "keyDown", "text": text, **params}, session_id=page.session_id)
    page.call("Input.dispatchKeyEvent", {"type": "keyUp", **params}, session_id=page.session_id)


def _settle(page):
    page.evaluate("""(async () => {
        const frame = () => new Promise(resolve => requestAnimationFrame(resolve));
        await document.fonts.ready;
        // Finish layout transitions (including the mode button), then drain
        // ResizeObserver/position frames. Keep mechanical WAAPI effects intact.
        for (let i = 0; i < 3; i++) {
            await frame();
            input.closest('.input-box').getAnimations({subtree: true})
                .filter(animation => animation instanceof CSSTransition)
                .forEach(animation => animation.finish());
        }
    })()""")


def _spotlight_rgb(path, field, light=None):
    x, y, width, height = field
    # Follow the lamp's focus, sampling beyond the caret and clear of glyphs.
    light_x, light_y = light or (width * .36, height * .5)
    center_x = round(x + min(width - 8, light_x + 22))
    center_y = round(y + light_y)
    with Image.open(path) as screenshot:
        patch = screenshot.convert("RGB").crop((center_x - 6, center_y - 4, center_x + 6, center_y + 4))
        return tuple(median(channel) for channel in zip(*patch.getdata()))


@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)])
def test_mechanical_typebar_in_edge(width, height, installed_edge_page, server_url, browser_owner):
    page, _ = installed_edge_page
    page.call("Emulation.setDeviceMetricsOverride",
              {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": width < 768},
              session_id=page.session_id)
    _sign_in(page, server_url, browser_owner)
    page.evaluate("""applyTheme('monochrome', false);
        window.typebar = input.nextElementSibling;
        window.arm = typebar.querySelector('.composer-typebar-arm');
        window.carriage = typebar.querySelector('.composer-typewriter-carriage');
        const animateArm = arm.animate.bind(arm);
        arm.animate = (...args) => { window.__lastMechanical = animateArm(...args); return __lastMechanical; };
        input.focus();""")
    _settle(page)
    assert page.evaluate("getComputedStyle(typebar).display") == "block"
    _capture(page, f"veyro-mechanical-typebar-{width}-idle.png")
    _insert(page, "hi")
    _settle(page)
    assert page.evaluate("""getComputedStyle(typebar).display === 'block'
        && getComputedStyle(typebar).pointerEvents === 'none'
        && typebar.getAttribute('aria-hidden') === 'true'""")
    assert page.evaluate("__lastMechanical.id") == 'veyro-typebar-tap'
    assert page.evaluate("__lastMechanical.effect.getTiming().duration") == 95
    page.evaluate("__lastMechanical.finish()")
    rest_height = page.evaluate("arm.getBoundingClientRect().height")
    geometry = page.evaluate(GEOMETRY)
    _insert(page, ".")
    _settle(page)
    assert page.evaluate("__lastMechanical.id") == 'veyro-typebar-strike'
    assert page.evaluate("__lastMechanical.effect.getTiming().duration") == 150
    page.evaluate("window.strike = __lastMechanical; strike.pause(); strike.currentTime = 57")
    assert page.evaluate("arm.getBoundingClientRect().height") != rest_height
    _capture(page, f"veyro-mechanical-typebar-{width}-strike.png")
    page.evaluate("strike.finish()")
    assert page.evaluate("arm.getBoundingClientRect().height") == rest_height
    assert page.evaluate(GEOMETRY) == geometry

    _key(page, "Enter", "Enter", 13, modifiers=8)
    _insert(page, "second line")
    _settle(page)
    rail_rect = page.evaluate("typebar.getBoundingClientRect().toJSON()")
    forward_left = page.evaluate("carriage.getBoundingClientRect().left")
    page.evaluate("input.setSelectionRange(2, 2); input.dispatchEvent(new Event('select'))")
    _settle(page)
    assert page.evaluate("carriage.getBoundingClientRect().left") < forward_left - 8
    # A change of caret row moves the lamp, never the fixed rail.
    assert page.evaluate("typebar.getBoundingClientRect().toJSON()") == rail_rect
    _insert(page, "X")
    _settle(page)
    _capture(page, f"veyro-mechanical-typebar-{width}-backward-edit.png")
    page.wait_for("arm.getAnimations().length === 0")
    for key, code, number in (("ArrowLeft", "ArrowLeft", 37), ("Shift", "ShiftLeft", 16), ("Backspace", "Backspace", 8)):
        _key(page, key, code, number)
        assert page.evaluate("arm.getAnimations().length") == 0

    if width >= 768:
        page.evaluate("document.getElementById('sidebarToggle').click()")
        page.wait_for("document.getElementById('sidebar').classList.contains('sidebar-width-collapsed')")
        page.evaluate("input.focus(); input.select()")
        _insert(page, "Aaj नमस्ते")
        _settle(page)
        _capture(page, f"veyro-mechanical-typebar-{width}-collapsed.png")
    assert page.evaluate("window.__premiumErrors") == []
    assert page.runtime_errors() == []


def test_typewriter_haptics_are_opt_in_and_typing_only(installed_edge_page, server_url, browser_owner):
    page, _ = installed_edge_page
    _sign_in(page, server_url, browser_owner)
    page.wait_for("document.readyState === 'complete' && !savingSettings.size")
    page.evaluate("""applyTheme('monochrome', false);
        setHapticFeedbackPreference(false);
        window.typebar = input.nextElementSibling;
        window.arm = typebar.firstElementChild;
        window.__vibrations = [];
    """)
    assert page.evaluate("!hapticFeedbackSetting.checked && localStorage.getItem('veyro-haptic-feedback') === 'false'")
    assert page.evaluate("""(() => {
        const vibrate = navigator.vibrate;
        Object.defineProperty(navigator, 'vibrate', {configurable: true, writable: true, value: undefined});
        const supported = supportsVibrationHaptics();
        navigator.vibrate = vibrate;
        return supported;
    })()""") is False

    page.evaluate("""window.__realHapticSupport = supportsVibrationHaptics;
        supportsVibrationHaptics = () => true;
        Object.defineProperty(navigator, 'vibrate', {
            configurable: true,
            value: pattern => { window.__vibrations.push(pattern); return true; }
        });
        setHapticFeedbackPreference(true);
        input.value = '';
        input.focus();
    """)
    _insert(page, "hello")
    page.wait_for("JSON.stringify(window.__vibrations) === '[6]'")
    page.evaluate("new Promise(resolve => setTimeout(resolve, 50))")
    _insert(page, " ")
    page.wait_for("JSON.stringify(window.__vibrations) === '[6,11]'")
    page.evaluate("""input.dispatchEvent(new InputEvent('input', {
        inputType: 'insertFromPaste', data: 'pasted ', bubbles: true
    }));
    input.value += 'programmatic.';
    """)
    assert page.evaluate("window.__vibrations.length === 2")

    page.call("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-reduced-motion", "value": "reduce"}]},
              session_id=page.session_id)
    _insert(page, "word ")
    assert page.evaluate("window.__vibrations.length === 2")
    page.evaluate("supportsVibrationHaptics = window.__realHapticSupport; setHapticFeedbackPreference(false)")
    assert page.evaluate("window.__premiumErrors") == []
    assert page.runtime_errors() == []


@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)])
def test_typewriter_spotlight_is_visible_in_edge(width, height, installed_edge_page, server_url, browser_owner):
    page, _ = installed_edge_page
    mobile = width < 768
    page.call(
        "Emulation.setDeviceMetricsOverride",
        {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": mobile},
        session_id=page.session_id,
    )
    page.call("Emulation.setTouchEmulationEnabled", {"enabled": mobile}, session_id=page.session_id)
    _sign_in(page, server_url, browser_owner)
    page.wait_for("document.readyState === 'complete' && !savingSettings.size")
    page.evaluate("applyTheme('monochrome', false); input.blur()")
    _settle(page)

    def capture(state):
        return _capture(page, f"veyro-typewriter-spotlight-{width}-{state}.png")

    geometry = page.evaluate(GEOMETRY)
    idle = capture("idle")
    assert page.evaluate("""input.matches(':placeholder-shown') && getComputedStyle(input).backgroundImage === 'none'""")
    if mobile:
        _tap(page, "message")
    else:
        page.evaluate("input.focus()")
    page.wait_for("document.activeElement === input")
    _settle(page)
    focused = capture("focused")
    focus_light = page.evaluate("['--typewriter-light-x', '--typewriter-light-y'].map(name => parseFloat(input.style.getPropertyValue(name)))")
    assert page.evaluate(GEOMETRY) == geometry

    _insert(page, "Notes ")
    _insert(page, "नमस्ते")
    _settle(page)
    assert page.evaluate(f"({PULSE})?.playState === 'running'")
    page.evaluate(f"({PULSE}).pause(); ({PULSE}).currentTime = 35")
    light = page.evaluate("['--typewriter-light-x', '--typewriter-light-y'].map(name => parseFloat(input.style.getPropertyValue(name)))")
    active = capture("typing")
    pressure = page.evaluate(PRESSURE)
    assert page.evaluate("input.value") == "Notes नमस्ते"

    page.evaluate(f"({PULSE}).finish()")
    page.wait_for(f"{PRESSURE} === 0")
    settled = capture("settled")
    assert "radial-gradient" in page.evaluate("getComputedStyle(input).backgroundImage")
    assert page.evaluate(GEOMETRY) == geometry
    welcome_rect = "document.getElementById('welcomeScreen').getBoundingClientRect().toJSON()"
    welcome = page.evaluate(welcome_rect)
    page.evaluate("input.blur()")
    blurred = capture("blurred")
    assert page.evaluate(f"getComputedStyle(input).backgroundImage === 'none' && !({PULSE})")
    assert page.evaluate(GEOMETRY) == geometry
    assert page.evaluate(welcome_rect) == welcome

    page.evaluate("applyTheme('dark', false); input.focus()")
    _settle(page)
    capture("dark")
    assert page.evaluate("getComputedStyle(input).backgroundImage === 'none' && input.value === 'Notes नमस्ते'")
    assert page.evaluate(GEOMETRY) == geometry

    idle_rgb, focus_rgb, blur_rgb = (
        _spotlight_rgb(path, geometry["field"], focus_light) for path in (idle, focused, blurred)
    )
    active_rgb = _spotlight_rgb(active, geometry["field"], light)
    settled_rgb = _spotlight_rgb(settled, geometry["field"], light)
    print(f"{width}px spotlight RGB: idle {idle_rgb}, focus {focus_rgb}, typing {active_rgb}, blur {blur_rgb}")
    assert abs(blur_rgb[1] - idle_rgb[1]) <= 3
    assert abs(focus_rgb[1] - idle_rgb[1]) <= 3
    assert abs(settled_rgb[0] - settled_rgb[2]) <= 3
    assert active_rgb[1] - settled_rgb[1] >= 8
    assert pressure >= 0.04
    assert page.evaluate("window.__premiumErrors") == []
    assert page.runtime_errors() == []


def test_warm_spotlight_setting_is_independent_and_survives_reload(
    installed_edge_page, server_url, browser_owner
):
    page, _ = installed_edge_page
    _sign_in(page, server_url, browser_owner)
    page.evaluate("""document.getElementById('appearanceBtn').click();
        document.querySelector('[data-theme-choice="monochrome"]').click();
        input.focus();""")
    _settle(page)
    setting = "document.getElementById('typewriterSpotlightSetting')"
    assert page.evaluate(f"{setting}.checked")
    _insert(page, "a")
    page.wait_for(f"{PRESSURE} > .2")
    try:
        page.evaluate(f"{setting}.click()")
        assert page.evaluate(f"!({PULSE}) && {PRESSURE} === 0")
        assert page.evaluate("!document.getElementById('typewriterSoundSetting').checked")

        time_origin = page.evaluate("performance.timeOrigin")
        page.call("Page.reload", session_id=page.session_id)
        page.wait_for(f"performance.timeOrigin !== {time_origin} && document.readyState === 'complete'")
        assert page.evaluate(f"!{setting}.checked")
        page.evaluate("input.focus()")
        _settle(page)
        _insert(page, "b")
        _settle(page)
        assert page.evaluate(f"!({PULSE}) && {PRESSURE} === 0")
        page.evaluate(f"{setting}.click()")
        _insert(page, "c")
        page.wait_for(f"{PRESSURE} > .2")
        page.wait_for(f"{PRESSURE} > 0 && {PRESSURE} < .15")
        _insert(page, "d")
        page.wait_for(f"{PRESSURE} > .2")
        page.wait_for(f"{PRESSURE} === 0")
    finally:
        page.evaluate("localStorage.removeItem('veyro-typewriter-spotlight')")


def test_typewriter_master_preserves_independent_settings_and_native_composer(
    installed_edge_page, server_url, browser_owner
):
    page, _ = installed_edge_page
    _sign_in(page, server_url, browser_owner)
    page.evaluate("""applyTheme('monochrome'); openSettingsPanel('typewriter');""")
    assert page.evaluate("""!document.getElementById('settingsTypewriterSection').hidden
        && !document.getElementById('settingsAppearanceSection').contains(
            document.getElementById('typewriterSoundSetting'))
        && getComputedStyle(document.getElementById('settingsKeyboardSection')).display === 'none'""")
    try:
        page.evaluate("""document.getElementById('typewriterSoundSetting').click();
            document.getElementById('hapticFeedbackSetting').click();
            document.getElementById('typewriterSpotlightSetting').click();
            document.getElementById('typewriterEnabledSetting').click();
            closeSettingsPanel(); input.focus();""")
        _insert(page, "Ordinary typing")
        _settle(page)
        assert page.evaluate("""input.value === 'Ordinary typing' && input.nextElementSibling.hidden
            && !getComputedStyle(input).fontFamily.includes('Courier')
            && getComputedStyle(input).backgroundImage === 'none'""")
        time_origin = page.evaluate("performance.timeOrigin")
        page.call("Page.reload", session_id=page.session_id)
        page.wait_for(f"performance.timeOrigin !== {time_origin} && document.readyState === 'complete'")
        assert page.evaluate("""['typewriterEnabledSetting', 'typewriterSpotlightSetting',
            'typewriterSoundSetting', 'hapticFeedbackSetting'].map(id => document.getElementById(id).checked)""") == [
            False, False, True, True,
        ]
        page.evaluate("""document.getElementById('typewriterEnabledSetting').click(); input.focus();""")
        _settle(page)
        _insert(page, "Mechanical typing")
        _settle(page)
        assert page.evaluate("""!input.nextElementSibling.hidden
            && getComputedStyle(input).fontFamily.includes('Courier')
            && Number(getComputedStyle(input).getPropertyValue('--veyro-typewriter-pressure')) === 0""")
        page.evaluate("applyTheme('dark', false)")
        _settle(page)
        assert page.evaluate("input.nextElementSibling.hidden")
    finally:
        page.evaluate("""['veyro-typewriter-enabled', 'veyro-typewriter-spotlight', 'veyro-typewriter-sound',
            'veyro-haptic-feedback', 'veyro-theme'].forEach(key => localStorage.removeItem(key))""")


@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)])
def test_typewriter_keeps_native_editing_and_composer_geometry(
    width, height, installed_edge_page, server_url, browser_owner
):
    page, _ = installed_edge_page
    mobile = width < 768
    page.call(
        "Emulation.setDeviceMetricsOverride",
        {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": mobile},
        session_id=page.session_id,
    )
    page.call("Emulation.setTouchEmulationEnabled", {"enabled": mobile}, session_id=page.session_id)
    _sign_in(page, server_url, browser_owner)
    page.wait_for("document.readyState === 'complete' && !savingSettings.size")
    document_node = page.call("DOM.getDocument", session_id=page.session_id)["root"]["nodeId"]
    field_node = page.call("DOM.querySelector", {"nodeId": document_node, "selector": "#message"},
                           session_id=page.session_id)["nodeId"]
    accessible_field = page.call("Accessibility.getPartialAXTree",
                                 {"nodeId": field_node, "fetchRelatives": False},
                                 session_id=page.session_id)["nodes"][0]
    assert accessible_field["role"]["value"] == "textbox"
    assert accessible_field["name"]["value"]

    # Keep the UI hosted by Flask while preventing any send from reaching a
    # provider, including an unexpected Enter during composition.
    page.evaluate("""(() => {
        window.__typewriterSends = [];
        const originalFetch = window.fetch;
        window.fetch = (url, options) => {
            if (url !== '/ask') return originalFetch(url, options);
            window.__typewriterSends.push(options.body.get('message'));
            return Promise.resolve(new Response(JSON.stringify({reply: 'Local test reply'}), {
                headers: {'Content-Type': 'application/json'}
            }));
        };
    })()""")
    base_font = page.evaluate("applyTheme('dark', false); getComputedStyle(input).fontFamily")
    page.evaluate("applyTheme('monochrome', false)")
    assert "Courier New" in page.evaluate("getComputedStyle(input).fontFamily")
    for mode in ("normal", "compact"):
        page.evaluate(f"userPreferences.composer_mode = '{mode}'; renderInterfacePreferences()")
        _settle(page)
        if mobile:
            _tap(page, "message")
        else:
            page.evaluate("input.focus()")
        page.wait_for("document.activeElement === input")
        for draft in ("", "Hello, Veyro", "Hello\nनमस्ते"):
            page.evaluate(f"input.value = {json.dumps(draft)}; updateCompactComposerExpansion()")
            _settle(page)
            typewriter_geometry = page.evaluate(GEOMETRY)
            page.evaluate(f"input.style.fontFamily = {json.dumps(base_font)}; updateCompactComposerExpansion()")
            _settle(page)
            assert page.evaluate(GEOMETRY) == typewriter_geometry, (width, mode, draft)
            page.evaluate("input.style.removeProperty('font-family'); updateCompactComposerExpansion()")
        assert page.evaluate("input.closest('.input-box').dataset.compactExpanded") == str(mode == "compact").lower()

    # Real Chromium input and selections, including IME composition.
    page.evaluate("""input.select();
        const originalAnimate = input.animate.bind(input);
        input.animate = (...args) => {
            const animation = originalAnimate(...args);
            if (animation.id === 'veyro-typewriter-feedback') window.__nativePulse = animation;
            return animation;
        };""")
    _insert(page, "Hello")
    _settle(page)
    assert page.evaluate("input.value") == "Hello"
    # Compact collapse can outlast the short pulse; retain the real animation
    # created by this trusted edit instead of racing its 95ms lifetime.
    assert page.evaluate("window.__nativePulse?.effect.getTiming().duration") == 650
    _key(page, "Backspace", "Backspace", 8)
    assert page.evaluate("input.value") == "Hell"
    _key(page, "z", "KeyZ", 90, modifiers=2)
    assert page.evaluate("input.value") == "Hello"
    _key(page, "y", "KeyY", 89, modifiers=2)
    assert page.evaluate("input.value") == "Hell"
    # Exercise clipboard events with a test payload without replacing the
    # user's system clipboard. CDP performs the subsequent native text edit.
    assert page.evaluate("""(() => {
        input.select();
        const clipboardData = new DataTransfer();
        clipboardData.setData('text/plain', 'Hello, नमस्ते');
        const copy = input.dispatchEvent(new ClipboardEvent('copy', {clipboardData, cancelable: true, bubbles: true}));
        const paste = input.dispatchEvent(new ClipboardEvent('paste', {clipboardData, cancelable: true, bubbles: true}));
        return copy && paste && input.selectionStart === 0 && input.selectionEnd === 4;
    })()""")
    _insert(page, "Hello, नमस्ते")
    page.call("Input.imeSetComposition", {"text": "दोस्त", "selectionStart": 4, "selectionEnd": 4},
              session_id=page.session_id)
    page.wait_for("input.value.includes('दोस्त')")
    assert page.evaluate("""input.dispatchEvent(new KeyboardEvent('keydown', {
        key: 'Enter', bubbles: true, cancelable: true, isComposing: true
    })) && window.__typewriterSends.length === 0""")
    _insert(page, "दोस्त")
    assert page.evaluate("input.value") == "Hello, नमस्तेदोस्त"

    # Keep the field mounted as each appearance is applied to a live draft.
    draft = "Hello, Veyro.\nनमस्ते! Aaj ka draft."
    page.evaluate("input.select()")
    _insert(page, draft)
    assert page.evaluate("input.value") == draft
    for theme in ("dark", "light", "system", "glass"):
        assert page.evaluate(f"""(() => {{
            applyTheme('{theme}', false);
            const css = getComputedStyle(input);
            return input.value === {json.dumps(draft)}
                && css.backgroundImage === 'none' && !css.fontFamily.includes('Courier New')
                && !({PULSE});
        }})()""")
    page.evaluate("applyTheme('monochrome', false)")
    assert page.evaluate("input.value") == draft
    assert "radial-gradient" in page.evaluate("getComputedStyle(input).backgroundImage")
    assert "Courier New" not in page.evaluate("getComputedStyle(document.getElementById('sidebarSearchInput')).fontFamily")

    if mobile:
        page.evaluate("userPreferences.composer_mode = 'normal'; renderInterfacePreferences()")
        _settle(page)
    else:
        _key(page, "Enter", "Enter", 13, modifiers=8)
        assert page.evaluate("input.value.endsWith('\\n') && window.__typewriterSends.length === 0")
        _key(page, "Backspace", "Backspace", 8)
    page.evaluate("input.setSelectionRange(input.value.length, input.value.length)")
    _insert(page, " Ready?")
    _settle(page)
    assert page.evaluate(f"""(() => {{
        const pulse = window.__nativePulse;
        if (!pulse) return false;
        pulse.pause();
        pulse.currentTime = 65;
        return true;
    }})()""")
    _settle(page)
    _capture(page, f"veyro-monochrome-typewriter-{width}.png")

    for preference in ("prefers-reduced-motion", "prefers-reduced-transparency"):
        page.call("Emulation.setEmulatedMedia", {"features": [{"name": preference, "value": "reduce"}]},
                  session_id=page.session_id)
        _settle(page)
        _insert(page, ".")
        assert page.evaluate(f"!({PULSE})")
        if preference == "prefers-reduced-motion":
            assert page.evaluate("""!CSS.supports('caret-animation', 'manual')
                || getComputedStyle(input).caretAnimation === 'manual'""")
        else:
            assert page.evaluate("getComputedStyle(input).backgroundImage === 'none'")
    page.call("Emulation.setEmulatedMedia", {"features": []}, session_id=page.session_id)

    # Use the original tool and send controls. Browser paste/IME events have
    # already passed through the unchanged input and selection paths above.
    final_message = page.evaluate("input.value")
    assert page.evaluate("""(() => {
        document.getElementById('attachBtn').click();
        const tools = document.getElementById('attachMenu').classList.contains('show');
        document.getElementById('attachBtn').click();
        document.getElementById('responseModeButton').click();
        const modes = !document.getElementById('responseModePopover').hidden;
        document.getElementById('responseModeButton').click();
        document.getElementById('visionBtn').click();
        const notice = !document.getElementById('skillsPanel').hidden;
        return tools && modes && notice;
    })()""")
    if mobile:
        _tap(page, "sendBtn")
    else:
        page.evaluate("userPreferences.send_with_enter = true; input.focus()")
        _key(page, "Enter", "Enter", 13)
    page.wait_for("window.__typewriterSends.length === 1")
    assert page.evaluate("window.__typewriterSends[0]") == final_message
    assert page.evaluate("window.__premiumErrors") == []
    assert page.runtime_errors() == []
