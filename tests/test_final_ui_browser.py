"""Optional real-browser regressions. Requires Playwright and local Chromium.

Uses a disposable test database and an ephemeral loopback Flask server only.
Set VEYRO_TEST_BROWSER_EXECUTABLE when Chromium is not installed by Playwright.
"""
import os
import pathlib
import threading

import pytest
from werkzeug.serving import make_server

from app import app
from tests.test_topbar_preferences import owners, login

ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def browser():
    api = pytest.importorskip("playwright.sync_api")
    with api.sync_playwright() as playwright:
        executable = os.environ.get("VEYRO_TEST_BROWSER_EXECUTABLE")
        instance = playwright.chromium.launch(headless=True, executable_path=executable)
        yield instance
        instance.close()


@pytest.fixture(scope="module")
def server_url():
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join(timeout=5)


@pytest.fixture
def ui(browser, server_url, owners):
    client = app.test_client()
    login(client, owners[0])
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    context.add_cookies([{"name": app.config["SESSION_COOKIE_NAME"], "value": client.get_cookie(app.config["SESSION_COOKIE_NAME"]).value, "url": server_url}])
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(server_url)
    page.wait_for_function("document.documentElement.dataset.desktopTopbarMode === 'normal'")
    page.wait_for_function("typeof userPreferences !== 'undefined' && !savingSettings.size")
    yield page, client, errors
    context.close()


def saved(page):
    page.wait_for_function("!savingSettings.size")


@pytest.mark.parametrize("viewport", [
    {"width": 1280, "height": 900},
    {"width": 820, "height": 900},
    {"width": 390, "height": 844},
])
@pytest.mark.parametrize("theme", ["dark", "light", "glass"])
def test_response_action_menu_owns_three_distinct_layout_rows(ui, viewport, theme):
    page, _, errors = ui
    page.set_viewport_size(viewport)
    page.evaluate('''theme => {
        document.documentElement.dataset.theme = theme;
        document.getElementById('welcomeScreen').style.display = 'none';
        addMessage('AI', 'Response menu layout probe', 'ai', {
            messageId: 987654,
            conversationId: 987654,
        });
    }''', theme)
    page.locator('.assistant-response-actions [data-regenerate="true"]').last.click()
    rows = page.locator(".message-action-menu-row")
    assert rows.count() == 3
    boxes = [rows.nth(index).bounding_box() for index in range(3)]
    assert all(box and box["height"] >= 44 for box in boxes)
    assert all(
        boxes[index]["y"] + boxes[index]["height"] <= boxes[index + 1]["y"]
        for index in range(2)
    )
    menu = page.locator(".message-action-menu")
    assert menu.bounding_box()["height"] >= 3 * 44
    assert menu.get_attribute("data-layout-integrity") == "valid"
    surface = menu.evaluate(r'''node => {
        const style = getComputedStyle(node);
        const channels = style.backgroundColor.match(/[\d.]+/g)?.map(Number) || [];
        return {
            alpha: channels.length > 3 ? channels[3] : 1,
            backgroundImage: style.backgroundImage,
            opacity: Number(style.opacity),
        };
    }''')
    assert surface == {"alpha": 1, "backgroundImage": "none", "opacity": 1}
    assert not errors


def test_successful_unusable_ask_response_exposes_persistent_refresh(ui):
    page, _, errors = ui
    page.route("**/ask", lambda route: route.fulfill(status=200, json={
        "conversation_id": 321,
        "user_message_id": 654,
        "assistant_message_id": 987,
    }))
    page.locator("#message").fill("Exercise the invalid success contract")
    page.locator("#sendBtn").click()
    notice = page.locator("#attachmentError")
    notice.wait_for(state="visible")
    assert notice.get_attribute("data-notice-reload-required") == "true"
    assert notice.get_attribute("data-notice-persistent") == "true"
    assert notice.get_by_role("button", name="Refresh Veyro").is_visible()
    assert notice.get_by_role("button", name="Dismiss attachment notice").is_visible()
    page.wait_for_timeout(5200)
    assert notice.is_visible()
    assert not errors


