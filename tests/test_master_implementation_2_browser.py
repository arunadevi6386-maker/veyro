"""Browser acceptance coverage for the settings and homepage workspace."""

import os
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from database import create_conversation, save_message

expect = pytest.importorskip("playwright.sync_api").expect

SETTINGS = {
    "general": "#sendWithEnterSetting",
    "appearance": "#accentColorPicker",
    "interface": "[data-interface-setting='composer_mode']",
    "typewriter": "#typewriterEnabledSetting",
    "keyboard": "#keyboardShortcutsEnabled",
    "account": "#profileDisplayNameForm",
    "subscription": "#openSubscriptionFromSettings",
    "limits": "#settingsSubscriptionLimits",
    "privacy": "a[href='/privacy?from=settings']",
}


def capture(page, name):
    directory = os.environ.get("VEYRO_BATCH2_SCREENSHOTS")
    if directory:
        target = Path(directory)
        target.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=target / f"{name}.png")


def select_settings(page, section):
    tab = page.locator(f"[data-settings-section='{section}']")
    tab.click()
    expect(tab).to_have_attribute("aria-selected", "true")
    expect(page.locator("[data-settings-section][aria-selected=true]")).to_have_count(1)
    panel = page.locator("#settingsPanel [data-settings-panel]:visible")
    expect(panel).to_have_count(1)
    expect(panel).to_have_attribute("id", tab.get_attribute("aria-controls"))
    expect(panel).to_have_attribute("aria-labelledby", tab.get_attribute("id"))
    return panel


@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)], ids=["desktop", "mobile"])
def test_settings_categories_isolate_controls_and_keep_preferences(ui, width, height):
    page, _, errors = ui
    page.set_viewport_size({"width": width, "height": height})

    def reveal_sidebar():
        if width < 769 and not page.locator("#sidebar").evaluate(
            "sidebar => sidebar.classList.contains('mobile-open')"
        ):
            page.locator("#mobileMenuBtn").click()

    def open_settings():
        reveal_sidebar()
        page.locator("#settingsBtn").click()

    open_settings()
    assert page.locator("[data-settings-section]").count() == len(SETTINGS)
    for section, selector in SETTINGS.items():
        panel = select_settings(page, section)
        expect(panel.locator(selector).first).to_be_visible()
        assert all(panel.locator(other).count() == 0 for other in SETTINGS.values() if other != selector)
        assert page.locator("#settingsPanel").evaluate("panel => panel.scrollWidth === panel.clientWidth")
        if section in {"appearance", "typewriter", "account", "subscription", "limits"}:
            capture(page, f"settings-{section}-{width}")

    expect(page.locator("#settingsSubscriptionLimits .settings-loading")).to_have_count(0)
    select_settings(page, "subscription").locator("#openSubscriptionFromSettings").click()
    expect(page.locator("#subscriptionPanel")).to_be_visible()
    page.locator("#subscriptionClose").click()
    reveal_sidebar()
    page.locator("#accountProfileBtn").click()
    expect(page.locator("#settingsAccountSection")).to_be_focused()
    expect(page.locator("#settingsSubscriptionSection")).to_be_hidden()
    page.evaluate("openSettingsPanel('limits')")
    expect(page.locator("#settingsLimitsSection")).to_be_focused()
    expect(page.locator("#settingsAccountSection")).to_be_hidden()

    select_settings(page, "general").locator("#sendWithEnterSetting").uncheck()
    page.wait_for_function("!savingSettings.size && userPreferences.send_with_enter === false")
    appearance = select_settings(page, "appearance")
    appearance.locator("[data-theme-choice='monochrome']").click()
    appearance.locator("[data-accent='#e1484d']").click()
    typewriter = select_settings(page, "typewriter")
    assert typewriter.locator("input").count() == 4
    typewriter.locator("#typewriterEnabledSetting").uncheck()
    typewriter.locator("#typewriterSpotlightSetting").uncheck()
    typewriter.locator("#typewriterSoundSetting").check()
    if typewriter.locator("#hapticFeedbackSetting").is_enabled():
        typewriter.locator("#hapticFeedbackSetting").check()
    haptics = typewriter.locator("#hapticFeedbackSetting").is_checked()
    page.reload()
    open_settings()
    expect(select_settings(page, "general").locator("#sendWithEnterSetting")).not_to_be_checked()
    expect(select_settings(page, "appearance").locator("[data-accent='#e1484d']")).to_have_attribute("aria-pressed", "true")
    typewriter = select_settings(page, "typewriter")
    expect(typewriter.locator("#typewriterEnabledSetting")).not_to_be_checked()
    expect(typewriter.locator("#typewriterSpotlightSetting")).not_to_be_checked()
    expect(typewriter.locator("#typewriterSoundSetting")).to_be_checked()
    assert typewriter.locator("#hapticFeedbackSetting").is_checked() == haptics
    select_settings(page, "privacy").get_by_role("link", name="Privacy Policy").click()
    page.wait_for_url("**/privacy?from=settings")
    expect(page.locator("html")).to_have_attribute("data-legal-source", "settings")
    expect(page.locator("a[href='/terms?from=settings']").first).to_be_visible()
    page.locator("[data-legal-back]").click()
    expect(page.locator("#welcomeScreen")).to_be_visible()
    assert errors == []


