"""Connected typewriter visual/interaction checks in installed Edge, offline."""
import pytest

from test_voice_edge_cdp import installed_edge_page
from test_premium_liquid_glass_edge import _sign_in, _capture, _tap
from test_monochrome_typewriter_edge import _insert, _key, _settle, GEOMETRY


@pytest.mark.parametrize("width", [1440, 390])
@pytest.mark.parametrize("mode", ["normal", "compact"])
def test_connected_typewriter(width, mode, installed_edge_page, server_url, browser_owner):
    page, version = installed_edge_page
    page.call("Emulation.setDeviceMetricsOverride", {
        "width": width, "height": 900, "deviceScaleFactor": 1, "mobile": width < 768
    }, session_id=page.session_id)
    page.call("Emulation.setTouchEmulationEnabled", {"enabled": width < 768}, session_id=page.session_id)
    _sign_in(page, server_url, browser_owner)
    page.wait_for("document.readyState === 'complete' && !savingSettings.size")
    page.evaluate(f"""applyTheme('monochrome', false);
        userPreferences.composer_mode = '{mode}'; renderInterfacePreferences();
        window.rail = input.nextElementSibling;
        window.carriage = rail.querySelector('.composer-typewriter-carriage');
        window.hammer = rail.querySelector('.composer-typebar-arm');
        const animateHammer = hammer.animate.bind(hammer);
        hammer.animate = (...args) => {{
            const stroke = animateHammer(...args);
            if (stroke.id === 'veyro-typebar-strike') {{
                stroke.pause();
                stroke.currentTime = 57;
                window.strike = stroke;
            }}
            return stroke;
        }};
        window.__sends = 0;
        window.fetch = new Proxy(window.fetch, {{apply(target, self, args) {{
            if (String(args[0]).includes('/ask')) {{ window.__sends++; throw Error('No AI calls allowed'); }}
            return Reflect.apply(target, self, args);
        }}}});
    """)
    if width < 768:
        _tap(page, "message")
    else:
        page.evaluate("input.focus()")
    _settle(page)
    assert page.evaluate("getComputedStyle(rail).display") == "block"
    _capture(page, f"typewriter2-{width}-{mode}-idle.png")
    geometry = page.evaluate(GEOMETRY)
    xs = []
    rail_positions = []
    for suffix, label in [("H", "H"), ("e", "He"), ("l", "Hel"), ("l", "Hell"), ("o", "Hello"), (" ", "space"), ("Veyro", "Hello-Veyro")]:
        _insert(page, suffix)
        _settle(page)
        assert page.evaluate("getComputedStyle(rail).display") == "block"
        assert page.evaluate("document.querySelectorAll('.composer-typewriter-rail').length") == 1
        xs.append(page.evaluate("carriage.getBoundingClientRect().x"))
        rail_positions.append(page.evaluate("rail.getBoundingClientRect().toJSON()"))
        if label == "space":
            assert page.evaluate("window.strike?.id") == "veyro-typebar-strike"
        _capture(page, f"typewriter2-{width}-{mode}-{label}.png")
        if label == "space":
            page.evaluate("strike.finish()")
        assert page.evaluate(GEOMETRY) == geometry
    assert all(b > a for a, b in zip(xs, xs[1:])), xs
    assert all(position == rail_positions[0] for position in rail_positions)
    assert page.evaluate("""(() => {
        const c = carriage.getBoundingClientRect(), b = input.closest('.input-box').getBoundingClientRect();
        const r = rail.querySelector('.composer-typewriter-rail').getBoundingClientRect();
        return c.left >= b.left && c.right <= b.right && c.bottom <= b.bottom + 1
            && c.top < r.bottom && c.bottom >= r.top
            && ![...input.closest('.input-box').querySelectorAll('button')].some(button => {
                const a = button.getBoundingClientRect();
                return a.width && a.height && c.left < a.right && c.right > a.left && c.top < a.bottom && c.bottom > a.top;
            });
    })()""")
    page.evaluate("input.setSelectionRange(1, 1)")
    _insert(page, "x")
    _settle(page)
    assert page.evaluate("carriage.getBoundingClientRect().x") < xs[-1]
    _key(page, "Backspace", "Backspace", 8)
    page.evaluate("input.setSelectionRange(input.value.length, input.value.length)")
    _key(page, "Enter", "Enter", 13, modifiers=8)
    _insert(page, "Aaj नमस्ते " + "wrapping words " * 8)
    _settle(page)
    _capture(page, f"typewriter2-{width}-{mode}-multiline.png")
    # Decoration cannot change sizing even on wrapped drafts.
    decorated = page.evaluate(GEOMETRY)
    page.evaluate("rail.style.setProperty('display', 'none', 'important')")
    assert page.evaluate(GEOMETRY) == decorated
    page.evaluate("rail.style.removeProperty('display')")
    for letter in "rapidtyping":
        _insert(page, letter)
    _settle(page)
    assert page.evaluate("hammer.getAnimations().length <= 1")
    page.call("Input.imeSetComposition", {"text": "दोस्त", "selectionStart": 4, "selectionEnd": 4}, session_id=page.session_id)
    _insert(page, "दोस्त")
    assert page.evaluate("input.value.includes('दोस्त')")
    page.evaluate("input.select()")
    _key(page, "Backspace", "Backspace", 8)
    _settle(page)
    assert page.evaluate("input.value === '' && getComputedStyle(rail).display === 'block'")
    for theme in ["dark", "light", "glass", "system"]:
        page.evaluate(f"applyTheme('{theme}', false)")
        _insert(page, "a")
        assert page.evaluate("getComputedStyle(rail).display") == "none"
    page.evaluate("applyTheme('monochrome', false)")
    page.call("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-reduced-motion", "value": "reduce"}]}, session_id=page.session_id)
    _insert(page, "a ")
    assert page.evaluate("getComputedStyle(rail).display === 'none' && hammer.getAnimations().length === 0")
    page.call("Emulation.setEmulatedMedia", {"features": []}, session_id=page.session_id)
    assert page.evaluate("window.__sends") == 0
    assert page.evaluate("window.__premiumErrors") == []
    assert page.runtime_errors() == []


