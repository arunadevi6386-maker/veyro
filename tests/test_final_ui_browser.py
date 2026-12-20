"""Optional real-browser regressions. Requires Playwright and local Chromium.

Uses a disposable test database and an ephemeral loopback Flask server only.
Set VEYRO_TEST_BROWSER_EXECUTABLE when Chromium is not installed by Playwright.
"""
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def saved(page):
    page.wait_for_function("!savingSettings.size")


@pytest.mark.parametrize("viewport", [
    {"width": 1280, "height": 900},
    {"width": 390, "height": 844},
])
@pytest.mark.parametrize("theme", ["dark", "monochrome"])
def test_rich_response_components_render_safely_without_horizontal_page_overflow(ui, viewport, theme):
    page, _, errors = ui
    page.set_viewport_size(viewport)
    response = """## Deployment plan

> [!WARNING] Check configuration
> Keep secrets outside the response and verify the target before release.

- [x] Audit providers
  - [ ] Verify the fallback
- [ ] Run mobile checks

Inline math: \\(E = mc^2\\), ==important==, ~~obsolete~~, and :icon[security]: security.

```math
\\sum_{i=1}^{n} i = \\frac{n(n+1)}{2}
```

```diagram
User --> Veyro Interface --> Provider Router --> OpenAI
```

```chart
{"type":"bar","title":"Latency","unit":"ms","labels":["Fast","Normal","Smart"],"values":[120,240,410]}
```

```details
Implementation notes
This content is optional and keyboard-expandable.
```

```veyro-ui
{"version":1,"type":"status","status":"success","label":"Renderer validated"}
```"""
    page.evaluate("""([source, selectedTheme]) => {
        document.documentElement.dataset.theme = selectedTheme;
        document.getElementById('welcomeScreen').style.display = 'none';
        window.__veyroXssProbe = false;
        addMessage('AI', source + '\\n\\n<script>window.__veyroXssProbe=true</script>', 'ai');
    }""", [response, theme])

    message = page.locator(".message.ai").last
    assert message.locator(".veyro-callout-warning").count() == 1
    assert message.locator(".veyro-task-list-item").count() == 3
    assert message.locator(".veyro-math-block").count() == 1
    assert message.locator("math").count() >= 2
    assert message.locator(".veyro-diagram").count() == 1
    assert message.locator(".veyro-chart").count() == 1
    assert message.locator(".veyro-response-details").count() == 1
    assert message.locator(".veyro-status-success").count() == 1
    assert page.evaluate("window.__veyroXssProbe") is False
    assert page.locator("script", has_text="veyroXssProbe").count() == 0
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    assert not errors


@pytest.mark.parametrize("theme", ["system", "dark", "light", "glass", "monochrome"])
def test_appearance_exposes_all_themes_and_persists_each_selection(ui, theme):
    page, _, errors = ui
    page.locator("#appearanceBtn").click()
    choices = page.locator("#settingsAppearanceSection [data-theme-choice]")
    assert choices.count() == 5
    assert choices.evaluate_all("nodes => nodes.map(node => node.dataset.themeChoice)") == [
        "system", "dark", "light", "glass", "monochrome",
    ]

    page.locator(f'[data-theme-choice="{theme}"]').click()
    resolved = page.evaluate("theme => theme === 'system' ? (matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark') : theme", theme)
    assert page.locator("html").get_attribute("data-theme") == resolved
    assert page.evaluate('localStorage.getItem("veyro-theme")') == theme
    page.reload()
    page.wait_for_function("typeof userPreferences !== 'undefined'")
    assert page.locator("html").get_attribute("data-theme") == resolved
    assert page.evaluate('localStorage.getItem("veyro-theme")') == theme
    assert not errors


