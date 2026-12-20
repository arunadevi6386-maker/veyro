"""Installed-Edge validation for the premium homepage without provider calls."""

from __future__ import annotations

import base64
from pathlib import Path

from jinja2 import ChoiceLoader, DictLoader

from app import app
from database import create_conversation, set_conversation_pinned, set_user_subscription_plan
from test_voice_edge_cdp import installed_edge_page


ROOT = Path(__file__).resolve().parents[1]
SCREENSHOT_DIR = ROOT / "artifacts" / "ui-validation"
SHORTCUT_ALIGNMENT = """(() => {
    const row = document.querySelector('.suggestion-row');
    const cards = document.querySelector('.quick-actions').getBoundingClientRect();
    const center = (cards.left + cards.right) / 2;
    const rows = new Map();
    for (const button of row.children) {
        const rect = button.getBoundingClientRect();
        const top = Math.round(rect.top);
        const bounds = rows.get(top);
        rows.set(top, bounds ? [bounds[0], rect.right] : [rect.left, rect.right]);
    }
    return row.children.length === 4 && row.scrollWidth <= row.clientWidth
        && [...rows.values()].every(([left, right]) => Math.abs((left + right) / 2 - center) <= 2);
})()"""
LOGO_OPACITY = "getComputedStyle(sidebarToggle.querySelector('.sidebar-toggle-logo')).opacity"
MENU_OPACITY = "getComputedStyle(sidebarToggle.querySelector('.sidebar-toggle-icon')).opacity"
LOGO_VISIBLE = f"{LOGO_OPACITY} === '1'"
MENU_VISIBLE = f"{LOGO_OPACITY} === '0' && {MENU_OPACITY} === '1'"
EXPANDED_BRAND = """(() => {
    const image = document.querySelector('.sidebar-brand-image');
    const name = document.querySelector('.sidebar-brand-copy');
    return image.naturalWidth > 0 && getComputedStyle(image).display === 'block'
        && image.getBoundingClientRect().right <= name.getBoundingClientRect().left
        && name.getBoundingClientRect().right < sidebarToggle.getBoundingClientRect().left;
})()"""


def _capture(page, name):
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    result = page.call(
        "Page.captureScreenshot",
        {"format": "png", "captureBeyondViewport": False, "fromSurface": True},
        session_id=page.session_id,
    )
    target = SCREENSHOT_DIR / name
    target.write_bytes(base64.b64decode(result["data"]))
    return target


def _button_center(page, button_id):
    return page.evaluate(f"""(() => {{
        const rect = document.getElementById('{button_id}').getBoundingClientRect();
        return {{x: rect.left + rect.width / 2, y: rect.top + rect.height / 2}};
    }})()""")


def _mouse(page, event_type, point, **params):
    page.call("Input.dispatchMouseEvent", {"type": event_type, **point, **params}, session_id=page.session_id)


