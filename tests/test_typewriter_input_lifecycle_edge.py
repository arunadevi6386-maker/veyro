"""Native input and lifecycle regressions for the existing composer mechanism."""
import json

import pytest

from test_voice_edge_cdp import installed_edge_page
from test_premium_liquid_glass_edge import _sign_in, _capture
from test_monochrome_typewriter_edge import _insert, _key, _settle, GEOMETRY


def _instrument(page, server_url, browser_owner):
    _sign_in(page, server_url, browser_owner)
    page.wait_for("document.readyState === 'complete' && !savingSettings.size")
    page.evaluate("""applyTheme('monochrome', false); input.value = ''; input.focus();
        input.dispatchEvent(new Event('input', {bubbles:true}));
        window.hammer = input.nextElementSibling.querySelector('.composer-typebar-arm');
        window.__strikes = 0;
        const originalAnimate = hammer.animate.bind(hammer);
        hammer.animate = (...args) => { __strikes++; window.__lastStrike = originalAnimate(...args); return __lastStrike; };
    """)
    _settle(page)


def test_printable_edits_only_and_no_stale_feedback(installed_edge_page, server_url, browser_owner):
    page, _ = installed_edge_page
    _instrument(page, server_url, browser_owner)
    page.evaluate("userPreferences.send_with_enter = false")
    _insert(page, "Hello")
    _settle(page)
    assert page.evaluate("__strikes") == 1
    _key(page, "Enter", "Enter", 13)
    _key(page, "Backspace", "Backspace", 8)
    _key(page, "z", "KeyZ", 90, modifiers=2)
    _key(page, "y", "KeyY", 89, modifiers=2)
    _settle(page)
    assert page.evaluate("__strikes") == 1
    page.evaluate("input.setSelectionRange(0, 2)")
    _insert(page, "नमस्ते")
    _settle(page)
    assert page.evaluate("input.value.startsWith('नमस्ते') && __strikes === 2")
    _key(page, "Delete", "Delete", 46)
    _settle(page)
    assert page.evaluate("__strikes") == 2
    page.evaluate("""input.value = 'pasted text '.repeat(100);
        input.dispatchEvent(new InputEvent('input', {inputType:'insertFromPaste', data:input.value, bubbles:true}));
        input.value = 'programmatic';
        input.dispatchEvent(new InputEvent('input', {inputType:'insertText', data:'programmatic', bubbles:true}));
        input.setSelectionRange(3, 7, 'backward');
    """)
    _settle(page)
    assert page.evaluate("__strikes") == 2
    # A script replaces the draft in the same task as the trusted input. The
    # pending character must not be replayed at the new programmatic position.
    page.evaluate("""input.addEventListener('input', () => {
        input.value = 'replaced by application';
        input.setSelectionRange(0, 0);
    }, {once:true});""")
    _insert(page, "x")
    _settle(page)
    assert page.evaluate("__strikes") == 2
    page.evaluate("""const reply = document.createElement('div');
        reply.className = 'message ai'; reply.textContent = 'AI streaming text';
        document.getElementById('chat').appendChild(reply);
        reply.textContent += ' continues'; reply.remove();""")
    _settle(page)
    assert page.evaluate("__strikes") == 2
    assert page.evaluate("window.__premiumErrors") == []
    assert page.runtime_errors() == []


def test_hindi_composition_commits_once_and_cancel_is_silent(installed_edge_page, server_url, browser_owner):
    page, _ = installed_edge_page
    _instrument(page, server_url, browser_owner)
    for text in ("न", "नम", "नमस्ते"):
        page.call("Input.imeSetComposition", {"text": text, "selectionStart": len(text), "selectionEnd": len(text)},
                  session_id=page.session_id)
        _settle(page)
        assert page.evaluate("__strikes") == 0
    _insert(page, "नमस्ते")
    _settle(page)
    assert page.evaluate("[input.value, __strikes]") == ['नमस्ते', 1]
    page.call("Input.imeSetComposition", {"text": "दोस्त", "selectionStart": 5, "selectionEnd": 5},
              session_id=page.session_id)
    _settle(page)
    assert page.evaluate("__strikes") == 1
    page.call("Input.imeSetComposition", {"text": "", "selectionStart": 0, "selectionEnd": 0},
              session_id=page.session_id)
    _settle(page)
    assert page.evaluate("input.value === 'नमस्ते' && __strikes === 1")
    _insert(page, "!")
    _settle(page)
    assert page.evaluate("__strikes") == 2
    page.wait_for("Number(getComputedStyle(input).getPropertyValue('--veyro-typewriter-pressure')) === 0")
    assert page.evaluate("hammer.getAnimations().length") == 0
    assert page.runtime_errors() == []