def test_reflection_tracks_mouse_settles_and_respects_motion_preferences(ui):
    page, _, errors = ui
    page.set_viewport_size({"width": 1440, "height": 900})
    page.evaluate("applyTheme('glass')")
    card = page.locator("[data-veyro-feature='live-vision']")
    hit = card.bounding_box()
    read = """card => {
        const style = getComputedStyle(card.querySelector('.feature-card-reflection'), "::before");
        return [style.transform, style.opacity, style.pointerEvents];
    }"""
    neutral = card.evaluate(read)
    page.mouse.move(hit["x"] + 24, hit["y"] + 28)
    expect(card).to_have_class("quick-card veyro-feature-card is-reflecting")
    page.wait_for_function(
        "getComputedStyle(document.querySelector('.is-reflecting .feature-card-reflection'), '::before').opacity === '0.82'"
    )
    first = card.evaluate(read)
    capture(page, "glass-pointer-upper-left")
    page.mouse.move(hit["x"] + hit["width"] - 24, hit["y"] + hit["height"] - 24, steps=5)
    page.wait_for_function("""() => {
        const card = document.querySelector('.is-reflecting');
        return parseFloat(card.style.getPropertyValue('--reflection-x')) > 10
            && parseFloat(card.style.getPropertyValue('--reflection-y')) > 10
            && !card.getAnimations({subtree:true}).length;
    }""")
    second = card.evaluate(read)
    capture(page, "glass-pointer-lower-right")
    assert first[0] != second[0] != neutral[0]
    assert first[2] == second[2] == "none"
    assert abs(card.bounding_box()["width"] - hit["width"]) < 0.5
    assert abs(card.bounding_box()["height"] - hit["height"]) < 0.5
    page.mouse.move(10, 15)
    assert card.evaluate(read)[0] != neutral[0]
    page.wait_for_function(
        "value => getComputedStyle(document.querySelector('.feature-card-reflection'), '::before').transform === value",
        arg=neutral[0],
    )
    assert card.evaluate(read) == neutral
    assert card.evaluate("card => card.scrollWidth === card.clientWidth")
    assert card.evaluate("card => card.getAnimations({subtree:true}).length") == 0

    for theme in ("dark", "light", "monochrome", "system"):
        page.evaluate("theme => applyTheme(theme)", theme)
        card.hover()
        expect(card).to_have_class("quick-card veyro-feature-card is-reflecting")
        page.mouse.move(10, 15)
    card.hover()
    page.emulate_media(reduced_motion="reduce")
    expect(card).to_have_class("quick-card veyro-feature-card")
    card.hover(position={"x": 30, "y": 28})
    assert card.evaluate(read) == neutral
    assert card.evaluate("card => card.getAnimations({subtree:true}).length") == 0
    assert errors == []