@pytest.mark.parametrize("accent", [
    "#ffffff",
    "#000000",
    "#ffff00",
    "#4f8cff",
    "#001133",
    "#ff00ff",
])
@pytest.mark.parametrize("composer_mode", ["normal", "compact"])
def test_monochrome_send_uses_an_accent_aware_foreground(ui, accent, composer_mode):
    page, _, errors = ui
    page.evaluate('''payload => {
        applyTheme("monochrome");
        applyAccent(payload.accent);
        userPreferences.composer_mode = payload.mode;
        renderInterfacePreferences();
    }''', {"accent": accent, "mode": composer_mode})
    page.locator("#message").fill("Check the send control")
    page.wait_for_function("document.getElementById('sendBtn').dataset.primaryAction === 'send'")
    send = page.locator("#sendBtn")
    result = send.evaluate('''(node, accent) => {
        const parseHex = value => [1, 3, 5].map(index => parseInt(value.slice(index, index + 2), 16));
        const parseRgb = value => (value.match(/[\\d.]+/g) || []).slice(0, 3).map(Number);
        const linear = value => {
            const channel = value / 255;
            return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
        };
        const luminance = rgb => 0.2126 * linear(rgb[0]) + 0.7152 * linear(rgb[1]) + 0.0722 * linear(rgb[2]);
        const contrast = (first, second) => {
            const values = [luminance(first), luminance(second)].sort((a, b) => b - a);
            return (values[0] + 0.05) / (values[1] + 0.05);
        };
        const style = getComputedStyle(node);
        const foreground = parseRgb(style.color);
        const background = parseHex(accent);
        return {
            contrast: contrast(foreground, background),
            color: style.color,
            expected: getComputedStyle(document.documentElement).getPropertyValue("--send-accent-foreground").trim(),
            background: style.backgroundColor,
            pseudoBackground: getComputedStyle(node, "::before").backgroundColor,
            compactBackground: getComputedStyle(node, "::before").backgroundImage,
        };
    }''', accent)
    expected_rgb = "rgb(9, 9, 9)" if result["expected"] == "#090909" else "rgb(255, 255, 255)"
    assert result["color"] == expected_rgb
    assert result["contrast"] >= 3
    if composer_mode == "normal":
        assert result["pseudoBackground"] not in {"rgba(0, 0, 0, 0)", "transparent"}
    else:
        assert result["compactBackground"] != "none"

    send.hover()
    assert send.evaluate("node => getComputedStyle(node).color") == expected_rgb
    for state in ("sending", "finalizing"):
        page.evaluate('''([nextState]) => {
            const send = document.getElementById("sendBtn");
            send.dataset.primaryAction = nextState;
            send.disabled = true;
        }''', [state])
        state_style = send.evaluate("node => ({ color: getComputedStyle(node).color, opacity: Number(getComputedStyle(node).opacity) })")
        assert state_style["color"] == expected_rgb
        assert state_style["opacity"] > 0
    assert page.evaluate('localStorage.getItem("veyro-accent")') == accent
    assert not errors


def test_red_accent_highlights_selected_controls_and_keeps_neutral_surfaces(ui):
    page, _, errors = ui
    page.locator("#appearanceBtn").click()
    page.get_by_role("button", name="Black & White").click()
    page.get_by_role("button", name="Red", exact=True).click()
    page.keyboard.press("Escape")
    page.evaluate("openSettingsPanel('typewriter')")
    assert page.locator("#typewriterEnabledSetting").evaluate(
        "node => getComputedStyle(node).backgroundColor"
    ) == "rgb(225, 72, 77)"
    selected = page.locator("#settingsTypewriterTab").evaluate("""node => {
        const css = getComputedStyle(node);
        const context = document.createElement('canvas').getContext('2d');
        context.fillStyle = css.borderTopColor;
        context.fillRect(0, 0, 1, 1);
        return [...context.getImageData(0, 0, 1, 1).data];
    }""")
    assert selected[0] > selected[1] and selected[0] > selected[2]
    page.evaluate("closeSettingsPanel()")
    page.locator("#responseModeButton").click()
    assert page.locator("#responseModeSlider").evaluate(
        "node => getComputedStyle(node).getPropertyValue('--accent-color').trim()"
    ).startswith("color-mix(")
    assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(9, 9, 9)"
    assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accent-color').trim()") == "#f4f4f4"
    assert not errors


