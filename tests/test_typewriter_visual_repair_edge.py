"""Rendered typewriter evidence; local installed Edge, no provider requests."""
import json
from pathlib import Path

import pytest
from PIL import Image
from statistics import median
from test_voice_edge_cdp import installed_edge_page
from test_premium_liquid_glass_edge import _sign_in, _capture
from test_monochrome_typewriter_edge import _insert, _settle

OUT = Path(__file__).resolve().parents[1] / 'artifacts' / 'ui-validation'
METRICS = """(() => {
    const rail = input.nextElementSibling;
    const rect = node => node.getBoundingClientRect().toJSON();
    const css = node => { const s = getComputedStyle(node); return {
        display: s.display, opacity: s.opacity, zIndex: s.zIndex,
        overflow: s.overflow, transform: s.transform, width: s.width, height: s.height,
    }; };
    return {
        value: input.value, caret: input.selectionEnd,
        field: rect(input), box: rect(input.closest('.input-box')),
        wrapper: rect(rail), wrapperCSS: css(rail),
        rail: rect(rail.firstElementChild),
        carriage: rect(rail.querySelector('.composer-typewriter-carriage')),
        arm: rect(rail.querySelector('.composer-typebar-arm')),
        indicators: rect(rail.querySelector('.composer-typewriter-indicators')),
        light: ['--typewriter-light-x', '--typewriter-light-y'].map(p => parseFloat(input.style.getPropertyValue(p))),
        fieldCSS: css(input), boxCSS: css(input.closest('.input-box')),
        gradient: getComputedStyle(input).backgroundImage,
        fontSize: parseFloat(getComputedStyle(input).fontSize),
        buttons: [...input.closest('.input-box').querySelectorAll('button')].map(rect),
    };
})()"""