@pytest.mark.parametrize("width", [320, 768, 1440])
@pytest.mark.parametrize("mode", ["normal", "compact"])
def test_bounded_motion_on_wrapped_and_scrolled_drafts(width, mode, installed_edge_page, server_url, browser_owner):
    page, _ = installed_edge_page
    page.call("Emulation.setDeviceMetricsOverride", {
        "width": width, "height": 900, "deviceScaleFactor": 1, "mobile": width < 768,
    }, session_id=page.session_id)
    _instrument(page, server_url, browser_owner)
    page.evaluate(f"userPreferences.composer_mode = {json.dumps(mode)}; renderInterfacePreferences()")
    _insert(page, "First line\n" + "wrapped text नमस्ते " * 80)
    _settle(page)
    # Contact follows the active row of a scrolled draft within the writing field.
    page.evaluate("input.setSelectionRange(2, 2); input.scrollTop = 0")
    _insert(page, "X")
    _settle(page)
    page.evaluate("""window.impact = window.__lastStrike;
        if (impact) { impact.pause(); impact.currentTime = impact.effect.getTiming().duration * .38; }""")
    assert page.evaluate("!!impact"), page.evaluate("({strikes:__strikes, active:document.activeElement.id, hidden:input.nextElementSibling.hidden, scroll:input.scrollTop})")
    assert page.evaluate("""(() => {
        const r = hammer.getBoundingClientRect(), field = input.getBoundingClientRect();
        const c = hammer.parentElement.getBoundingClientRect();
        const lineY = field.top + parseFloat(input.style.getPropertyValue('--typewriter-light-y'));
        const impactY = Math.min(field.bottom, lineY + parseFloat(getComputedStyle(input).fontSize) * .32);
        return Math.abs(r.top - impactY) <= 1.5
            && c.left >= field.left - .1 && c.right <= field.right + .1
            && r.top >= field.top && r.bottom <= c.bottom
            && document.documentElement.scrollWidth <= innerWidth;
    })()""")
    geometry = page.evaluate(GEOMETRY)
    page.evaluate("input.nextElementSibling.style.setProperty('display', 'none', 'important')")
    assert page.evaluate(GEOMETRY) == geometry
    page.evaluate("input.nextElementSibling.style.removeProperty('display'); impact.finish()")
    _capture(page, f"typewriter-final-{width}-{mode}-multiline.png")
    for _ in range(3):
        page.evaluate("input.setSelectionRange(input.value.length, input.value.length)")
        _key(page, "Backspace", "Backspace", 8)
        page.evaluate("input.setSelectionRange(2, 2); input.scrollTop = 0")
        _settle(page)
        assert page.evaluate("parseFloat(input.nextElementSibling.style.getPropertyValue('--typewriter-carriage-x'))") >= -6
    assert page.runtime_errors() == []


def test_reinitialization_cleanup_and_page_restore(installed_edge_page, server_url, browser_owner):
    page, _ = installed_edge_page
    _instrument(page, server_url, browser_owner)
    page.evaluate("applyTheme('monochrome')")
    page.evaluate("setupMonochromeTypewriter(input); setupMonochromeTypewriter(input)")
    _insert(page, "a")
    _settle(page)
    assert page.evaluate("__strikes") == 1
    page.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide', {persisted:true}))")
    assert page.evaluate("hammer.getAnimations().length === 0 && input.getAnimations().length === 0")
    page.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted:true}))")
    # Other existing pagehide handlers (speech cleanup) can clear the draft.
    # Verify that this mechanism neither duplicates listeners nor alters edits.
    restored_draft = page.evaluate("input.value")
    page.evaluate("input.setSelectionRange(input.value.length, input.value.length)")
    _insert(page, "b")
    _settle(page)
    assert page.evaluate("__strikes") == 2
    page.evaluate("monochromeTypewriterCleanups.get(input)()")
    _insert(page, "c")
    _settle(page)
    assert page.evaluate("[__strikes, input.nextElementSibling.hidden, input.value]") == [2, True, restored_draft + 'bc']
    assert page.evaluate("[...document.body.children].filter(n => n.style.left === '-100000px').length") == 0
    assert page.runtime_errors() == []
    page.evaluate("localStorage.removeItem('veyro-theme')")