def test_monochrome_persists_from_main_to_admin_and_reload(ui, server_url):
    from database import connect_db

    page, client, errors = ui
    with client.session_transaction() as session:
        owner = session["user_id"]
    connection = connect_db()
    try:
        connection.execute("UPDATE users SET role = 'admin' WHERE id = ?", (owner,))
        connection.commit()
    finally:
        connection.close()

    try:
        page.evaluate("applyTheme('monochrome')")
        page.goto(f"{server_url}/admin")
        page.wait_for_selector("#adminApp")
        assert page.locator("html").get_attribute("data-theme") == "monochrome"
        assert page.evaluate('localStorage.getItem("veyro-theme")') == "monochrome"
        assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accent-color').trim()") == "#f2f2f2"
        saturated = page.locator("body *").evaluate_all('''nodes => {
            const properties = ["color", "backgroundColor", "borderTopColor", "borderRightColor", "borderBottomColor", "borderLeftColor", "boxShadow", "backgroundImage"];
            const findings = [];
            for (const node of nodes) {
                const style = getComputedStyle(node);
                for (const property of properties) {
                    const value = style[property];
                    for (const match of value.matchAll(/rgba?\\((\\d+(?:\\.\\d+)?)[, ]+(\\d+(?:\\.\\d+)?)[, ]+(\\d+(?:\\.\\d+)?)(?:[, /]+(\\d+(?:\\.\\d+)?))?/g)) {
                        const channels = match.slice(1, 4).map(Number);
                        const alpha = match[4] === undefined ? 1 : Number(match[4]);
                        if (alpha > 0.02 && Math.max(...channels) - Math.min(...channels) > 4) {
                            findings.push({ tag: node.tagName, className: node.className, property, value });
                        }
                    }
                }
            }
            return findings.slice(0, 20);
        }''')
        assert saturated == []
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        page.reload()
        page.wait_for_selector("#adminApp")
        assert page.locator("html").get_attribute("data-theme") == "monochrome"
        assert page.evaluate("getComputedStyle(document.body).backgroundImage").count("rgb") >= 1
        assert not errors
    finally:
        connection = connect_db()
        try:
            connection.execute("UPDATE users SET role = 'user' WHERE id = ?", (owner,))
            connection.commit()
        finally:
            connection.close()


def test_main_login_and_signup_expose_a_valid_favicon(ui, browser, server_url):
    page, _, errors = ui
    assert page.locator('link[rel="icon"]').get_attribute("href").endswith("/static/favicon.svg")
    guest = browser.new_context(viewport={"width": 390, "height": 844})
    try:
        guest_page = guest.new_page()
        for route in ("/login", "/register"):
            guest_page.goto(f"{server_url}{route}")
            href = guest_page.locator('link[rel="icon"]').get_attribute("href")
            assert href.endswith("/static/favicon.svg")
            response = guest_page.request.get(f"{server_url}{href}")
            assert response.ok
            assert "image/svg+xml" in response.headers.get("content-type", "")
    finally:
        guest.close()
    assert not errors


def test_system_theme_is_restored_and_resolved_without_console_errors(ui):
    page, _, errors = ui
    console_errors = []
    page.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)
    page.evaluate('localStorage.setItem("veyro-theme", "system")')
    page.reload()
    page.wait_for_function("typeof userPreferences !== 'undefined'")
    resolved = page.evaluate("matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'")
    assert page.locator("html").get_attribute("data-theme") == resolved
    assert page.locator("html").get_attribute("data-theme-preference") == "system"
    assert page.evaluate('localStorage.getItem("veyro-theme")') == "system"
    assert not errors
    assert not console_errors