@pytest.mark.parametrize("viewport", [
    {"width": 1280, "height": 900},
    {"width": 820, "height": 900},
    {"width": 390, "height": 844},
])
def test_compact_attachment_notice_and_typebar_are_one_flow_stack(ui, viewport):
    page, _, errors = ui
    page.set_viewport_size(viewport)
    page.evaluate('''() => {
        userPreferences.composer_mode = 'compact';
        renderInterfacePreferences();
        enterMediaComposerMode('video_with_voice');
        const preview = document.getElementById('imagePreview');
        preview.replaceChildren(Object.assign(document.createElement('div'), {
            className: 'attachment-preview-item', textContent: 'attachment.pdf'
        }));
        preview.style.display = 'flex';
        document.getElementById('composerAttachmentLane').hidden = false;
        showAttachmentError('Composer-local notice');
    }''')
    attachment = page.locator("#composerAttachmentLane")
    notice = page.locator("#attachmentError")
    state = page.locator("#mediaComposerMode")
    stack = page.locator("#compactComposerAuxStack")
    composer = page.locator(".bottom .input-box")
    attachment_box = attachment.bounding_box()
    notice_box = notice.bounding_box()
    state_box = state.bounding_box()
    stack_box = stack.bounding_box()
    composer_box = composer.bounding_box()
    assert attachment_box["y"] + attachment_box["height"] <= notice_box["y"]
    assert notice_box["y"] + notice_box["height"] <= state_box["y"]
    assert state_box["y"] + state_box["height"] <= composer_box["y"]
    assert notice.evaluate("node => getComputedStyle(node.parentElement).position") == "static"
    assert state.evaluate("node => node.parentElement.id") == "composerStateLane"
    measured = page.locator("html").evaluate(
        "node => parseFloat(getComputedStyle(node).getPropertyValue('--compact-composer-aux-height'))"
    )
    assert abs(measured - stack_box["height"]) <= 1
    assert not errors


def test_mobile_hidden_topbar_releases_its_flex_height_in_compact(ui):
    page, _, errors = ui
    page.set_viewport_size({"width": 390, "height": 844})
    geometry = page.evaluate('''async () => {
        userPreferences.composer_mode = 'compact';
        userPreferences.mobile_topbar_visible = true;
        renderInterfacePreferences();
        renderTopbarPreferences();
        await new Promise(requestAnimationFrame);
        const chat = document.getElementById('chat');
        const visible = chat.getBoundingClientRect();
        userPreferences.mobile_topbar_visible = false;
        renderTopbarPreferences();
        await new Promise(requestAnimationFrame);
        const hidden = chat.getBoundingClientRect();
        return {
            visible: { top: visible.top, height: visible.height },
            hidden: { top: hidden.top, height: hidden.height },
            topbarHidden: document.querySelector('.topbar').hidden,
            restoreVisible: !document.getElementById('hiddenTopbarMenuBtn').hidden,
        };
    }''')
    assert geometry["topbarHidden"] is True
    assert geometry["restoreVisible"] is True
    assert geometry["hidden"]["top"] <= geometry["visible"]["top"] - 50
    assert geometry["hidden"]["height"] >= geometry["visible"]["height"] + 50
    assert not errors


