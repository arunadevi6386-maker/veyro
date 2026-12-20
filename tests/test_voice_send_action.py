"""Phase 6 Voice/Send primary-action state and UI regressions."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
SCRIPT = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
COMPACT_CSS = (ROOT / "static" / "composer_compact.css").read_text(encoding="utf-8")
SPEECH_SCRIPT = (ROOT / "static" / "speech_to_text.js").read_text(encoding="utf-8")


def function_scope(name: str, next_name: str) -> str:
    return SCRIPT.split(f"function {name}", 1)[1].split(f"function {next_name}", 1)[0]


def wait_for_action(page, action: str) -> None:
    page.wait_for_function(
        "expected => document.getElementById('sendBtn').dataset.primaryAction === expected",
        arg=action,
    )


def test_one_authoritative_reconciler_uses_existing_send_eligibility_and_priority():
    state = function_scope("primaryComposerActionState()", "schedulePrimaryComposerActionUpdate()")
    render = function_scope("renderPrimaryComposerAction()", "setMobileCompactGestureState(state)")

    assert SCRIPT.count("function primaryComposerActionState()") == 1
    assert SCRIPT.count("function renderPrimaryComposerAction()") == 1
    assert 'return composerHasSendableContent() ? "send" : "voice"' in state
    assert state.index("speechPrimaryActionState()") < state.index("askInFlight")
    assert state.index("askInFlight") < state.index("isMediaComposerMode()")
    assert state.index("isMediaComposerMode()") < state.index("composerHasSendableContent()")
    for action in ("voice", "send", "media", "sending", "recording", "finalizing"):
        assert action in render


def test_voice_entry_is_isolated_from_mic_and_existing_send_pipeline():
    voice = function_scope("handleVoiceEntry()", "handleSendButtonPointerDown(event)")
    click = function_scope("handleSendButtonClick(event)", "isCompactPrimaryActionLayout()")
    compact_activate = function_scope(
        "activateMobileCompactPrimaryAction()",
        "beginMobileCompactPrimaryGesture(event)",
    )

    assert "window.VeyroVoiceMode?.open" in voice
    assert "VeyroSpeechToText" not in voice
    assert "sendMessage" not in voice
    assert 'primaryAction === "voice"' in click
    assert 'state === "voice"' in compact_activate
    assert "sendMessage()" in click
    assert "sendMessage()" in compact_activate


def test_compact_hold_drag_mic_and_stt_session_architecture_remain_separate():
    rail = TEMPLATE.split('id="mobileCompactActionRail"', 1)[1].split('id="sendBtn"', 1)[0]
    hold = function_scope(
        "beginMobileCompactPrimaryGesture(event)",
        "mobileCompactQuickActionAtPoint(clientX, clientY)",
    )

    assert 'data-mobile-compact-quick-action="speech"' in rail
    assert 'data-composer-quick-action-source="speech"' in TEMPLATE
    assert 'id="micBtn"' in TEMPLATE
    assert "MOBILE_COMPACT_PRIMARY_HOLD_MS = 300" in SCRIPT
    assert "openMobileCompactActionRail()" in hold
    for control in ("pauseSpeechToText", "resumeSpeechToText", "cancelSpeechToText"):
        assert f"function {control}()" in SPEECH_SCRIPT
    assert "speechOperationId" in SPEECH_SCRIPT
    assert "operationId !== speechOperationId" in SPEECH_SCRIPT
    assert "finishAndSend: finishAndSendSpeech" in SPEECH_SCRIPT


def test_initial_voice_markup_theme_safety_and_cache_busters_are_versioned():
    button = TEMPLATE.split('id="sendBtn"', 1)[1].split("</button>", 1)[0]

    assert 'data-primary-action="voice"' in button
    assert 'title="Open Voice mode"' in button
    assert 'fa-solid fa-wave-square' in button
    for action in ("voice", "send"):
        assert f'.bottom #sendBtn[data-primary-action="{action}"] > i' in COMPACT_CSS
    assert 'html[data-theme] .bottom #sendBtn[data-primary-action="voice"]' in COMPACT_CSS
    assert "composer-islands-v21" in TEMPLATE
    assert "final-ui-v10" in TEMPLATE


def test_input_and_mode_changes_share_one_listener_and_one_scheduler():
    event_section = SCRIPT.split("// EVENTS", 1)[1].split("// ATTACH BUTTON", 1)[0]
    input_listener = event_section.split('input.addEventListener("input"', 1)[1].split(
        "if (generatePromptBtn)", 1
    )[0]
    mode_renderer = function_scope("renderInterfacePreferences()", "normaliseInterfaceSize(value)")

    assert event_section.count('input.addEventListener("input"') == 1
    assert "schedulePrimaryComposerActionUpdate()" in input_listener
    assert "schedulePrimaryComposerActionUpdate()" in mode_renderer
    assert 'document.addEventListener("veyro:speech-statechange", schedulePrimaryComposerActionUpdate)' in SCRIPT
    assert 'new MutationObserver(schedulePrimaryComposerActionUpdate)' in SCRIPT


def test_empty_media_mode_is_owned_by_media_instead_of_voice():
    state = function_scope("primaryComposerActionState()", "schedulePrimaryComposerActionUpdate()")
    renderer = function_scope("renderPrimaryComposerAction()", "setMobileCompactGestureState(state)")

    assert 'if (isMediaComposerMode()) return "media"' in state
    assert 'state === "media"' in renderer
    assert "Generate ${mediaModeLabel(composerMode)}" in renderer


def test_voice_send_voice_cycles_normal_compact_multiline_and_mode_switches(ui):
    page, _, errors = ui
    send = page.locator("#sendBtn")
    message = page.locator("#message")

    wait_for_action(page, "voice")
    assert send.get_attribute("aria-label") == "Open Voice mode"

    for _ in range(20):
        message.fill("H")
        wait_for_action(page, "send")
        message.fill("")
        wait_for_action(page, "voice")

    message.fill("   \n\t")
    wait_for_action(page, "voice")
    message.fill("first line\nsecond line")
    wait_for_action(page, "send")

    for index in range(20):
        expected_mode = "compact" if index % 2 else "normal"
        page.evaluate(
            "mode => { userPreferences.composer_mode = mode; renderInterfacePreferences(); }",
            expected_mode,
        )
        wait_for_action(page, "send")

    page.evaluate("userPreferences.composer_mode = 'compact'; renderInterfacePreferences();")
    page.wait_for_function(
        "document.querySelector('.input-box').dataset.compactExpanded === 'true'"
    )
    assert send.get_attribute("aria-label") == "Send message"

    message.fill("")
    wait_for_action(page, "voice")
    page.evaluate("window.__voiceEntryCalls = 0; window.VeyroVoiceMode = { open() { window.__voiceEntryCalls += 1; } };")
    send.click()
    assert page.evaluate("window.__voiceEntryCalls") == 1
    assert not errors


def test_recording_paused_cancel_media_and_exactly_once_compact_gesture(ui):
    page, _, errors = ui
    page.set_viewport_size({"width": 390, "height": 844})
    page.evaluate("""() => {
        userPreferences.composer_mode = 'compact';
        renderInterfacePreferences();
        window.__speechState = 'idle';
        window.__finishCalls = 0;
        window.VeyroSpeechToText = {
            state: () => window.__speechState,
            finishAndSend: () => { window.__finishCalls += 1; return true; }
        };
    }""")
    message = page.locator("#message")
    send = page.locator("#sendBtn")

    message.fill("")
    wait_for_action(page, "voice")
    page.evaluate("window.__speechState = 'listening'; document.dispatchEvent(new CustomEvent('veyro:speech-statechange'));")
    wait_for_action(page, "recording")
    assert send.get_attribute("aria-label") == "Finish recording and send"
    assert "fa-stop" in send.locator("i").get_attribute("class")

    page.evaluate("window.__speechState = 'paused'; document.dispatchEvent(new CustomEvent('veyro:speech-statechange'));")
    wait_for_action(page, "recording")
    assert send.get_attribute("aria-label") == "Finish recording and send"

    page.evaluate("window.__speechState = 'idle'; document.dispatchEvent(new CustomEvent('veyro:speech-statechange'));")
    wait_for_action(page, "voice")
    message.fill("draft")
    wait_for_action(page, "send")
    page.evaluate("window.__speechState = 'paused'; document.dispatchEvent(new CustomEvent('veyro:speech-statechange'));")
    wait_for_action(page, "recording")
    page.evaluate("window.__speechState = 'idle'; document.dispatchEvent(new CustomEvent('veyro:speech-statechange'));")
    wait_for_action(page, "send")

    message.fill("")
    page.evaluate("enterMediaComposerMode('image')")
    wait_for_action(page, "media")
    assert send.get_attribute("aria-label") == "Generate Image"
    page.evaluate("resetComposerMediaMode()")
    wait_for_action(page, "voice")

    page.evaluate("window.__voiceEntryCalls = 0; window.VeyroVoiceMode = { open() { window.__voiceEntryCalls += 1; } };")
    box = send.bounding_box()
    page.dispatch_event("#sendBtn", "pointerdown", {
        "pointerId": 71, "pointerType": "touch", "button": 0,
        "clientX": box["x"] + box["width"] / 2,
        "clientY": box["y"] + box["height"] / 2,
    })
    page.wait_for_function("document.querySelector('#mobileCompactActionRail').getAttribute('aria-hidden') === 'false'")
    assert page.locator("#mobileCompactActionRail").get_attribute("aria-hidden") == "false"
    assert page.locator('[data-mobile-compact-quick-action="speech"]').count() == 1
    assert page.evaluate("window.__voiceEntryCalls") == 0
    page.dispatch_event("#sendBtn", "pointercancel", {"pointerId": 71, "pointerType": "touch"})

    message.fill("x")
    wait_for_action(page, "send")
    calls = page.evaluate("""() => {
        window.__sendCalls = 0;
        sendMessage = () => { window.__sendCalls += 1; };
        const button = document.getElementById('sendBtn');
        const init = { bubbles: true, cancelable: true, pointerId: 72, pointerType: 'touch', button: 0 };
        button.dispatchEvent(new PointerEvent('pointerdown', init));
        button.dispatchEvent(new PointerEvent('pointerup', init));
        button.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, detail: 1 }));
        return window.__sendCalls;
    }""")
    assert calls == 1
    assert not errors


@pytest.mark.parametrize(
    ("mode", "viewport"),
    [
        ("normal", {"width": 1280, "height": 900}),
        ("compact", {"width": 820, "height": 900}),
        ("compact", {"width": 390, "height": 844}),
    ],
)
def test_voice_and_send_icons_remain_visible_and_dimensionally_stable(ui, mode, viewport):
    page, _, errors = ui
    page.set_viewport_size(viewport)
    page.evaluate(
        "mode => { userPreferences.composer_mode = mode; renderInterfacePreferences(); }",
        mode,
    )
    message = page.locator("#message")
    send = page.locator("#sendBtn")

    for theme in ("light", "dark", "glass"):
        page.evaluate("theme => { document.documentElement.dataset.theme = theme; }", theme)
        message.fill("")
        wait_for_action(page, "voice")
        voice_box = send.bounding_box()
        voice_style = send.locator("i").evaluate("""icon => {
            const style = getComputedStyle(icon);
            return { display: style.display, visibility: style.visibility, opacity: Number(style.opacity), color: style.color };
        }""")
        message.fill("H")
        wait_for_action(page, "send")
        send_box = send.bounding_box()
        send_style = send.locator("i").evaluate("""icon => {
            const style = getComputedStyle(icon);
            return { display: style.display, visibility: style.visibility, opacity: Number(style.opacity), color: style.color };
        }""")

        for style in (voice_style, send_style):
            assert style["display"] != "none"
            assert style["visibility"] == "visible"
            assert style["opacity"] == 1
            assert style["color"] not in ("transparent", "rgba(0, 0, 0, 0)")
        assert abs(voice_box["width"] - send_box["width"]) < 0.1
        assert abs(voice_box["height"] - send_box["height"]) < 0.1
        # Grid tracks and the centered composer can shift by part of the page
        # scrollbar gutter when helper content changes; reject a real jump.
        assert abs(voice_box["x"] - send_box["x"]) <= 8

    assert not errors