@pytest.mark.parametrize("viewport", [
    {"width": 1280, "height": 900},
    {"width": 820, "height": 900},
    {"width": 390, "height": 844},
])
@pytest.mark.parametrize("theme", ["dark", "light", "glass", "monochrome"])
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
    assert rows.evaluate_all("nodes => nodes.map(node => node.textContent.trim())") == [
        "Regenerate response",
        "View sources",
        "Report response",
    ]
    icons = rows.locator(".message-action-menu-icon")
    assert icons.count() == 3
    assert icons.evaluate_all("nodes => nodes.map(node => node.className)") == [
        "message-action-menu-icon fa-solid fa-rotate-right",
        "message-action-menu-icon fa-solid fa-file-lines",
        "message-action-menu-icon fa-solid fa-flag",
    ]
    boxes = [rows.nth(index).bounding_box() for index in range(3)]
    icon_boxes = [icons.nth(index).bounding_box() for index in range(3)]
    label_boxes = [rows.nth(index).locator(".message-action-menu-label").bounding_box() for index in range(3)]
    assert all(box and box["height"] >= 44 for box in boxes)
    assert all(box and box["width"] == 18 for box in icon_boxes)
    assert max(box["x"] for box in icon_boxes) - min(box["x"] for box in icon_boxes) <= 0.5
    assert all(
        abs((icon_boxes[index]["y"] + icon_boxes[index]["height"] / 2)
            - (boxes[index]["y"] + boxes[index]["height"] / 2)) <= 0.5
        for index in range(3)
    )
    assert all(
        10 <= label_boxes[index]["x"] - (icon_boxes[index]["x"] + icon_boxes[index]["width"]) <= 12
        for index in range(3)
    )
    assert icons.evaluate_all(r'''nodes => nodes.every(node => {
        const style = getComputedStyle(node);
        return style.fontSize === "17px"
            && style.color === getComputedStyle(node.parentElement).color;
    })''')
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


