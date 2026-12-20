from services.welcome_experience import queue_welcome


def queue_browser_welcome(page, client, app, server_url, user_id, kind="returning"):
    with client.session_transaction() as session_data:
        queue_welcome(session_data, user_id, kind)
    cookie = client.get_cookie(app.config["SESSION_COOKIE_NAME"])
    page.context.add_cookies([{
        "name": app.config["SESSION_COOKIE_NAME"],
        "value": cookie.value,
        "url": server_url,
    }])


def test_personalized_welcome_renders_once_without_blocking_core_ui(
    ui, browser_owner, server_url
):
    from app import app

    page, client, errors = ui
    queue_browser_welcome(page, client, app, server_url, browser_owner)
    page.reload(wait_until="domcontentloaded")

    heading = page.locator("[data-welcome-heading]")
    assert heading.inner_text() == "Hello, Browser!"
    assert page.locator("#message").is_visible()
    assert page.locator("#voiceModeOverlay").count() == 1
    assert not errors

    page.reload(wait_until="domcontentloaded")
    assert heading.inner_text().strip() == "Hello, Browser!"


def test_personalized_welcome_mobile_theme_and_reduced_motion(
    ui, browser_owner, server_url
):
    from app import app

    page, client, errors = ui
    page.set_viewport_size({"width": 390, "height": 844})
    page.emulate_media(reduced_motion="reduce")
    page.evaluate("localStorage.setItem('veyro-theme', 'light')")
    queue_browser_welcome(page, client, app, server_url, browser_owner, "first")
    page.reload(wait_until="domcontentloaded")

    welcome = page.locator("#welcomeScreen")
    assert welcome.is_visible()
    assert welcome.evaluate("element => element.scrollWidth <= element.clientWidth")
    assert page.locator("[data-welcome-heading]").inner_text() == "Hello, Browser!"
    assert page.evaluate(
        "getComputedStyle(document.querySelector('.welcome-title')).animationName"
    ) == "none"
    assert page.evaluate("document.documentElement.dataset.theme") == "light"
    assert not errors