def test_compact_expansion_is_repeatable_and_media_placeholders_do_not_expand(ui):
    page, _, errors = ui
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(500)
    result = page.evaluate('''async () => {
        const textarea = document.getElementById('message');
        const box = document.querySelector('.bottom .input-box');
        const frame = () => new Promise(resolve => {
            setTimeout(() => requestAnimationFrame(resolve), 180);
        });
        const state = () => ({
            expanded: box.classList.contains('is-compact-expanded'),
            dataset: box.dataset.compactExpanded,
            height: box.getBoundingClientRect().height,
            textareaHeight: textarea.getBoundingClientRect().height,
            textareaClientHeight: textarea.clientHeight,
            textareaScrollHeight: textarea.scrollHeight,
            textareaInlineHeight: textarea.style.height,
            textareaComputedHeight: getComputedStyle(textarea).height,
            placeholder: textarea.placeholder,
        });

        textarea.value = '';
        userPreferences.composer_mode = 'compact';
        renderInterfacePreferences();
        await frame();
        const freshCompact = state();

        for (let index = 0; index < 12; index += 1) {
            userPreferences.composer_mode = 'normal';
            renderInterfacePreferences();
            await frame();
            userPreferences.composer_mode = 'compact';
            renderInterfacePreferences();
            await frame();
        }
        const repeatedCompact = state();

        const media = {};
        for (const mode of ['image', 'video', 'video_with_voice']) {
            enterMediaComposerMode(mode);
            await frame();
            media[mode] = state();
            resetComposerMediaMode();
            await frame();
        }

        textarea.value = 'First visual line\\nSecond visual line';
        textarea.dispatchEvent(new Event('input', { bubbles: true }));
        await frame();
        const multiline = state();
        textarea.value = 'Short line';
        textarea.dispatchEvent(new Event('input', { bubbles: true }));
        await frame();
        const shrunk = state();

        userPreferences.composer_mode = 'normal';
        renderInterfacePreferences();
        await frame();
        const normalParent = document.getElementById('mediaComposerMode').parentElement.className;
        userPreferences.composer_mode = 'compact';
        renderInterfacePreferences();
        await frame();

        return { freshCompact, repeatedCompact, media, multiline, shrunk, normalParent };
    }''')
    fresh = result["freshCompact"]
    repeated = result["repeatedCompact"]
    assert fresh["expanded"] is False and fresh["dataset"] == "false"
    assert repeated["expanded"] is False and repeated["dataset"] == "false"
    assert abs(repeated["height"] - fresh["height"]) <= 1
    assert abs(repeated["textareaHeight"] - fresh["textareaHeight"]) <= 1
    for media_state in result["media"].values():
        assert media_state["expanded"] is False
        assert media_state["dataset"] == "false"
        assert media_state["height"] <= fresh["height"] + 2
    assert result["multiline"]["expanded"] is True
    assert result["multiline"]["dataset"] == "true"
    assert result["shrunk"]["expanded"] is False
    assert result["shrunk"]["dataset"] == "false"
    assert abs(result["shrunk"]["height"] - fresh["height"]) <= 1
    assert "input-box" in result["normalParent"]
    assert not errors


@pytest.mark.parametrize("route", ["/login", "/register"])
def test_auth_pages_share_icon_motion_without_changing_password_action(browser, server_url, route):
    page = browser.new_page()
    try:
        page.goto(server_url + route)
        assert page.locator('script[src*="icon_motion.js"]').count() == 1
        page.evaluate('''() => {
            window.authMotionCalls = 0;
            const original = Element.prototype.animate;
            Element.prototype.animate = function(...args) { authMotionCalls++; return original.apply(this, args); };
        }''')
        toggle = page.locator("#togglePassword")
        toggle.hover()
        page.wait_for_timeout(350)
        assert page.evaluate("authMotionCalls") == 1
        toggle.click()
        assert page.locator("#password").get_attribute("type") == "text"
        assert page.evaluate("authMotionCalls") == 1
    finally:
        page.close()


def test_desktop_modes_restore_keyboard_persistence_and_composer(ui, tmp_path):
    page, client, errors = ui
    bar = page.locator(".topbar")
    assert abs(bar.bounding_box()["height"] - 48) <= 0.01
    composer = page.locator(".composer-region").bounding_box()
    page.evaluate("void saveUserPreference('desktop_topbar_mode', 'compact')")
    saved(page)
    assert bar.bounding_box()["height"] == 42
    assert page.locator("#subscriptionButton").is_visible()
    assert page.locator("#themeToggle").is_visible()
    page.screenshot(path=str(tmp_path / "desktop-compact.png"))
    page.locator("#themeToggle").focus()
    page.evaluate("void saveUserPreference('desktop_topbar_mode', 'hidden')")
    saved(page)
    assert not bar.is_visible()
    assert page.locator("#topbarRestoreBtn").is_visible()
    assert page.locator("#topbarRestoreBtn").evaluate("node => node === document.activeElement")
    assert page.locator(".composer-region").bounding_box() == composer
    assert client.get("/api/settings").json["preferences"]["desktop_topbar_mode"] == "hidden"
    page.reload()
    page.wait_for_function("document.querySelector('.topbar').hidden")
    page.locator("#topbarRestoreBtn").focus()
    page.keyboard.press("Enter")
    saved(page)
    assert abs(bar.bounding_box()["height"] - 48) <= 0.01
    assert not page.locator("#topbarRestoreBtn").is_visible()
    assert client.get("/api/settings").json["preferences"]["desktop_topbar_mode"] == "normal"
    assert not errors