@pytest.mark.parametrize("theme", ["dark", "light", "glass", "monochrome"])
def test_code_viewer_edit_copy_more_preferences_and_fullscreen(ui, theme):
    page, _, errors = ui
    raw_code = "\n".join(
        f'const value{index} = "Veyro-{index}-' + ("x" * 180) + '";'
        for index in range(80)
    )
    fenced = f"```js\n{raw_code}\n```"
    page.evaluate('''payload => {
        document.documentElement.dataset.theme = payload.theme;
        document.getElementById('welcomeScreen').style.display = 'none';
        addMessage('AI', payload.source, 'ai', {
            messageId: 987655,
            conversationId: 987654,
        });
    }''', {"source": fenced, "theme": theme})
    block = page.locator("[data-veyro-code-block]").last
    assert block.get_attribute("data-language") == "javascript"
    assert block.locator(".veyro-code-language").inner_text() == "JavaScript"
    assert block.evaluate("node => node._veyroRawCode") == raw_code
    assert block.locator("[data-code-action]").count() == 4
    assert block.locator('[data-code-action="edit"]').count() == 1
    assert block.locator('[data-code-action="copy"]').count() == 1
    assert block.locator('[data-code-action="expand"]').count() == 1
    assert block.locator('[data-code-action="more"]').count() == 1
    assert block.locator('[data-code-action="download"]').count() == 0
    code_pre = block.locator("pre")
    scroll_metrics = code_pre.evaluate("node => ({ scrollHeight: node.scrollHeight, clientHeight: node.clientHeight, scrollWidth: node.scrollWidth, clientWidth: node.clientWidth })")
    assert scroll_metrics["scrollHeight"] > scroll_metrics["clientHeight"]
    assert scroll_metrics["scrollWidth"] > scroll_metrics["clientWidth"]
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")

    page.evaluate('''() => {
        window.__veyroCopiedCode = null;
        Object.defineProperty(navigator, 'clipboard', {
            configurable: true,
            value: { writeText: async value => { window.__veyroCopiedCode = value; } },
        });
    }''')
    block.locator('[data-code-action="copy"]').click()
    assert page.evaluate("window.__veyroCopiedCode") == raw_code
    assert "is-copied" in block.locator('[data-code-action="copy"]').get_attribute("class")
    assert "fa-check" in block.locator('[data-code-action="copy"] i').get_attribute("class")

    block.locator('[data-code-action="more"]').click()
    more_menu = page.locator(".veyro-code-more-menu")
    assert more_menu.get_by_role("menuitem").all_inner_texts() == [
        "Download", "Appearance", "Rewrite…", "Reset view",
    ]
    with page.expect_download() as download_info:
        more_menu.get_by_role("menuitem", name="Download", exact=True).click()
    assert download_info.value.suggested_filename.endswith(".js")

    block.locator('[data-code-action="more"]').click()
    page.locator(".veyro-code-more-menu").get_by_role("menuitem", name="Appearance", exact=True).click()
    popover = page.locator(".veyro-code-preferences-popover")
    surfaces = page.locator(".veyro-code-block, .veyro-code-preferences-popover").evaluate_all(r'''nodes => nodes.map(node => {
        const style = getComputedStyle(node);
        return { color: style.color, background: style.backgroundColor };
    })''')
    assert all(surface["color"] not in ("rgba(0, 0, 0, 0)", "transparent") for surface in surfaces)
    assert all(surface["background"] not in ("rgba(0, 0, 0, 0)", "transparent") for surface in surfaces)
    assert popover.locator("select").count() == 0
    assert popover.locator('[role="combobox"]').count() == 3
    assert popover.locator('input[type="checkbox"]').count() == 2
    font_size = popover.locator('[data-code-preference="fontSize"]')
    font_family = popover.locator('[data-code-preference="fontFamily"]')
    assert font_size.get_attribute("role") == "combobox"

    font_family.click()
    assert page.locator(".veyro-code-preference-listbox").count() == 1
    font_size.click()
    listbox = page.locator(".veyro-code-preference-listbox")
    assert listbox.count() == 1
    assert listbox.get_attribute("aria-label") == "Font size"
    listbox_box = listbox.bounding_box()
    viewport = page.evaluate("({ width: innerWidth, height: innerHeight })")
    assert listbox_box["x"] >= 0
    assert listbox_box["y"] >= 0
    assert listbox_box["x"] + listbox_box["width"] <= viewport["width"] + 1
    assert listbox_box["y"] + listbox_box["height"] <= viewport["height"] + 1
    listbox_surface = listbox.evaluate("node => ({ color: getComputedStyle(node).color, background: getComputedStyle(node).backgroundColor })")
    assert listbox_surface["color"] not in ("rgba(0, 0, 0, 0)", "transparent")
    assert listbox_surface["background"] not in ("rgba(0, 0, 0, 0)", "transparent")
    assert listbox_surface["color"] != listbox_surface["background"]

    page.keyboard.press("Escape")
    assert listbox.count() == 0
    assert popover.is_visible()
    font_family.click()
    popover.locator(".veyro-code-preferences-heading strong").click()
    assert page.locator(".veyro-code-preference-listbox").count() == 0
    assert popover.is_visible()

    font_size.click()
    page.get_by_role("option", name="Large", exact=True).click()
    line_numbers = popover.locator('[data-code-preference="lineNumbers"]')
    line_track = line_numbers.locator("xpath=following-sibling::*[1]")
    page.evaluate("window.__codeToggleChanges = 0")
    line_numbers.evaluate("node => node.addEventListener('change', () => window.__codeToggleChanges += 1)")
    assert line_track.evaluate("node => getComputedStyle(node).pointerEvents") == "none"
    track_box = line_track.bounding_box()
    page.mouse.click(track_box["x"] + track_box["width"] / 2, track_box["y"] + track_box["height"] / 2)
    assert line_numbers.is_checked()
    assert page.evaluate("window.__codeToggleChanges") == 1

    word_wrap = popover.locator('[data-code-preference="wordWrap"]')
    word_wrap.focus()
    page.keyboard.press("Space")
    assert word_wrap.is_checked()
    focus_style = word_wrap.locator("xpath=following-sibling::*[1]").evaluate(
        "node => getComputedStyle(node).outlineStyle"
    )
    assert focus_style != "none"
    assert block.get_attribute("data-code-font-size") == "large"
    assert block.get_attribute("data-code-wrap") == "true"
    assert block.locator(".veyro-code-line-number").count() == 80
    wrapped_metrics = code_pre.evaluate("node => ({ scrollWidth: node.scrollWidth, clientWidth: node.clientWidth, overflowX: getComputedStyle(node).overflowX })")
    assert wrapped_metrics["scrollWidth"] <= wrapped_metrics["clientWidth"] + 1
    assert wrapped_metrics["overflowX"] == "hidden"
    assert page.evaluate('JSON.parse(localStorage.getItem("veyro.codePreferences")).fontSize') == "large"

    popover.locator('[data-code-preference="wordWrap"]').uncheck()

    page.keyboard.press("Escape")
    assert popover.count() == 0

    block.locator('[data-code-action="edit"]').click()
    editor = block.locator(".veyro-code-editor")
    assert editor.input_value() == raw_code
    editor.evaluate("node => node.setSelectionRange(0, 0)")
    page.keyboard.press("Tab")
    assert editor.input_value().startswith(" " * 8)
    editor.fill("temporary unsaved edit")
    block.locator('[data-code-action="cancel-edit"]').click()
    confirmation = page.locator(".veyro-code-confirm-dialog")
    assert confirmation.is_visible()
    confirmation.get_by_role("button", name="Keep editing").click()
    assert editor.is_visible()
    block.locator('[data-code-action="cancel-edit"]').click()
    page.locator(".veyro-code-confirm-dialog").get_by_role("button", name="Discard").click()
    assert block.locator(".veyro-code-editor").count() == 0
    assert block.evaluate("node => node._veyroCodeState.originalCode") == raw_code

    edited_code = "// locally edited copy\n" + raw_code
    block.locator('[data-code-action="edit"]').click()
    block.locator(".veyro-code-editor").fill(edited_code)
    block.locator('[data-code-action="save-copy"]').click()
    assert block.get_attribute("data-code-edited") == "true"
    assert block.evaluate("node => node._veyroCodeState.workingCode") == edited_code
    assert block.evaluate("node => node._veyroCodeState.originalCode") == raw_code
    block.locator('[data-code-action="copy"]').click()
    assert page.evaluate("window.__veyroCopiedCode") == edited_code
    assert block.locator(".veyro-code-token-comment").count() >= 1
    source_position = code_pre.evaluate("node => { node.scrollLeft = 120; node.scrollTop = 180; return { left: node.scrollLeft, top: node.scrollTop }; }")

    block.locator('[data-code-action="expand"]').click()
    fullscreen = page.locator(".veyro-code-fullscreen")
    assert fullscreen.is_visible()
    assert fullscreen.locator(".veyro-response-copy-button").count() == 1
    assert fullscreen.locator(".veyro-code-fullscreen-download-button").count() == 1
    fullscreen_block = fullscreen.locator("[data-veyro-code-block]")
    fullscreen_pre = fullscreen_block.locator("pre")
    page.wait_for_function(
        "node => node.scrollTop > 0 && node.scrollLeft > 0",
        arg=fullscreen_pre.element_handle(),
    )
    fullscreen_position = fullscreen_pre.evaluate("node => ({ left: node.scrollLeft, top: node.scrollTop })")
    assert fullscreen_position == source_position
    restored_position = fullscreen_pre.evaluate("node => { node.scrollLeft = 210; node.scrollTop = 260; return { left: node.scrollLeft, top: node.scrollTop }; }")
    page.keyboard.press("Escape")
    assert fullscreen.count() == 0
    assert page.locator("html").evaluate("node => !node.classList.contains('veyro-code-fullscreen-open')")
    assert code_pre.evaluate("node => ({ left: node.scrollLeft, top: node.scrollTop })") == restored_position

    block.locator('[data-code-action="more"]').click()
    revert = page.locator(".veyro-code-more-menu").get_by_role("menuitem", name="Revert to original", exact=True)
    assert revert.is_visible()
    revert.click()
    assert block.evaluate("node => node._veyroCodeState.workingCode") == raw_code
    assert block.get_attribute("data-code-edited") == "false"

    block.locator('[data-code-action="more"]').click()
    page.locator(".veyro-code-more-menu").get_by_role("menuitem", name="Appearance", exact=True).click()
    page.locator(".veyro-code-preferences-reset").click()
    saved = page.evaluate('JSON.parse(localStorage.getItem("veyro.codePreferences"))')
    assert saved["fontSize"] == "default"
    assert saved["lineNumbers"] is False
    assert saved["wordWrap"] is False
    assert block.locator(".veyro-code-line-number").count() == 0
    assert not errors