def _tap(page, button_id):
    page.call("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [_button_center(page, button_id)]},
              session_id=page.session_id)
    page.call("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}, session_id=page.session_id)


def _press(page, key, code, virtual_key):
    params = {"key": key, "code": code, "windowsVirtualKeyCode": virtual_key}
    key_text = {"Enter": "\r", " ": " "}.get(key, "")
    page.call("Input.dispatchKeyEvent", {"type": "keyDown", "text": key_text, **params}, session_id=page.session_id)
    page.call("Input.dispatchKeyEvent", {"type": "keyUp", **params}, session_id=page.session_id)


def _sign_in(page, server_url, browser_owner):
    client = app.test_client()
    with client.session_transaction() as browser_session:
        browser_session["user_id"] = browser_owner
        browser_session["role"] = "user"
    cookie = client.get_cookie(app.config["SESSION_COOKIE_NAME"])
    assert cookie is not None
    page.call(
        "Network.setCookie",
        {"name": cookie.key, "value": cookie.value, "url": server_url},
        session_id=page.session_id,
    )
    page.call(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": """(() => {
            if (window.__premiumErrors) return;
            window.__premiumErrors = [];
            const originalError = console.error.bind(console);
            console.error = (...args) => {
                window.__premiumErrors.push(args.map(String).join(' '));
                originalError(...args);
            };
        })()"""},
        session_id=page.session_id,
    )
    page.call("Page.navigate", {"url": server_url}, session_id=page.session_id)
    page.wait_for("document.readyState === 'complete'")
    page.wait_for("window.VeyroPremiumWelcome && document.querySelectorAll('.veyro-feature-card').length === 4")


def test_installed_edge_validates_premium_homepage(
    installed_edge_page, server_url, browser_owner
):
    page, browser_version = installed_edge_page
    pinned = create_conversation(browser_owner, "Pinned fixture chat")
    create_conversation(browser_owner, "Previous fixture chat")
    set_conversation_pinned(pinned, browser_owner, True)
    set_user_subscription_plan(browser_owner, "pro")
    _sign_in(page, server_url, browser_owner)
    page.wait_for("document.querySelectorAll('.recent-chat-section-label').length === 2 && !savingSettings.size")

    assert page.evaluate("""Array.from(document.querySelectorAll('.recent-chat-section-label'),
        section => [section.textContent, section.nextElementSibling.querySelector('.recent-chat-title').textContent])""") == [
        ["Pinned Chats", "Pinned fixture chat"],
        ["Previous Chats", "Previous fixture chat"],
    ]
    assert page.evaluate("""(async () => {
        const mark = document.querySelector('.sidebar-brand-mark');
        const image = mark.querySelector('.sidebar-toggle-logo');
        await image.decode();
        return image.src.endsWith('/static/favicon.svg') && image.naturalWidth > 0
            && mark.matches('button#sidebarToggle') && mark.getAttribute('aria-controls') === 'sidebar'
            && document.querySelectorAll('.sidebar-header button').length === 1
            && getComputedStyle(image).display === 'block';
    })()""")

    initial = page.evaluate("""({
        heading:document.querySelector('[data-welcome-heading]').textContent.trim(),
        cards:document.querySelectorAll('.veyro-feature-card').length,
        shortcuts:document.querySelectorAll('.suggestion-chip').length,
        oldLogo:document.querySelectorAll('#welcomeScreen .welcome-logo').length,
        voiceOverlay:document.querySelectorAll('#voiceModeOverlay').length,
        composerVisible:document.getElementById('message').getBoundingClientRect().width>0,
    })""")
    assert initial == {
        "heading": "Hello, Browser!",
        "cards": 4,
        "shortcuts": 4,
        "oldLogo": 0,
        "voiceOverlay": 1,
        "composerVisible": True,
    }

    viewport_results = {}
    for width, height, mobile, density in (
        (1920, 1080, False, 1),
        (1440, 900, False, 1),
        (1280, 800, False, 1),
        (768, 1024, True, 1),
        (390, 844, True, 1),
        (360, 800, True, 1),
    ):
        page.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": width, "height": height, "deviceScaleFactor": density, "mobile": mobile},
            session_id=page.session_id,
        )
        viewport_results[width] = page.evaluate("""(async () => {
            dispatchEvent(new Event('resize'));
            await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
            const cards=[...document.querySelectorAll('.veyro-feature-card')];
            const composer=document.querySelector('.bottom .input-box').getBoundingClientRect();
            const welcome=document.getElementById('welcomeScreen');
            return {
                innerWidth,
                overflow:document.documentElement.scrollWidth>innerWidth,
                cardTops:[...new Set(cards.map(card=>Math.round(card.getBoundingClientRect().top)))],
                clipped:cards.some(card=>card.scrollWidth>card.clientWidth+1),
                composerLeft:composer.left,
                composerRight:composer.right,
                welcomeScrollWidth:welcome.scrollWidth,
                welcomeClientWidth:welcome.clientWidth,
            };
        })()""")
        assert viewport_results[width]["innerWidth"] == width, viewport_results[width]
        assert viewport_results[width]["overflow"] is False, viewport_results[width]
        assert viewport_results[width]["clipped"] is False, viewport_results[width]
        assert 0 <= viewport_results[width]["composerLeft"], viewport_results[width]
        assert viewport_results[width]["composerRight"] <= width + 1, viewport_results[width]
        assert viewport_results[width]["welcomeScrollWidth"] <= viewport_results[width]["welcomeClientWidth"] + 1
        assert page.evaluate(SHORTCUT_ALIGNMENT), width
        for mode in ("normal", "compact"):
            geometry = page.evaluate(f"""(async () => {{
                userPreferences.composer_mode = '{mode}';
                renderInterfacePreferences();
                await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
                const rects = ['attachBtn', 'pluginBtn', 'responseModeButton', 'visionBtn', 'micBtn', 'sendBtn']
                    .map(id => [id, document.getElementById(id).getBoundingClientRect()])
                    .filter(([, rect]) => rect.width && rect.height);
                const topbar = ['subscriptionButton', 'themeToggle']
                    .map(id => document.getElementById(id).getBoundingClientRect());
                const centers = rects.map(([, rect]) => rect.top + rect.height / 2);
                return {{
                    shown: rects.map(([id]) => id),
                    aligned: Math.max(...centers) - Math.min(...centers) <= 1,
                    disjoint: rects.every(([, rect], index) => !index || rect.left >= rects[index-1][1].right - 1),
                    inViewport: rects.every(([, rect]) => rect.left >= 0 && rect.right <= innerWidth + 1
                        && rect.top >= 0 && rect.bottom <= innerHeight + 1),
                    headerAligned: topbar[0].top === topbar[1].top && topbar[0].height === topbar[1].height,
                }};
            }})()""")
            expected = ["attachBtn", "responseModeButton", "sendBtn"]
            if width > 768 or mode == "normal":
                expected[2:2] = ["visionBtn", "micBtn"]
            if mode == "normal":
                expected.insert(1, "pluginBtn")
            assert geometry.pop("shown") == expected, (width, mode, geometry)
            assert all(geometry.values()), (width, mode, geometry)
        page.evaluate("""(async () => {
            userPreferences.composer_mode = 'normal';
            renderInterfacePreferences();
            await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        })()""")
        if width >= 1280:
            assert len(viewport_results[width]["cardTops"]) == 1
        elif width == 768:
            assert len(viewport_results[width]["cardTops"]) == 2
        elif width <= 520:
            assert len(viewport_results[width]["cardTops"]) == 4

        if width == 390:
            page.call("Emulation.setTouchEmulationEnabled", {"enabled": True}, session_id=page.session_id)
            _tap(page, "mobileMenuBtn")
            page.wait_for("""(() => {
                const mark = document.getElementById('sidebarToggle');
                return mark.getAttribute('aria-expanded') === 'true' && getComputedStyle(mark).visibility === 'visible'
                    && mark.getBoundingClientRect().left >= 0;
            })()""")
            page.wait_for(EXPANDED_BRAND)
            page.wait_for(MENU_VISIBLE)
            assert page.evaluate("""(() => {
                const button = document.getElementById('sidebarToggle');
                return matchMedia('(hover: none)').matches && button.getAttribute('aria-label') === 'Close sidebar'
                    && button.getBoundingClientRect().height >= 44
                    && getComputedStyle(document.querySelector('.sidebar-brand-image')).display === 'block'
                    && getComputedStyle(button.querySelector('img')).opacity === '0'
                    && getComputedStyle(button.querySelector('.sidebar-toggle-icon')).opacity === '1';
            })()""")
            _capture(page, "veyro-toggle-mobile-touch.png")
            _tap(page, "sidebarToggle")
            page.wait_for("!document.getElementById('sidebar').classList.contains('mobile-open')")
            assert page.evaluate("document.getElementById('sidebarToggle').getAttribute('aria-expanded') === 'false'")
            assert page.evaluate("document.activeElement.id === 'mobileMenuBtn'")
            page.call("Emulation.setTouchEmulationEnabled", {"enabled": False}, session_id=page.session_id)
            page.evaluate("document.getElementById('chat').scrollTop = 0")

    page.call(
        "Emulation.setDeviceMetricsOverride",
        {"width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False},
        session_id=page.session_id,
    )
    themes = page.evaluate("""(() => {
        const root=document.documentElement;
        const result={};
        for (const theme of ['dark','light','glass','monochrome','system']) {
            const resolved=theme==='system'
                ? (matchMedia('(prefers-color-scheme: light)').matches?'light':'dark')
                : theme;
            applyTheme(theme, false);
            const card=getComputedStyle(document.querySelector('.veyro-feature-card'));
            const mark=document.querySelector('.sidebar-brand-mark');
            result[theme]={color:card.color,background:card.backgroundImage,border:card.borderColor,
                resolved:root.dataset.theme===resolved,
                logo:mark.getBoundingClientRect().width>0 && mark.querySelector('img').naturalWidth>0};
        }
        return result;
    })()""")
    for theme in ("dark", "light", "glass", "monochrome", "system"):
        assert themes[theme]["color"] not in {"", "rgba(0, 0, 0, 0)"}
        assert themes[theme]["background"] != "none"
        assert themes[theme]["border"] not in {"", "rgba(0, 0, 0, 0)"}
        assert themes[theme]["resolved"] and themes[theme]["logo"]

    page.evaluate("applyTheme('dark', false)")
    assert page.evaluate("""new Set([...ACCENT_PRESETS, '#a247bc'].map(accent => {
        applyAccent(accent, false);
        return getComputedStyle(document.getElementById('newChatBtn')).backgroundColor;
    })).size === ACCENT_PRESETS.length + 1""")
    page.evaluate("applyAccent(ACCENT_PRESETS[0], false)")

    page.call("Emulation.setEmulatedMedia", {"features": [
        {"name": "prefers-color-scheme", "value": "light"},
        {"name": "prefers-reduced-transparency", "value": "reduce"},
        {"name": "prefers-reduced-motion", "value": "reduce"},
    ]}, session_id=page.session_id)
    assert page.evaluate("""(() => {
        applyTheme('system', false);
        const card = getComputedStyle(document.querySelector('.veyro-feature-card'));
        const probe = document.createElement('span');
        probe.style.backgroundColor = 'var(--response-dialog-surface)';
        document.body.append(probe);
        const opaque = card.backgroundColor === getComputedStyle(probe).backgroundColor;
        probe.remove();
        return document.documentElement.dataset.theme === 'light'
            && card.backdropFilter === 'none' && card.transitionDuration === '0s'
            && opaque;
    })()""")
    page.call("Emulation.setEmulatedMedia", {"features": []}, session_id=page.session_id)
    page.evaluate("applyTheme('dark', false)")
    _mouse(page, "mouseMoved", {"x": 400, "y": 160})
    page.wait_for(EXPANDED_BRAND)
    page.wait_for(MENU_VISIBLE)
    _capture(page, "veyro-toggle-expanded-logo.png")
    point = _button_center(page, "sidebarToggle")
    _mouse(page, "mouseMoved", point)
    page.wait_for(MENU_VISIBLE)
    _capture(page, "veyro-toggle-expanded-hover.png")
    assert _button_center(page, "sidebarToggle") == point
    _mouse(page, "mouseMoved", {"x": 400, "y": 160})
    page.wait_for(EXPANDED_BRAND)
    page.wait_for(MENU_VISIBLE)
    _mouse(page, "mousePressed", point, button="left", clickCount=1)
    _mouse(page, "mouseReleased", point, button="left", clickCount=1)
    page.wait_for("document.getElementById('sidebar').classList.contains('sidebar-width-collapsed') && !savingSettings.size")
    _mouse(page, "mouseMoved", {"x": 400, "y": 160})
    page.wait_for("""(() => {
        return sidebarToggle.getAttribute('aria-expanded') === 'false'
            && sidebarToggle.getAttribute('aria-label') === 'Expand sidebar'
            && Math.abs(document.getElementById('sidebar').getBoundingClientRect().width - 72) < 1;
    })()""")
    assert page.evaluate(SHORTCUT_ALIGNMENT)
    page.wait_for(LOGO_VISIBLE)
    _capture(page, "veyro-toggle-collapsed-logo.png")
    _mouse(page, "mouseMoved", _button_center(page, "sidebarToggle"))
    page.wait_for(MENU_VISIBLE)
    _capture(page, "veyro-toggle-collapsed-hover.png")
    _mouse(page, "mouseMoved", {"x": 400, "y": 160})
    page.wait_for(LOGO_VISIBLE)

    _press(page, "Tab", "Tab", 9)
    page.evaluate("sidebarToggle.focus()")
    assert page.evaluate("sidebarToggle.matches(':focus-visible') && getComputedStyle(sidebarToggle).outlineStyle === 'solid'")
    page.wait_for(MENU_VISIBLE)
    _capture(page, "veyro-toggle-keyboard-focus.png")
    _press(page, "Enter", "Enter", 13)
    page.wait_for("document.getElementById('sidebar').classList.contains('sidebar-width-full') && !savingSettings.size")
    assert page.evaluate("sidebarToggle.getAttribute('aria-expanded') === 'true' && sidebarToggle.getAttribute('aria-label') === 'Collapse sidebar'")
    _press(page, " ", "Space", 32)
    page.wait_for("document.getElementById('sidebar').classList.contains('sidebar-width-collapsed') && !savingSettings.size")
    _press(page, "Enter", "Enter", 13)
    page.wait_for("document.getElementById('sidebar').classList.contains('sidebar-width-full') && !savingSettings.size")
    assert page.evaluate(SHORTCUT_ALIGNMENT)

    page.evaluate("document.getElementById('subscriptionButton').focus()")
    page.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9},
              session_id=page.session_id)
    page.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9},
              session_id=page.session_id)
    assert page.evaluate("""document.activeElement.id === 'themeToggle'
        && getComputedStyle(document.activeElement).outlineStyle === 'solid'""")

    assert page.evaluate("""(() => {
        const plan = document.getElementById('subscriptionButton');
        plan.click();
        const opened = !document.getElementById('subscriptionPanel').hidden && plan.getAttribute('aria-expanded') === 'true';
        document.getElementById('subscriptionClose').click();
        return opened && document.getElementById('subscriptionTopLabel').textContent.trim() === 'Manage Plan';
    })()""")

    actions = page.evaluate("""(async () => {
        document.querySelector('[data-veyro-feature="enhanced-prompt"]').click();
        const promptFocused=document.activeElement===document.getElementById('message');
        const promptStatus=document.getElementById('welcomeActionStatus').textContent;
        document.querySelector('[data-veyro-feature="veyro-browser"]').click();
        const browserStatus=document.getElementById('welcomeActionStatus').textContent;
        document.querySelector('[data-veyro-feature="video-generating"]').click();
        await new Promise(resolve=>requestAnimationFrame(resolve));
        const videoComposer={
            visible:!document.getElementById('mediaComposerMode').hidden,
            label:document.getElementById('mediaComposerModeLabel').textContent,
            placeholder:document.getElementById('message').placeholder,
        };
        document.getElementById('cancelMediaComposerMode').click();
        document.getElementById('searchBtn').click();
        const searchOpen=!document.getElementById('sidebarSearchPanel').hidden;
        document.getElementById('sidebarSearchClear').click();
        return {promptFocused,promptStatus,browserStatus,videoComposer,searchOpen};
    })()""")
    assert actions["promptFocused"] is True
    assert "Type a short draft" in actions["promptStatus"]
    assert actions["browserStatus"] == "Veyro Browser is coming soon."
    assert actions["videoComposer"] == {
        "visible": True,
        "label": "Generate Video",
        "placeholder": "Describe the video you want to create…",
    }
    assert actions["searchOpen"] is True

    assert page.evaluate("""(() => {
        document.getElementById('attachBtn').click();
        const tools = document.getElementById('attachMenu').classList.contains('show');
        document.getElementById('attachBtn').click();
        document.getElementById('responseModeButton').click();
        const mode = !document.getElementById('responseModePopover').hidden;
        document.getElementById('responseModeButton').click();
        document.querySelector('[data-veyro-feature="live-vision"]').click();
        const live = document.getElementById('welcomeActionStatus').textContent.startsWith('Live Vision is coming soon');
        document.querySelector('[data-veyro-feature="vision-task"]').click();
        const task = document.getElementById('welcomeActionStatus').textContent.startsWith('Vision Task is coming soon');
        return tools && mode && live && task;
    })()""")

    # Send through the real click handler with a local response at the request
    # boundary. Only the browser fixture can see this intercepted response.
    assert page.evaluate("""(async () => {
        const originalFetch = window.fetch;
        let sent = '';
        window.fetch = (url, options) => {
            if (url !== '/ask') return originalFetch(url, options);
            sent = options.body.get('message');
            return Promise.resolve(new Response(JSON.stringify({reply: 'Fixture reply'}), {
                headers: {'Content-Type': 'application/json'}
            }));
        };
        const input = document.getElementById('message');
        input.value = 'Verify the composer send action';
        input.dispatchEvent(new Event('input', {bubbles: true}));
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        const finished = new Promise(resolve => document.addEventListener('veyro:ask-finished', resolve, {once: true}));
        document.getElementById('sendBtn').click();
        try {
            await Promise.race([finished, new Promise(resolve => setTimeout(resolve, 3000))]);
            return sent === 'Verify the composer send action';
        } finally {
            window.fetch = originalFetch;
        }
    })()""")

    assert page.evaluate("window.__premiumErrors") == []
    assert page.runtime_errors() == []
    assert browser_version and ("Edg/" in browser_version or "Edge/" in browser_version)

    page.evaluate("document.getElementById('newChatBtn').click()", await_promise=False)
    page.wait_for("document.getElementById('welcomeScreen') && document.querySelectorAll('.recent-chat-section-label').length === 2")
    assert any(
        event.get("method") == "Network.responseReceived"
        and event["params"]["response"]["url"] == f"{server_url}/new_chat"
        and event["params"]["response"]["status"] == 200
        for event in page.events
    )
    assert page.evaluate("window.__premiumErrors") == []
    assert page.runtime_errors() == []


def test_cached_flask_header_upgrades_the_existing_toggle(
    installed_edge_page, server_url, browser_owner, monkeypatch
):
    source = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
    start = source.index('<div class="logo">')
    stop = source.index('    <button\n        id="searchBtn"', start)
    # Model the previous Jinja header and its static URLs on the actual route.
    old_header = """<div class="logo">
        <span class="sidebar-brand-mark" aria-hidden="true"></span>
        <span class="sidebar-brand-copy"><strong>Veyro</strong><small>AI WORKSPACE</small></span>
    </div>
    <div class="sidebar-actions">
        <button id="sidebarToggle" class="icon-btn" type="button"
                aria-label="Collapse or expand sidebar"><i class="fa-solid fa-bars"></i></button>
    </div>
    </div>
    """
    cached_template = (source[:start] + old_header + source[stop:]).replace(
        "liquid-glass-v5", "liquid-glass-v2"
    ).replace(", sidebar_control='v2'", "")
    loader = ChoiceLoader([DictLoader({"index_v2.html": cached_template}), app.jinja_env.loader])
    monkeypatch.setattr(app.jinja_env, "loader", loader)
    page, _ = installed_edge_page
    page.call(
        "Emulation.setDeviceMetricsOverride",
        {"width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False},
        session_id=page.session_id,
    )
    page.call("Emulation.setTouchEmulationEnabled", {"enabled": False}, session_id=page.session_id)
    _sign_in(page, server_url, browser_owner)
    _mouse(page, "mouseMoved", {"x": 400, "y": 160})
    page.wait_for(EXPANDED_BRAND)
    assert page.evaluate("""sidebarToggle.parentElement.matches('.logo')
        && !document.querySelector('.sidebar-header .sidebar-actions')
        && document.querySelectorAll('.sidebar-header .sidebar-brand-mark').length === 1
        && sidebarToggle.querySelector('img').naturalWidth > 0""")
    page.evaluate("sidebarToggle.click()")
    page.wait_for("sidebarToggle.getAttribute('aria-expanded') === 'false' && !savingSettings.size")
    page.wait_for(LOGO_VISIBLE)
    assert page.evaluate(f"sidebarToggle.getBoundingClientRect().width > 0 && {LOGO_VISIBLE}")
    page.evaluate("""(() => {
        const logo = sidebarToggle.querySelector('img');
        logo.removeAttribute('src');
        logo.dispatchEvent(new Event('error'));
    })()""")
    page.wait_for(f"{MENU_VISIBLE} && !sidebarToggle.classList.contains('is-logo-ready')")
    assert page.evaluate("window.__premiumErrors") == []
    assert page.runtime_errors() == []