def test_mobile_hidden_settings_account_theme_and_responsive_independence(ui, tmp_path):
    page, client, errors = ui
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator("#mobileMenuBtn").click()
    page.locator("#settingsBtn").click()
    page.locator("#settingsInterfaceTab").click()
    assert not page.locator(".interface-desktop-only").first.is_visible()
    assert page.locator(".interface-mobile-only").first.is_visible()
    page.locator('[data-interface-setting="mobile_topbar_visible"][data-interface-value="false"]').click()
    saved(page)
    page.locator("#settingsClose").click()
    assert not page.locator(".topbar").is_visible()
    page.locator("#hiddenTopbarMenuBtn").click()
    assert page.locator("#settingsBtn").is_visible()
    assert page.locator("#accountProfileBtn").is_visible()
    assert page.locator("#appearanceBtn").is_visible()
    page.locator("#settingsBtn").click()
    page.locator("#settingsAccountTab").click()
    assert page.locator("#openSubscriptionFromAccount").is_visible()
    page.locator("#settingsAppearanceTab").click()
    page.locator('[data-theme-choice="light"]').click()
    assert page.locator("html").get_attribute("data-theme") == "light"
    page.screenshot(path=str(tmp_path / "mobile-settings.png"))
    page.locator("#settingsClose").click()
    page.reload()
    page.wait_for_function("document.documentElement.dataset.mobileTopbarVisible === 'false'")
    assert page.locator("#hiddenTopbarMenuBtn").is_visible()
    page.screenshot(path=str(tmp_path / "mobile-hidden.png"))
    page.set_viewport_size({"width": 1280, "height": 900})
    assert page.locator(".topbar").is_visible()
    assert page.locator(".topbar").bounding_box()["height"] == 48
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator("#hiddenTopbarMenuBtn").click()
    page.locator("#settingsBtn").click()
    page.locator("#settingsInterfaceTab").click()
    page.locator('[data-interface-setting="mobile_topbar_visible"][data-interface-value="true"]').click()
    saved(page)
    assert page.locator(".topbar").is_visible()
    assert client.get("/api/settings").json["preferences"]["mobile_topbar_visible"] is True
    assert not errors


def test_failed_save_rolls_back_and_reports_outside_settings(ui):
    page, client, _ = ui
    page.route("**/api/settings", lambda route: route.fulfill(status=500, json={"error": "test failure"}) if route.request.method == "PATCH" else route.continue_())
    page.evaluate("void saveUserPreference('desktop_topbar_mode', 'hidden')")
    saved(page)
    assert page.locator(".topbar").bounding_box()["height"] == 48
    assert page.locator("#topbarSaveError").is_visible()
    assert client.get("/api/settings").json["preferences"]["desktop_topbar_mode"] == "normal"


def test_settings_get_cannot_overwrite_an_inflight_edit(ui):
    page, client, _ = ui
    before = client.get("/api/settings").json
    held = []
    page.route("**/api/settings", lambda route: held.append(route) if route.request.method == "GET" else route.continue_())
    page.locator("#settingsBtn").click()
    page.locator("#settingsInterfaceTab").click()
    page.evaluate("void saveUserPreference('desktop_topbar_mode', 'compact')")
    saved(page)
    assert held
    held[0].fulfill(json=before)
    page.wait_for_timeout(100)
    assert page.locator(".topbar").bounding_box()["height"] == 42
    assert page.locator("html").get_attribute("data-desktop-topbar-mode") == "compact"


