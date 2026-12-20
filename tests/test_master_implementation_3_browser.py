"""Edge acceptance tests for the final conversation and composer batch."""

import json
import os
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from database import create_conversation, save_message
from services.ai import ProviderTextStream
from tests.test_structured_conversations import choices, fenced

expect = pytest.importorskip("playwright.sync_api").expect


def screenshot(page, name):
    if directory := os.getenv("VEYRO_BATCH3_SCREENSHOTS"):
        path = Path(directory)
        path.mkdir(exist_ok=True, parents=True)
        page.screenshot(path=path / f"{name}.png")


@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)])
def test_sidebar_brand_left_toggle_right_and_combined_menus(ui, width, height):
    page, _, errors = ui
    page.set_viewport_size({"width": width, "height": height})
    if width < 769:
        page.locator("#mobileMenuBtn").click()
    toggle = page.locator("#sidebarToggle")
    expect(toggle).to_have_attribute("aria-expanded", "true")
    expect(page.locator(".sidebar-brand-image")).to_be_visible()
    expect(page.locator("#sidebarBrandName")).to_be_visible()
    expect(page.locator(".sidebar-header button")).to_have_count(1)
    assert page.locator("#sidebarBrandName").bounding_box()["x"] < toggle.bounding_box()["x"]
    assert page.locator(".topbar").get_by_text("Veyro", exact=True).count() == 0
    screenshot(page, f"sidebar-close-{width}")
    toggle.focus()
    page.keyboard.press("Enter")
    expect(toggle).to_have_attribute("aria-expanded", "false")
    if width < 769:
        expect(page.locator("#mobileMenuBtn")).to_be_focused()
    else:
        expect(toggle).to_be_focused()
        toggle.blur()
        expect(page.locator(".sidebar-toggle-logo")).to_have_css("opacity", "1")
        toggle.press("Enter")
        expect(toggle).to_have_attribute("aria-expanded", "true")

    def tools():
        return page.locator('#attachMenu [role="menuitem"]:visible > span:not([aria-hidden])')

    page.locator("#attachBtn").click()
    expect(tools()).to_have_text(["Image", "Document", "Camera"])
    screenshot(page, f"normal-plus-{width}")
    page.evaluate("userPreferences.composer_mode = 'compact'; renderInterfacePreferences()")
    expect(tools()).to_have_text(["Image", "Document", "Camera", "Generate Image/Video", "Video + Voice", "Plugins & Skills"])
    screenshot(page, f"compact-plus-{width}")
    assert page.locator("#attachMenu").evaluate("""node => {
        const r = node.getBoundingClientRect();
        return r.top >= 0 && r.left >= 0 && r.right <= innerWidth;
    }""")
    page.locator("#attachGenerateMedia").click()
    expect(tools()).to_have_text(["Back", "Generate image", "Generate video"])
    page.locator("#generateVideo").click()
    expect(page.locator("#mediaComposerModeLabel")).to_have_text("Generate Video")
    page.locator("#cancelMediaComposerMode").click()
    page.locator("#attachBtn").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#attachImage")).to_be_focused()
    page.keyboard.press("End")
    expect(page.locator("#attachPlugins")).to_be_focused()
    page.keyboard.press("Escape")
    expect(page.locator("#attachMenu")).to_be_hidden()
    expect(page.locator("#attachBtn")).to_be_focused()
    page.locator("#attachBtn").click()
    with page.expect_file_chooser() as chooser:
        page.locator("#attachCamera").click()
    assert chooser.value.element.get_attribute("capture") == "environment"
    expect(page.locator("#attachMenu")).to_be_hidden()
    if width < 769:
        page.set_viewport_size({"width": width, "height": 340})
        page.locator("#attachBtn").click()
        assert page.locator("#attachMenu").evaluate("""menu => {
            const rect = menu.getBoundingClientRect();
            return rect.top >= 4 && rect.bottom <= visualViewport.height && menu.scrollHeight > menu.clientHeight;
        }""")
        page.locator("#attachBtn").focus()
        page.keyboard.press("Escape")
        expect(page.locator("#attachMenu")).to_be_hidden()
    assert errors == []