def test_code_appearance_panel_scrolls_internally_on_a_small_viewport(ui):
    page, _, errors = ui
    page.set_viewport_size({"width": 390, "height": 320})
    page.evaluate('''() => {
        document.getElementById('welcomeScreen').style.display = 'none';
        addMessage('AI', '```css\\n.veyro { color: currentColor; }\\n```', 'ai', {
            messageId: 987656,
            conversationId: 987654,
        });
    }''')
    block = page.locator("[data-veyro-code-block]").last
    block.locator('[data-code-action="more"]').click()
    mobile_items = page.locator(".veyro-code-more-menu").get_by_role("menuitem").all_inner_texts()
    assert mobile_items == ["Edit", "Expand", "Download", "Appearance"]
    page.locator(".veyro-code-more-menu").get_by_role("menuitem", name="Appearance", exact=True).click()
    popover = page.locator(".veyro-code-preferences-popover")
    panel_body = popover.locator(".veyro-code-preferences-body")
    geometry = popover.evaluate("node => { const rect = node.getBoundingClientRect(); return { top: rect.top, bottom: rect.bottom, viewport: innerHeight }; }")
    assert geometry["top"] >= 0
    assert geometry["bottom"] <= geometry["viewport"] + 1
    body_metrics = panel_body.evaluate("node => ({ scrollHeight: node.scrollHeight, clientHeight: node.clientHeight, overflowY: getComputedStyle(node).overflowY })")
    assert body_metrics["scrollHeight"] >= body_metrics["clientHeight"]
    assert body_metrics["overflowY"] == "auto"
    assert popover.locator(".veyro-code-preferences-heading").is_visible()

    appearance = popover.locator('[data-code-preference="theme"]')
    appearance.scroll_into_view_if_needed()
    appearance.click()
    listbox = page.locator(".veyro-code-preference-listbox")
    listbox_geometry = listbox.evaluate("node => { const rect = node.getBoundingClientRect(); return { top: rect.top, right: rect.right, bottom: rect.bottom, left: rect.left, width: innerWidth, height: innerHeight }; }")
    assert listbox_geometry["top"] >= 0
    assert listbox_geometry["left"] >= 0
    assert listbox_geometry["right"] <= listbox_geometry["width"] + 1
    assert listbox_geometry["bottom"] <= listbox_geometry["height"] + 1
    page.mouse.click(1, 1)
    assert listbox.count() == 0
    assert not errors


