"""Impact and optional feedback checks in installed Edge, locally isolated."""
import json
from pathlib import Path

import pytest
from test_voice_edge_cdp import installed_edge_page
from test_premium_liquid_glass_edge import _sign_in, _capture
from test_monochrome_typewriter_edge import _insert, _settle, GEOMETRY

OUT = Path(__file__).resolve().parents[1] / 'artifacts' / 'ui-validation'
POSE = """(() => {
    const arm = input.nextElementSibling.querySelector('.composer-typebar-arm');
    const rect = arm.getBoundingClientRect();
    const head = getComputedStyle(arm, '::before');
    const field = input.getBoundingClientRect();
    const font = parseFloat(getComputedStyle(input).fontSize);
    const caretX = field.left + parseFloat(input.style.getPropertyValue('--typewriter-light-x'));
    const lineY = field.top + parseFloat(input.style.getPropertyValue('--typewriter-light-y'));
    return {top: rect.top, height: rect.height, width: rect.width,
        headTop: rect.top + parseFloat(head.top),
        headWidth: parseFloat(head.width), headHeight: parseFloat(head.height),
        centerX: rect.x + rect.width / 2, caretX,
        impactY: Math.min(field.bottom, lineY + font * .32),
        carriage: arm.parentElement.getBoundingClientRect().toJSON(),
        rail: input.nextElementSibling.firstElementChild.getBoundingClientRect().toJSON()};
})()"""