@pytest.mark.parametrize("mode,activation", [("normal", "Enter"), ("compact", "click")])
def test_send_plane_is_accepted_once_and_respects_motion(ui, mode, activation):
    page, _, errors = ui
    page.set_viewport_size({"width": 1440, "height": 900})
    page.evaluate("""mode => {
        userPreferences.composer_mode = mode;
        renderInterfacePreferences();
        applyTheme('monochrome');
    }""", mode)
    page.evaluate("""() => {
        window.studyFlights = [];
        const animate = Element.prototype.animate;
        Element.prototype.animate = function (...args) {
            const animation = animate.apply(this, args);
            if (this.classList.contains('send-flight-plane')) {
                window.studyFlights.push(animation);
                animation.pause();
                animation.currentTime = 120;
            }
            return animation;
        };
    }""")
    requests = []

    def reply(route):
        requests.append(route.request.post_data)
        if "Reject this draft" in requests[-1]:
            route.fulfill(status=400, json={"error": "Rejected by fixture", "error_code": "invalid_message"})
            return
        frames = [
            {"type": "accepted", "conversation_id": 50, "user_message_id": 100 + len(requests)},
            {"type": "delta", "text": "Reply streamed."},
            {"type": "final", "conversation_id": 50, "user_message_id": 100 + len(requests),
             "assistant_message_id": 200 + len(requests), "reply": "Reply streamed.", "streamed": True},
        ]
        route.fulfill(status=200, content_type="application/x-ndjson",
                      body="\n".join(json.dumps(frame) for frame in frames) + "\n")

    page.route("**/ask", reply)
    input_box = page.locator("#message")
    send = page.locator("#sendBtn")
    input_box.fill("Send a message")
    input_box.press("Shift+Enter")
    assert "\n" in input_box.input_value()
    input_box.fill("Send a message")
    if activation == "Enter":
        input_box.press("Enter")
    else:
        send.click()
    expect(page.locator("#chat .message.ai .text")).to_have_text("Reply streamed.")
    assert len(requests) == 1
    expect(page.locator(".send-flight-plane")).to_be_visible()
    if os.getenv("VEYRO_BATCH3_SCREENSHOTS"):
        for time in (120, 265):
            page.evaluate("time => studyFlights[0].currentTime = time", time)
            screenshot(page, f"plane-{mode}-{time}ms")
    page.evaluate("studyFlights[0].finish()")
    expect(page.locator(".send-flight-plane")).to_have_count(0)
    input_box.fill("Reject this draft")
    input_box.press("Enter")
    expect(page.locator("#attachmentError")).to_contain_text("Rejected by fixture")
    assert page.evaluate("studyFlights.length") == 1
    page.emulate_media(reduced_motion="reduce")
    input_box.fill("A quiet send")
    if activation == "Enter":
        input_box.press("Enter")
    else:
        send.click()
    expect(page.locator("#chat .message.ai .text")).to_have_count(2)
    assert page.evaluate("studyFlights.length") == 1
    assert len(requests) == 3 and errors == []