@pytest.mark.parametrize('width', [1440, 390])
@pytest.mark.parametrize('mode', ['normal', 'compact'])
def test_typewriter_visual_evidence(width, mode, installed_edge_page, server_url, browser_owner):
    page, _ = installed_edge_page
    page.call('Emulation.setDeviceMetricsOverride', {
        'width': width, 'height': 900, 'deviceScaleFactor': 1, 'mobile': width < 768,
    }, session_id=page.session_id)
    _sign_in(page, server_url, browser_owner)
    page.wait_for("document.readyState === 'complete' && !savingSettings.size")
    page.evaluate(f"""applyTheme('monochrome', false);
        userPreferences.composer_mode = '{mode}'; renderInterfacePreferences();
        input.blur();""")
    page.evaluate("""const arm = input.nextElementSibling.querySelector('.composer-typebar-arm');
        const animateArm = arm.animate.bind(arm);
        arm.animate = (...args) => { window.__lastVisualStrike = animateArm(...args); return __lastVisualStrike; };
        const animateField = input.animate.bind(input);
        input.animate = (...args) => {
            const animation = animateField(...args);
            if (animation.effect.getKeyframes().some(frame => '--veyro-typewriter-pressure' in frame)) {
                animation.pause();
                animation.currentTime = 35;
            }
            return animation;
        };""")
    _settle(page)
    evidence = {}
    def capture(label):
        evidence[label] = page.evaluate(METRICS)
        _capture(page, f'repair-after-{width}-{mode}-{label}.png')
    capture('idle')
    page.evaluate('input.focus()')
    _settle(page)
    capture('focused')
    labels = []
    for text, label in [('H', 'H'), ('e', 'He'), ('l', 'Hel'), ('l', 'Hell'), ('o', 'Hello'), (' ', 'space'), ('V', 'Hello-V'), ('e', 'Hello-Ve'), ('yro', 'Hello-Veyro')]:
        labels.append(label)
        _insert(page, text)
        _settle(page)
        if label == 'space':
            page.evaluate("""window.actualStrike = __lastVisualStrike;
                actualStrike.pause(); actualStrike.currentTime = 57;
                arm.parentElement.getAnimations().forEach(a => {a.pause(); a.currentTime = 57});""")
        else:
            page.evaluate("""input.nextElementSibling.querySelector('.composer-typebar-arm').getAnimations().forEach(a => a.finish());""")
        capture(label)
        if label == 'space':
            page.evaluate("""actualStrike.finish();
                arm.parentElement.getAnimations().forEach(a => a.finish());""")
    page.evaluate('input.setSelectionRange(1, 1)')
    _settle(page)
    capture('backward')
    page.evaluate("input.setSelectionRange(input.value.length, input.value.length); input.closest('.input-box').style.transform = 'scale(.9)'; window.dispatchEvent(new Event('resize'))")
    _settle(page)
    capture('scaled')
    m = evidence['scaled']
    scale = m['box']['width'] / evidence['Hello-Veyro']['box']['width']
    projected_caret = m['field']['x'] + m['light'][0] * scale
    assert m['carriage']['x'] + m['carriage']['width'] / 2 == pytest.approx(projected_caret, abs=1.5)
    page.evaluate("input.closest('.input-box').style.removeProperty('transform'); window.dispatchEvent(new Event('resize'))")
    page.call('Emulation.setPageScaleFactor', {'pageScaleFactor': 1.25}, session_id=page.session_id)
    _insert(page, 'x')
    _settle(page)
    capture('zoomed')
    page.call('Emulation.setPageScaleFactor', {'pageScaleFactor': 1}, session_id=page.session_id)
    page.evaluate("input.setSelectionRange(input.value.length, input.value.length)")
    _insert(page, '\nAaj नमस्ते ' + 'wrapping words ' * 8)
    _settle(page)
    page.evaluate("input.nextElementSibling.querySelector('.composer-typebar-arm').getAnimations().forEach(a => a.finish())")
    capture('multiline')
    page.evaluate("applyTheme('dark', false)")
    _settle(page)
    capture('dark')
    (OUT / f'repair-after-{width}-{mode}.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    assert evidence['idle']['wrapperCSS']['display'] == 'none'
    assert evidence['focused']['wrapperCSS']['display'] == 'block'
    xs = [evidence[label]['carriage']['x'] for label in labels]
    assert all(b - a >= 5 for a, b in zip(xs, xs[1:])), xs
    assert evidence['backward']['carriage']['x'] == pytest.approx(xs[0], abs=.1)
    assert evidence['Hello-Veyro']['light'][0] - evidence['H']['light'][0] == pytest.approx(100, abs=1)
    assert evidence['backward']['light'][0] == pytest.approx(evidence['H']['light'][0])
    for label in ['focused'] + labels + ['backward', 'multiline']:
        m = evidence[label]
        assert m['wrapperCSS']['display'] == 'block'
        assert m['rail']['height'] >= 3
        assert m['carriage']['width'] >= 26 and m['carriage']['height'] >= 7
        assert m['indicators']['width'] >= 3
        if label == 'multiline':
            # Native text remains on top, even when the last visible row is
            # clipped by the textarea's own scrolling viewport.
            assert int(m['fieldCSS']['zIndex']) > int(m['wrapperCSS']['zIndex'])
        assert m['carriage']['top'] < m['rail']['bottom'] and m['carriage']['bottom'] >= m['rail']['top']
        for button in m['buttons']:
            if button['width'] and button['height']:
                c = m['carriage']
                assert not (c['left'] < button['right'] and c['right'] > button['left'] and c['top'] < button['bottom'] and c['bottom'] > button['top']), (label, c, button)
        if label != 'multiline':
            assert m['rail'] == evidence['focused']['rail']
            assert m['box'] == evidence['idle']['box']
    pose = evidence['space']
    impact_y = min(pose['field']['bottom'], pose['field']['top'] + pose['light'][1] + pose['fontSize'] * .32)
    assert pose['arm']['top'] == pytest.approx(impact_y, abs=1.5)
    assert evidence['dark']['wrapperCSS']['display'] == 'none'
    # Compare the actual warm paint beyond the glyphs at each end of the draft.
    def warmth(label, position):
        m = evidence[position]
        x = round(m['field']['x'] + m['light'][0] + 22)
        y = round(m['field']['y'] + m['light'][1] + 8)
        with Image.open(OUT / f'repair-after-{width}-{mode}-{label}.png') as shot:
            rgb = tuple(median(c) for c in zip(*shot.convert('RGB').crop((x-2, y-2, x+2, y+2)).getdata()))
            return rgb[0] - rgb[2]
    assert warmth('H', 'H') > warmth('Hello-Veyro', 'H')
    assert warmth('Hello-Veyro', 'Hello-Veyro') > warmth('H', 'Hello-Veyro')
    assert page.evaluate('window.__premiumErrors') == []
    assert page.runtime_errors() == []
