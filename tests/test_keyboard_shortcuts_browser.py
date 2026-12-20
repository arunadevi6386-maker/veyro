from urllib.parse import urlsplit


def open_chat(ui):
    page, client, errors = ui
    parsed = urlsplit(page.url)
    page.goto(f"{parsed.scheme}://{parsed.netloc}/")
    page.wait_for_function("typeof window.VeyroCommandMenu === 'object'")
    return page, client, errors


def test_command_menu_keyboard_navigation_and_focus_restore(ui):
    page, _client, errors = open_chat(ui)
    menu = page.locator("#veyroCommandMenu")
    assert menu.is_hidden()
    assert menu.get_attribute("aria-hidden") == "true"
    page.locator("#message").focus()
    page.keyboard.press("Control+K")
    assert menu.is_visible()
    assert page.locator(".veyro-command-result").count() > 0
    page.keyboard.press("ArrowDown")
    assert page.locator(".veyro-command-result.is-selected").count() == 1
    page.keyboard.press("Escape")
    assert page.locator("#veyroCommandMenu").is_hidden()
    assert page.evaluate("document.activeElement.id") == "message"
    assert errors == []


def test_command_menu_outside_click_cleans_overlay_and_restores_interaction(ui):
    page, _client, errors = open_chat(ui)
    page.locator("#message").focus()
    page.keyboard.press("Control+K")
    page.locator("[data-command-close]").click(position={"x": 4, "y": 4})
    menu = page.locator("#veyroCommandMenu")
    assert menu.is_hidden()
    assert menu.get_attribute("aria-hidden") == "true"
    assert page.evaluate("document.querySelector('#veyroCommandMenu').inert") is True
    assert page.locator("#newChatBtn").is_enabled()
    assert errors == []


def test_failed_command_preferences_api_never_traps_user(ui):
    page, _client, errors = open_chat(ui)
    page.route("**/api/keyboard-shortcuts", lambda route: route.fulfill(status=503, content_type="application/json", body='{"error":"offline"}'))
    page.reload()
    page.wait_for_selector("#veyroCommandMenu", state="attached")
    assert page.locator("#veyroCommandMenu").is_hidden()
    page.locator("#settingsBtn").click()
    page.locator("#settingsKeyboardTab").click()
    page.locator("#tryCommandMenu").click()
    assert page.locator("#veyroCommandMenu").is_visible()
    page.keyboard.press("Escape")
    assert page.locator("#veyroCommandMenu").is_hidden()
    page.unroute("**/api/keyboard-shortcuts")
    assert errors == []


def test_command_menu_stays_closed_after_returning_from_shortcuts(ui):
    page, _client, errors = open_chat(ui)
    base = urlsplit(page.url)
    page.goto(f"{base.scheme}://{base.netloc}/shortcuts")
    page.wait_for_function("typeof window.VeyroCommandMenu === 'object'")
    assert page.locator("#veyroCommandMenu").is_hidden()
    page.keyboard.press("Control+K")
    assert page.locator("#veyroCommandMenu").is_visible()
    page.keyboard.press("Escape")
    assert page.locator("#veyroCommandMenu").is_hidden()
    assert errors == []


def test_keyboard_shortcuts_toggle_disables_and_restores_command_menu(ui):
    page, _client, errors = open_chat(ui)
    page.locator("#settingsBtn").click()
    page.locator("#settingsKeyboardTab").click()
    toggle = page.locator("#keyboardShortcutsEnabled")
    toggle.uncheck()
    page.wait_for_function("document.querySelector('#keyboardShortcutState').textContent === 'Disabled'")
    page.locator("#settingsClose").click()
    page.keyboard.press("Control+K")
    assert page.locator("#veyroCommandMenu").is_hidden()
    page.locator("#settingsBtn").click()
    page.locator("#settingsKeyboardTab").click()
    toggle.check()
    assert errors == []


def test_command_menu_search_mouse_action_and_empty_state(ui):
    page, _client, errors = open_chat(ui)
    page.keyboard.press("Control+K")
    search = page.locator("#veyroCommandSearch")
    search.fill("Keyboard Shortcuts Settings")
    assert page.get_by_text("Keyboard Shortcuts Settings", exact=True).is_visible()
    search.fill("no command can match this phrase")
    assert page.get_by_text("No matching commands", exact=True).is_visible()
    assert errors == []


def test_command_menu_ignores_ime_composition(ui):
    page, _client, errors = open_chat(ui)
    page.locator("#message").focus()
    opened = page.evaluate("""
        () => {
            const event = new KeyboardEvent('keydown', {key:'k', ctrlKey:true, bubbles:true, isComposing:true});
            document.querySelector('#message').dispatchEvent(event);
            return !document.querySelector('#veyroCommandMenu').hidden;
        }
    """)
    assert opened is False
    assert errors == []


def test_command_menu_mobile_sheet_fits_viewport(ui):
    page, _client, errors = open_chat(ui)
    page.set_viewport_size({"width": 390, "height": 844})
    page.evaluate("window.VeyroCommandMenu.open()")
    palette = page.locator(".veyro-command-palette")
    assert palette.is_visible()
    assert palette.bounding_box()["width"] <= 390
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    assert errors == []