def test_interactive_cards_chart_fallback_and_history(ui, browser_owner, monkeypatch):
    page, _, errors = ui
    page.set_viewport_size({"width": 1440, "height": 900})
    conversation = create_conversation(browser_owner, "Structured response test")
    other = create_conversation(browser_owner, "Other conversation")
    bands = []
    for kind in ("bar", "line", "pie"):
        bands.append(fenced({"type": kind, "title": f"{kind.title()} chart", "labels": ["Alpha", "Beta", "Gamma"],
                             "values": [12, 18, 15]}, "chart"))
    response = "Here are **three views** of your data.\n\n" + "\n\n".join(bands)
    response += "\n\n" + fenced({"type": "visual", "version": 1, "kind": "icon", "icon": "chart", "caption": "Same units in all three views"})
    response += "\n\n" + fenced(choices("multiple"))
    response += "\n\n" + fenced({"type": "bar", "labels": ["Unsupported"], "values": [4000]}, "chart")

    def stream(messages, **_kwargs):
        text = "Continuing with your selected options." if "My selection:" in messages[-1]["content"] else response
        return ProviderTextStream("fixture", "fixture", iter([text[:37], text[37:]]))

    monkeypatch.setattr("app.stream_text", stream)
    page.reload()
    page.get_by_text("Structured response test", exact=True).click()
    page.wait_for_function("id => activeConversationId === id", arg=conversation)
    page.locator("#message").fill("Visualize the numbers 12, 18, and 15.")
    page.locator("#message").press("Enter")
    expect(page.locator(".veyro-response-options")).to_have_count(1)
    for kind in ("bar", "line", "pie"):
        card = page.locator(f".veyro-chart[data-chart-type={kind}]")
        expect(card).to_be_visible()
        card.scroll_into_view_if_needed()
        screenshot(page, f"chart-{kind}")
    expect(page.locator("#chat")).to_contain_text("This response component could not be displayed.")
    expect(page.locator(".veyro-response-visual")).to_contain_text("Same units")
    form = page.locator(".veyro-response-options")
    action = form.get_by_role("button", name="Continue")
    expect(action).to_be_disabled()
    form.get_by_role("checkbox", name="Clear", exact=False).check()
    form.get_by_role("checkbox", name="Warm", exact=False).check()
    screenshot(page, "interactive-selected")
    with page.expect_response(lambda reply: urlsplit(reply.url).path == "/ask"):
        action.click()
    expect(page.locator("#chat")).to_contain_text("Continuing with your selected options.")
    expect(form.get_by_role("status")).to_have_text("Selection submitted")
    screenshot(page, "interactive-continuation")
    page.get_by_text("Other conversation", exact=True).click()
    expect(form).to_have_count(0)
    page.get_by_text("Structured response test", exact=True).click()
    expect(form.get_by_role("status")).to_have_text("Selection submitted")
    expect(form.get_by_role("checkbox", name="Warm", exact=False)).to_be_checked()
    page.set_viewport_size({"width": 390, "height": 844})
    page.evaluate("applyTheme('monochrome'); applyAccent('#e1484d')")
    form.scroll_into_view_if_needed()
    assert page.locator("#chat").evaluate("chat => chat.scrollWidth === chat.clientWidth")
    screenshot(page, "interactive-mobile")
    assert errors == []


def test_attachment_acceptance_and_cancelled_rapid_submissions(ui):
    import base64

    page, _, errors = ui
    page.evaluate("""() => {
        const fetch = window.fetch;
        window.sendProbe = { requests: [], aborted: 0, launched: 0 };
        const animate = Element.prototype.animate;
        Element.prototype.animate = function (...args) {
            if (this.classList.contains('send-flight-plane')) sendProbe.launched++;
            return animate.apply(this, args);
        };
        window.fetch = (url, options) => {
            if (url !== '/ask') return fetch(url, options);
            const files = options.body.getAll('attachments').map(file => file.name);
            sendProbe.requests.push(files);
            if (files.length) {
                return Promise.resolve(new Response(JSON.stringify({
                    reply: 'Image accepted.', conversation_id: 90, user_message_id: 91,
                    assistant_message_id: 92
                }), {headers: {'Content-Type': 'application/json'}}));
            }
            return new Promise((resolve, reject) => options.signal.addEventListener('abort', () => {
                sendProbe.aborted++;
                reject(new DOMException('Aborted', 'AbortError'));
            }, {once:true}));
        };
    }""")
    input_box = page.locator("#message")
    input_box.fill("Cancel this request")
    input_box.press("Enter")
    input_box.press("Enter")
    page.wait_for_function("sendProbe.requests.length === 1")
    page.locator("#sendBtn").click()
    page.wait_for_function("sendProbe.aborted === 1 && !askInFlight")
    assert page.evaluate("sendProbe.launched") == 0
    input_box.fill("Inspect the image")
    page.locator("#imageInput").set_input_files({
        "name": "example.png", "mimeType": "image/png",
        "buffer": base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jNWsAAAAASUVORK5CYII="),
    })
    input_box.press("Enter")
    expect(page.locator("#chat")).to_contain_text("Image accepted.")
    assert page.evaluate("sendProbe.requests") == [[], ["example.png"]]
    assert page.evaluate("sendProbe.launched") == 1
    assert not errors