def test_sound_preference_and_trusted_input(installed_edge_page, server_url, browser_owner):
    page, _ = installed_edge_page
    _sign_in(page, server_url, browser_owner)
    page.evaluate("""applyTheme('monochrome', false);
        window.soundToggle = document.getElementById('typewriterSoundSetting');
        window.__clicks = 0;
        window.AudioContext = class {
            state = 'running'; sampleRate = 48000; destination = {};
            createBuffer(n, length) { return {getChannelData: () => new Float32Array(length)}; }
            createBufferSource() { return {connect: node => node, start: () => __clicks++, stop() {}, disconnect() {}}; }
            createGain() { return {gain: {}, connect() {}, disconnect() {}}; }
        };
        input.focus();
    """)
    assert page.evaluate("soundToggle.checked") is False
    _insert(page, "H")
    assert page.evaluate("__clicks") == 0
    page.evaluate("soundToggle.click()")
    _insert(page, "e")
    page.wait_for("__clicks === 1")
    _insert(page, " ")
    page.wait_for("__clicks === 2")
    assert page.evaluate("__clicks") == 2
    page.evaluate("""input.dispatchEvent(new InputEvent('input', {inputType:'insertText', data:'x', bubbles:true}));
        input.dispatchEvent(new InputEvent('input', {inputType:'insertFromPaste', data:'paste ', bubbles:true}));""")
    assert page.evaluate("__clicks") == 2
    assert page.evaluate("localStorage.getItem('veyro-typewriter-sound')") == "true"
    for theme in ("dark", "light", "glass", "system"):
        page.evaluate(f"applyTheme('{theme}', false)")
        _insert(page, "silent ")
    assert page.evaluate("__clicks") == 2
    page.evaluate("applyTheme('monochrome', false)")
    page.call("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-reduced-motion", "value": "reduce"}]}, session_id=page.session_id)
    _insert(page, "quiet ")
    assert page.evaluate("__clicks") == 2
    page.call("Emulation.setEmulatedMedia", {"features": []}, session_id=page.session_id)
    page.evaluate("soundToggle.click()")
    _insert(page, "quiet")
    assert page.evaluate("__clicks") == 2


def test_sound_survives_reload_and_uses_native_audio(installed_edge_page, server_url, browser_owner):
    page, _ = installed_edge_page
    _sign_in(page, server_url, browser_owner)
    page.evaluate("document.getElementById('typewriterSoundSetting').click(); window.__beforeSoundReload = true")
    page.call("Page.reload", session_id=page.session_id)
    page.wait_for("!window.__beforeSoundReload && document.readyState === 'complete' && typeof input !== 'undefined' && document.getElementById('typewriterSoundSetting').checked")
    page.evaluate("""applyTheme('monochrome', false);
        window.__audioBuffers = [];
        const originalStart = AudioBufferSourceNode.prototype.start;
        AudioBufferSourceNode.prototype.start = function (...args) {
            __audioBuffers.push({duration: this.buffer.duration, samples: this.buffer.getChannelData(0).some(n => n !== 0)});
            return originalStart.apply(this, args);
        };
        input.focus();""")
    _insert(page, "x")
    page.wait_for("__audioBuffers.length === 1")
    _insert(page, " ")
    page.wait_for("__audioBuffers.length === 2")
    buffers = page.evaluate("__audioBuffers")
    assert all(buffer["samples"] for buffer in buffers)
    assert .017 <= buffers[0]["duration"] <= .019
    assert .027 <= buffers[1]["duration"] <= .029
    page.evaluate("document.getElementById('typewriterSoundSetting').click()")
    assert page.evaluate("window.__premiumErrors") == []
    assert page.runtime_errors() == []
