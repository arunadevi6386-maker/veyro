from urllib.parse import urlsplit


def open_shortcuts(ui):
    page, client, errors = ui
    parsed = urlsplit(page.url)
    page.goto(f"{parsed.scheme}://{parsed.netloc}/shortcuts")
    page.wait_for_selector("#recommendedGrid .shortcut-card")
    return page, client, errors


def test_shortcuts_gallery_renders_search_filters_and_details(ui):
    page, _client, errors = open_shortcuts(ui)
    assert page.locator("#recommendedGrid .shortcut-card").count() == 6
    page.get_by_role("button", name="Explore", exact=True).click()
    assert page.locator("#galleryGrid .shortcut-card").count() == 72

    page.locator("#shortcutSearch").fill("summarize")
    assert 1 <= page.locator("#galleryGrid .shortcut-card").count() < 72
    page.locator("#galleryGrid .shortcut-card").first.click()
    assert page.locator("#detailDialog").is_visible()
    assert page.locator("#detailTitle").inner_text()
    assert errors == []


def test_shortcuts_setup_required_card_has_no_run_button(ui):
    page, _client, errors = open_shortcuts(ui)
    page.get_by_role("button", name="Explore", exact=True).click()
    page.locator("#shortcutSearch").fill("Summarize PDF")
    page.locator("#galleryGrid .shortcut-card").click()
    assert page.get_by_role("button", name="Setup required").is_disabled()
    assert page.get_by_role("button", name="Run shortcut").count() == 0
    assert errors == []


def test_shortcuts_mobile_navigation_and_cards_fit_viewport(ui):
    page, _client, errors = open_shortcuts(ui)
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.locator("#mobileNavToggle").is_visible()
    page.locator("#mobileNavToggle").click()
    assert page.locator(".shortcut-sidebar").evaluate("node => node.classList.contains('is-open')")
    page.get_by_role("button", name="Explore", exact=True).click()
    page.wait_for_selector("#galleryGrid .shortcut-card")
    overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
    assert overflow is False
    assert errors == []


def test_visual_builder_creates_and_edits_action_order(ui):
    page, _client, errors = open_shortcuts(ui)
    page.get_by_role("button", name="Create", exact=True).click()
    page.locator("#builderName").fill("Browser workflow")
    page.get_by_role("button", name="Accept text input").click()
    page.get_by_role("button", name="Transform text").click()
    page.get_by_role("button", name="Display result").click()
    assert page.locator(".workflow-action").count() == 3
    page.locator(".workflow-action").nth(1).locator("select").first.select_option("uppercase")
    page.locator("#builderSave").click()
    page.wait_for_selector("#myGrid .shortcut-card")
    assert page.get_by_text("Browser workflow", exact=True).is_visible()
    assert errors == []


def test_automation_inherits_live_theme_and_accent_from_chat(ui):
    chat, _client, errors = ui
    automation = chat.context.new_page()
    automation.on("pageerror", lambda error: errors.append(str(error)))
    parsed = urlsplit(chat.url)
    automation.goto(f"{parsed.scheme}://{parsed.netloc}/shortcuts?view=gallery")
    automation.wait_for_selector("#galleryGrid .shortcut-card")
    assert automation.title() == "Veyro Automation"
    assert automation.locator("#themeToggle").count() == 0
    time_origin = automation.evaluate("performance.timeOrigin")
    palette = """() => {
        const style = selector => getComputedStyle(document.querySelector(selector));
        return [style('body').backgroundImage, style('.shortcut-sidebar').backgroundColor,
            style('.shortcut-card').backgroundColor, style('.shortcut-card').borderTopColor,
            style('#shortcutSearch').color, style('#topCreate').backgroundColor];
    }"""
    palettes = {}
    for theme in ("dark", "light", "glass", "monochrome"):
        chat.evaluate("theme => applyTheme(theme)", theme)
        automation.wait_for_function("theme => document.documentElement.dataset.theme === theme", arg=theme)
        palettes[theme] = automation.evaluate(palette)
    assert len({tuple(colors) for colors in palettes.values()}) == 4
    original = palettes["monochrome"]
    chat.evaluate("applyAccent('#e1484d')")
    automation.wait_for_function("getComputedStyle(document.querySelector('#topCreate')).backgroundColor === 'rgb(225, 72, 77)'")
    red = automation.evaluate(palette)
    assert red[:5] == original[:5]
    assert red[-1] != original[-1]
    for page in (chat, automation):
        page.emulate_media(color_scheme="light")
    chat.evaluate("applyTheme('system')")
    automation.wait_for_function("document.documentElement.dataset.themePreference === 'system' && document.documentElement.dataset.theme === 'light'")
    automation.emulate_media(color_scheme="dark")
    automation.wait_for_function("document.documentElement.dataset.theme === 'dark'")
    assert automation.evaluate("performance.timeOrigin") == time_origin
    assert errors == []