def test_out_of_order_patch_snapshots_preserve_both_edits(ui):
    page, client, _ = ui
    held = []

    def handle(route):
        response = route.fetch()
        if route.request.method == "PATCH" and "desktop_topbar_mode" in route.request.post_data_json:
            held.append((route, response))
        else:
            route.fulfill(response=response)

    page.route("**/api/settings", handle)
    page.evaluate("void saveUserPreference('desktop_topbar_mode', 'compact')")
    page.wait_for_timeout(100)
    page.evaluate("void saveUserPreference('text_size', 'large')")
    page.wait_for_function("!savingSettings.has('text_size')")
    assert held
    held[0][0].fulfill(response=held[0][1])
    saved(page)
    assert page.locator("html").get_attribute("data-text-size") == "large"
    assert page.locator(".topbar").bounding_box()["height"] == 42
    prefs = client.get("/api/settings").json["preferences"]
    assert prefs["text_size"] == "large" and prefs["desktop_topbar_mode"] == "compact"


def test_hidden_mobile_access_clears_first_message(ui, tmp_path):
    page, _, _ = ui
    page.set_viewport_size({"width": 390, "height": 844})
    page.mouse.move(380, 830)
    page.wait_for_timeout(500)
    page.evaluate('''async () => {
        await saveUserPreference('mobile_topbar_visible', false);
        document.getElementById('welcomeScreen').style.display = 'none';
        addMessage('Veyro', 'The first message stays readable while the top bar is hidden.', 'ai');
        document.getElementById('chat').scrollTop = 0;
    }''')
    page.wait_for_timeout(300)
    page.screenshot(path=str(tmp_path / "mobile-hidden-message.png"))
    access = page.locator("#hiddenTopbarMenuBtn").bounding_box()
    for selector in (".message .name", ".message .text"):
        text = page.locator(selector).first.bounding_box()
        if text is None:
            continue  # The existing mobile UI intentionally hides sender names.
        assert access["y"] + access["height"] <= text["y"] or access["x"] + access["width"] <= text["x"] or text["x"] + text["width"] <= access["x"]


@pytest.mark.parametrize("mobile", [False, True])
@pytest.mark.parametrize("mode", ["normal", "compact", "hidden"])
def test_announcement_and_dismissal_preserve_layout(ui, monkeypatch, mobile, mode):
    import app as module
    original = module.public_runtime_settings
    monkeypatch.setattr(module, "public_runtime_settings", lambda: {**original(), "announcement_enabled": True, "announcement_text": "Local UI regression announcement", "announcement_expires_at": ""})
    page, client, _ = ui
    client.patch("/api/settings", json={"desktop_topbar_mode": mode, "mobile_topbar_visible": mode != "hidden"})
    page.set_viewport_size({"width": 390 if mobile else 1280, "height": 844 if mobile else 900})
    page.reload()
    page.wait_for_function("mode => userPreferences.desktop_topbar_mode === mode", arg=mode)
    announcement = page.locator("#siteAnnouncement")
    assert announcement.is_visible()
    frame = page.locator(".main").bounding_box()
    bar = page.locator(".topbar").bounding_box()
    announcement_box = announcement.bounding_box()
    expected_top = bar["y"] + bar["height"] if bar else frame["y"]
    composer = page.locator(".composer-region").bounding_box()
    if mode == "hidden":
        access = page.locator("#hiddenTopbarMenuBtn" if mobile else "#topbarRestoreBtn").bounding_box()
        if mobile:
            assert access["x"] + access["width"] <= announcement_box["x"] or announcement_box["x"] + announcement_box["width"] <= access["x"]
            assert 0 <= announcement_box["y"] - expected_top <= 10
        else:
            assert 0 <= announcement_box["y"] - (access["y"] + access["height"]) <= 16
            expected_top = access["y"] + access["height"]
    else:
        assert 0 <= announcement_box["y"] - expected_top <= 10
    page.locator("#dismissAnnouncement").click()
    assert not announcement.is_visible()
    assert page.locator(".composer-region").bounding_box() == composer
    assert abs(page.locator("#chat").bounding_box()["y"] - expected_top) <= 1