@pytest.mark.parametrize('width', [1440, 390])
@pytest.mark.parametrize('mode', ['normal', 'compact'])
def test_hammer_reach_and_retraction(width, mode, installed_edge_page, server_url, browser_owner):
    page, _ = installed_edge_page
    page.call('Emulation.setDeviceMetricsOverride', {
        'width': width, 'height': 900, 'deviceScaleFactor': 1, 'mobile': width < 768,
    }, session_id=page.session_id)
    _sign_in(page, server_url, browser_owner)
    page.wait_for("document.readyState === 'complete' && !savingSettings.size")
    page.evaluate(f"""applyTheme('monochrome', false);
        userPreferences.composer_mode = '{mode}'; renderInterfacePreferences(); input.focus();
        window.hammer = input.nextElementSibling.querySelector('.composer-typebar-arm');""")
    page.evaluate("""const animateHammer = hammer.animate.bind(hammer);
        hammer.animate = (...args) => {
            const animation = animateHammer(...args);
            animation.pause();
            return animation;
        };""")
    _settle(page)
    evidence = {'initial': page.evaluate(POSE)}
    geometry = page.evaluate(GEOMETRY)
    for value, label in [('Hello', 'character'), (' ', 'word')]:
        _insert(page, value)
        _settle(page)
        page.evaluate("""window.impact = hammer.getAnimations()[0];
            impact.pause(); impact.currentTime = impact.effect.getTiming().duration * .38;
            hammer.parentElement.getAnimations().forEach(a => {a.pause(); a.currentTime = impact.currentTime});""")
        evidence[label] = page.evaluate(POSE)
        evidence[label]['duration'] = page.evaluate('impact.effect.getTiming().duration')
        assert page.evaluate("Number(getComputedStyle(input).zIndex) > Number(getComputedStyle(input.nextElementSibling).zIndex)")
        _capture(page, f'feedback-after-{width}-{mode}-{label}-impact.png')
        page.evaluate("""impact.finish();
            hammer.parentElement.getAnimations().forEach(a => a.finish());""")
        page.wait_for("!input.nextElementSibling.dataset.striking")
        evidence[label + '-rest'] = page.evaluate(POSE)
        _capture(page, f'feedback-after-{width}-{mode}-{label}-rest.png')
        assert page.evaluate(GEOMETRY) == geometry
        assert evidence[label + '-rest']['height'] == evidence['initial']['height']
        assert evidence[label + '-rest']['top'] == evidence['initial']['top']
        assert evidence[label]['rail'] == evidence['initial']['rail']
    (OUT / f'feedback-after-{width}-{mode}.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    assert evidence['character']['duration'] == 95
    assert evidence['word']['duration'] == 150
    assert evidence['initial']['width'] >= 5
    assert evidence['initial']['height'] >= 9
    for label in ('character', 'word'):
        pose = evidence[label]
        assert pose['headWidth'] == evidence['initial']['headWidth'] == 16
        assert pose['headHeight'] == evidence['initial']['headHeight'] == 5
        assert pose['headTop'] == pytest.approx(pose['impactY'], abs=1.5)
        assert pose['centerX'] == pytest.approx(pose['caretX'], abs=1.5)
    assert page.evaluate('window.__premiumErrors') == []
    assert page.runtime_errors() == []


def test_typing_feedback_sync_independence_and_failure_paths(installed_edge_page, server_url, browser_owner):
    page, _ = installed_edge_page
    _sign_in(page, server_url, browser_owner)
    page.evaluate("""applyTheme('monochrome', false); setHapticFeedbackPreference(false);
        window.soundToggle = document.getElementById('typewriterSoundSetting');
        window.__contexts = 0; window.__sounds = []; window.__haptics = []; window.__buffers = 0;
        window.__activeSounds = 0; window.__maxSounds = 0;
        window.AudioContext = class {
            state = 'running'; sampleRate = 48000; destination = {};
            constructor() { __contexts++; }
            createBuffer(n, length) { __buffers++; return {length, getChannelData: () => new Float32Array(length)}; }
            createBufferSource() { let active = false; return {
                connect: node => node, disconnect() {},
                start() { active = true; __maxSounds = Math.max(__maxSounds, ++__activeSounds);
                    const arm = input.nextElementSibling.querySelector('.composer-typebar-arm');
                    __sounds.push({at: performance.now(), strike: arm.getAnimations()[0]?.id,
                        lamp: input.getAnimations()[0]?.id, samples: this.buffer.length}); },
                stop() { if (active) { active = false; __activeSounds--; } }
            }; }
            createGain() { return {gain: {}, connect() {}, disconnect() {}}; }
        };
        window.__realSupport = supportsVibrationHaptics;
        supportsVibrationHaptics = () => true;
        Object.defineProperty(navigator, 'vibrate', {configurable: true,
            value: duration => { __haptics.push({duration, at: performance.now()}); return true; }});
        input.focus();""")
    assert page.evaluate('!soundToggle.checked && !hapticFeedbackSetting.checked')
    _insert(page, 'a')
    _settle(page)
    assert page.evaluate('__contexts === 0 && __haptics.length === 0')
    page.evaluate('soundToggle.click()')
    _insert(page, 'b')
    page.wait_for('__sounds.length === 1')
    assert page.evaluate('__haptics.length') == 0
    page.evaluate('soundToggle.click(); setHapticFeedbackPreference(true)')
    _insert(page, 'c')
    page.wait_for('__haptics.length === 1')
    assert page.evaluate('__sounds.length') == 1
    assert page.evaluate('__haptics[0].duration') == 6
    page.evaluate('soundToggle.click(); new Promise(resolve => setTimeout(resolve, 50))')
    _insert(page, ' ')
    page.wait_for('__sounds.length === 2 && __haptics.length === 2')
    assert page.evaluate('__haptics[1].duration') == 11
    assert page.evaluate("__sounds[1].strike === 'veyro-typebar-strike' && __sounds[1].lamp === 'veyro-typewriter-feedback'")
    assert page.evaluate('Math.abs(__sounds[1].at - __haptics[1].at)') < 5
    for letter in 'rapidtyping':
        _insert(page, letter)
    _settle(page)
    assert page.evaluate('__maxSounds') == 1
    assert page.evaluate('__buffers') == 2
    assert page.evaluate('__haptics.every((h, i) => !i || h.at - __haptics[i-1].at >= 45)')
    previous = page.evaluate('[__sounds.length, __haptics.length]')
    page.evaluate("""input.dispatchEvent(new InputEvent('input', {inputType:'insertFromPaste', data:'paste ', bubbles:true}));
        input.value += 'programmatic';
        input.dispatchEvent(new InputEvent('input', {inputType:'insertText', data:'x', bubbles:true}));""")
    _settle(page)
    assert page.evaluate('[__sounds.length, __haptics.length]') == previous
    page.evaluate('supportsVibrationHaptics = () => false')
    _insert(page, 'd')
    _settle(page)
    assert page.evaluate('__haptics.length') == previous[1]
    page.evaluate("supportsVibrationHaptics = () => true; navigator.vibrate = () => {throw Error('hardware unavailable')}")
    _insert(page, 'e')
    _settle(page)
    assert page.evaluate("input.value.endsWith('de')")
    page.call('Emulation.setEmulatedMedia', {'features': [{'name': 'prefers-reduced-motion', 'value': 'reduce'}]}, session_id=page.session_id)
    previous = page.evaluate('__sounds.length')
    _insert(page, 'quiet ')
    _settle(page)
    assert page.evaluate('__sounds.length') == previous
    page.call('Emulation.setEmulatedMedia', {'features': []}, session_id=page.session_id)
    page.evaluate('supportsVibrationHaptics = __realSupport; setHapticFeedbackPreference(false); soundToggle.click()')
    assert page.evaluate('window.__premiumErrors') == []
    assert page.runtime_errors() == []