def test_homepage_cards_shortcuts_and_enhanced_prompt(ui, monkeypatch):
    import app as app_module

    page, _, errors = ui
    monkeypatch.setattr(app_module, "complete_text", lambda *args, **kwargs: "Write a concise project brief.")
    page.add_init_script("""(() => {
        window.batch2MediaRequests = [];
        for (const method of ['getUserMedia', 'getDisplayMedia']) {
            if (!navigator.mediaDevices?.[method]) continue;
            navigator.mediaDevices[method] = () => {
                window.batch2MediaRequests.push(method);
                return Promise.reject(new Error('Unexpected permission request'));
            };
        }
    })();""")
    page.set_viewport_size({"width": 1440, "height": 900})
    page.reload()
    expect(page.locator(".veyro-feature-card .feature-card-copy strong")).to_have_text(
        ["Live Vision", "Vision Task", "Veyro Browser", "Live Camera"]
    )
    expect(page.locator(".suggestion-chip > span")).to_have_text(
        ["Veyro Automation", "Veyro Dot", "Video Generating", "Enhanced Prompt"]
    )
    camera = page.locator("[data-veyro-feature='live-camera']")
    expect(camera.locator(".feature-card-state")).to_have_text("Coming Soon")
    assert camera.evaluate("card => card.tagName === 'ARTICLE' && card.tabIndex === -1")
    before = page.url
    camera.click(position={"x": 35, "y": 40})
    assert page.url == before
    assert page.evaluate("batch2MediaRequests") == []
    expect(page.locator("#voiceModeOverlay")).to_be_hidden()
    page.mouse.move(10, 15)
    capture(page, "homepage-desktop")

    prompt = page.locator(".suggestion-row [data-veyro-feature='enhanced-prompt']")
    prompt.click()
    expect(page.locator("#message")).to_be_focused()
    expect(page.locator("#welcomeActionStatus")).to_contain_text("Type a short draft")
    original = "Help me draft a short brief for this project."
    page.locator("#message").fill(original)
    with page.expect_response(lambda response: urlsplit(response.url).path == "/generate_prompt") as pending:
        prompt.click()
    response = pending.value
    assert response.ok
    assert response.request.post_data_json["text"] == original
    expect(page.locator("#message")).to_have_value("Write a concise project brief.")
    page.get_by_role("button", name="Restore your original prompt draft").click()
    expect(page.locator("#message")).to_have_value(original)
    page.locator("#message").clear()
    for feature, label in (("live-vision", "Live Vision"), ("vision-task", "Vision Task")):
        page.locator(f"[data-veyro-feature='{feature}']").click()
        expect(page.locator("#welcomeActionStatus")).to_contain_text(f"{label} is coming soon.")
        page.locator("#skillsPanelDismiss").click()
    page.locator("[data-veyro-feature='veyro-browser']").click()
    expect(page.locator("#welcomeActionStatus")).to_have_text("Veyro Browser is coming soon.")
    page.locator("#skillsPanelDismiss").click()
    page.locator("[data-veyro-feature='video-generating']").click()
    expect(page.locator("#mediaComposerModeLabel")).to_have_text("Generate Video")
    page.locator("#cancelMediaComposerMode").click()
    assert page.evaluate("batch2MediaRequests") == []
    page.locator("[data-veyro-feature='shortcuts']").click()
    page.wait_for_url("**/shortcuts")
    expect(page.locator("#recommendedGrid .shortcut-card")).to_have_count(6)
    assert errors == []