@pytest.mark.parametrize("viewport", [
    {"width": 1280, "height": 900},
    {"width": 820, "height": 900},
    {"width": 390, "height": 844},
    {"width": 360, "height": 560},
    {"width": 390, "height": 320},
])
def test_code_more_menu_survives_harmless_viewport_recalculation(ui, viewport):
    page, _, errors = ui
    page.set_viewport_size(viewport)
    page.evaluate('''() => {
        document.getElementById('welcomeScreen').style.display = 'none';
        addMessage('AI', '```js\\nconst stable = true;\\n```', 'ai', {
            messageId: 987657,
            conversationId: 987654,
        });
    }''')
    block = page.locator("[data-veyro-code-block]").last
    more = block.locator('[data-code-action="more"]')
    more.click()
    menu = page.locator(".veyro-code-more-menu")
    expected = (
        ["Edit", "Expand", "Download", "Appearance"]
        if viewport["width"] <= 560
        else ["Download", "Appearance", "Rewrite…", "Reset view"]
    )
    assert menu.get_by_role("menuitem").all_inner_texts() == expected
    page.evaluate("""() => {
        window.dispatchEvent(new Event('resize'));
        document.getElementById('chat')?.dispatchEvent(new Event('scroll'));
        window.visualViewport?.dispatchEvent(new Event('resize'));
    }""")
    page.wait_for_timeout(50)
    assert menu.get_by_role("menuitem").all_inner_texts() == expected
    geometry = menu.evaluate("""node => {
        const rect = node.getBoundingClientRect();
        return { top: rect.top, right: rect.right, bottom: rect.bottom, left: rect.left };
    }""")
    assert geometry["top"] >= 0 and geometry["left"] >= 0
    assert geometry["right"] <= viewport["width"] + 1
    assert geometry["bottom"] <= viewport["height"] + 1
    page.keyboard.press("Escape")
    assert menu.count() == 0
    assert more.get_attribute("aria-expanded") == "false"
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