@pytest.fixture
def motion_page(browser):
    page = browser.new_page(has_touch=True)
    page.set_content('''<style>button {padding:20px} i {display:inline-block;width:16px;height:16px} @keyframes busy {to {transform:rotate(360deg)}} .is-sending i {animation:busy 1s linear infinite}</style>
        <button id="control"><i class="fa-solid fa-gear"></i><span>Settings</span></button>
        <button id="other">Other</button>''')
    page.evaluate('''() => {
        window.motionCalls = [];
        const original = Element.prototype.animate;
        Element.prototype.animate = function(frames, options) {
            motionCalls.push({frames, options}); return original.call(this, frames, options);
        };
    }''')
    page.add_script_tag(path=str(ROOT / "static/icon_motion.js"))
    yield page
    page.close()


def test_hover_finishes_once_internal_movement_and_reentry(motion_page):
    page = motion_page
    page.locator("#control").hover()
    page.wait_for_timeout(350)
    page.locator("#control i").hover()
    page.locator("#control span").hover()
    page.wait_for_timeout(350)
    assert page.evaluate("motionCalls.length") == 1
    assert page.locator("#control i").evaluate("node => node.getAnimations().length") == 0
    page.locator("#other").hover()
    page.locator("#control").hover()
    assert page.evaluate("motionCalls.length") == 2
    assert page.evaluate("motionCalls.every(call => call.options.iterations === 1 && call.frames.every(frame => Object.keys(frame).every(key => ['transform', 'opacity'].includes(key))))")


def test_touch_dynamic_control_and_no_compatibility_mouse_duplicate(motion_page):
    page = motion_page
    result = page.evaluate('''() => {
        const control = document.createElement('button');
        control.innerHTML = '<i class="fa-solid fa-copy"></i><span class="initials">SB</span><span class="status-dot"></span>';
        document.body.appendChild(control);
        let clicks = 0; control.onclick = () => clicks++;
        const touch = new PointerEvent('pointerdown', {bubbles:true, cancelable:true, pointerType:'touch', isPrimary:true});
        control.dispatchEvent(new PointerEvent('pointerover', {bubbles:true, pointerType:'touch'}));
        control.dispatchEvent(touch);
        control.dispatchEvent(new MouseEvent('mouseover', {bubbles:true}));
        control.click();
        return {clicks, prevented:touch.defaultPrevented, count:motionCalls.length};
    }''')
    assert result == {"clicks": 1, "prevented": False, "count": 1}


def test_real_touch_tap_dispatches_action_and_only_one_animation(motion_page):
    page = motion_page
    page.evaluate("document.querySelector('#control').onclick = () => window.tapDelivered = true")
    page.locator("#control").tap()
    page.wait_for_timeout(350)
    assert page.evaluate("window.tapDelivered") is True
    assert page.evaluate("motionCalls.length") == 1


def test_reduced_motion_and_functional_animation_priority(motion_page):
    page = motion_page
    page.locator("#control").hover()
    page.locator("#control").evaluate("node => node.classList.add('is-sending')")
    page.wait_for_timeout(30)
    assert page.locator("#control i").evaluate("node => node.getAnimations().every(animation => animation instanceof CSSAnimation)")
    page.locator("#other").hover()
    page.locator("#control").hover()
    assert page.evaluate("motionCalls.length") == 1
    page.locator("#control").evaluate("node => node.classList.remove('is-sending')")
    page.locator("#other").hover()
    page.locator("#control").hover()
    page.emulate_media(reduced_motion="reduce")
    page.wait_for_function("document.querySelector('#control i').getAnimations().length === 0")
    assert page.locator("#control i").evaluate("node => node.getAnimations().length") == 0
    count = page.evaluate("motionCalls.length")
    page.locator("#other").hover()
    page.locator("#control").hover()
    assert page.evaluate("motionCalls.length") == count