def test_responsive_branding_and_touch_neutrality(ui, browser, browser_owner):
    page, _, errors = ui
    page.set_viewport_size({"width": 1440, "height": 900})
    conversation_id = create_conversation(browser_owner, "Branding fixture")
    save_message(conversation_id, "user", "Can you check the active conversation?")
    save_message(conversation_id, "assistant", "The active conversation loaded.")
    page.reload()
    brand = page.locator("#sidebarBrandName")
    expect(brand).to_be_visible()
    expect(page.locator(".topbar").get_by_text("Veyro", exact=True)).to_have_count(0)
    page.locator("#sidebarToggle").click()
    page.wait_for_function("sidebar.classList.contains('sidebar-width-collapsed') && !savingSettings.size")
    expect(page.locator(".sidebar-toggle-logo")).to_be_visible()
    expect(brand).to_be_hidden()
    page.mouse.move(400, 80)
    capture(page, "homepage-desktop-collapsed")
    page.locator("#sidebarToggle").click()
    page.wait_for_function("sidebar.classList.contains('sidebar-width-full') && !savingSettings.size")
    page.get_by_text("Branding fixture", exact=True).click()
    expect(page.locator("#chat")).to_contain_text("The active conversation loaded.")
    expect(brand).to_be_visible()
    capture(page, "conversation-desktop")
    page.locator("#sidebarToggle").click()
    page.wait_for_function("sidebar.classList.contains('sidebar-width-collapsed') && !savingSettings.size")
    expect(page.locator("#chat")).to_contain_text("The active conversation loaded.")
    page.locator("#sidebarToggle").click()
    page.wait_for_function("sidebar.classList.contains('sidebar-width-full') && !savingSettings.size")

    with browser.new_context(
        viewport={"width": 390, "height": 844},
        storage_state=page.context.storage_state(),
        is_mobile=True,
        has_touch=True,
    ) as mobile:
        phone = mobile.new_page()
        phone.on("pageerror", lambda error: errors.append(str(error)))
        phone.goto(urlsplit(page.url)._replace(path="/", query="", fragment="").geturl())
        phone.wait_for_selector("#welcomeScreen")
        frame = phone.locator("#chat")
        camera = phone.locator("[data-veyro-feature='live-camera']")
        camera.tap()
        expect(camera).to_have_class("quick-card veyro-feature-card")
        assert phone.evaluate("!matchMedia('(any-hover: hover)').matches")
        phone.locator("[data-veyro-feature='enhanced-prompt']").scroll_into_view_if_needed()
        assert frame.evaluate("chat => chat.scrollWidth <= chat.clientWidth")
        capture(phone, "homepage-mobile-shortcuts")
        frame.evaluate("chat => chat.scrollTop = 0")
        capture(phone, "homepage-mobile")
        phone.locator("#mobileMenuBtn").tap()
        expect(phone.locator("#sidebarBrandName")).to_be_visible()
        expect(phone.locator(".topbar").get_by_text("Veyro", exact=True)).to_have_count(0)
        capture(phone, "homepage-mobile-drawer")
        phone.get_by_text("Branding fixture", exact=True).tap()
        expect(phone.locator("#chat")).to_contain_text("The active conversation loaded.")
        expect(phone.locator("#sidebarBrandName")).to_be_hidden()
        capture(phone, "conversation-mobile")
        phone.locator("#mobileMenuBtn").tap()
        expect(phone.locator("#sidebarBrandName")).to_be_visible()
        phone.locator("#sidebarToggle").tap()
        expect(phone.locator("#sidebarBrandName")).to_be_hidden()
        phone.set_viewport_size({"width": 320, "height": 760})
        phone.goto(urlsplit(page.url)._replace(path="/", query="", fragment="").geturl())
        expect(phone.locator(".veyro-feature-card")).to_have_count(4)
        assert frame.evaluate("chat => chat.scrollWidth <= chat.clientWidth")
        assert phone.locator(".suggestion-row").evaluate("row => row.scrollWidth <= row.clientWidth")
    assert errors == []
