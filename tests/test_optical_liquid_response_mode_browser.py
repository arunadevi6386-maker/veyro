"""Real Edge acceptance checks for the scoped optical response-mode selector."""
from pathlib import Path
import os
from playwright.sync_api import expect


EVIDENCE = Path(os.environ.get("VEYRO_OPTICAL_EVIDENCE", "artifacts/ui-validation/optical-liquid-glass-response-selector"))


def shot(page, name):
    EVIDENCE.joinpath("screenshots").mkdir(parents=True, exist_ok=True)
    page.screenshot(path=EVIDENCE / "screenshots" / f"{name}.png", full_page=False)


def open_selector(page):
    page.locator("#responseModeButton").click()
    expect(page.locator("#responseModePopover")).to_be_visible()
    expect(page.locator("#responseModeOpticalSlider")).to_have_attribute("role", "slider")


def test_optical_scene_geometry_displacement_and_mode_persistence(ui):
    page, _, errors = ui
    page.emulate_media(reduced_motion="no-preference")
    open_selector(page)
    svg = page.locator("#responseModeOpticalSvg")
    assert svg.get_attribute("viewBox") == "0 0 360 83"
    assert svg.locator(".response-mode-dot").count() == 3
    assert svg.locator(".response-mode-dot").evaluate_all("nodes => nodes.map(n => [n.cx.baseVal.value, n.cy.baseVal.value, n.r.baseVal.value])") == [[60, 41.5, 2.5], [180, 41.5, 2.5], [300, 41.5, 2.5]]
    assert svg.locator("feDisplacementMap").get_attribute("scale") == "22"
    assert svg.locator("feImage").get_attribute("href").startswith("data:image/png;base64,")
    assert page.locator(".response-mode-rail").count() == 1
    shot(page, "normal-resting-optical")

    page.get_by_role("button", name="Fast", exact=True).click()
    expect(page.locator("#responseModeOpticalSlider")).to_have_attribute("aria-valuenow", "0")
    assert page.evaluate("localStorage.getItem('veyro-response-mode')") == "fast"
    expect(page.locator("#responseModeLabel")).to_have_text("Fast")
    shot(page, "fast-resting-optical")

    slider = page.locator("#responseModeOpticalSlider")
    box = slider.bounding_box()
    assert box
    page.mouse.move(box["x"] + box["width"] * .18, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.wait_for_timeout(60)
    assert float(page.locator("#responseModeOpticalLayer").get_attribute("opacity")) > 0
    shot(page, "expanded-optical-lens")
    page.mouse.move(box["x"] + box["width"] * .84, box["y"] + box["height"] / 2, steps=8)
    page.wait_for_timeout(40)
    assert float(page.locator("#responseModeSceneSample").get_attribute("transform").split("translate(", 1)[1].split(" ", 1)[0]) < -250
    shot(page, "dragging-optical-lens")
    page.mouse.up()
    expect(page.locator("#responseModeOpticalSlider")).to_have_attribute("aria-valuenow", "2")
    assert page.evaluate("localStorage.getItem('veyro-response-mode')") == "smart"
    page.wait_for_timeout(420)
    assert float(page.locator("#responseModeOpticalLayer").get_attribute("opacity")) == 0
    shot(page, "smart-resting-optical")
    assert errors == []


def test_optical_keyboard_touch_sized_layout_and_theme_sync(ui):
    page, _, errors = ui
    open_selector(page)
    slider = page.locator("#responseModeOpticalSlider")
    slider.focus()
    page.keyboard.press("Home")
    expect(slider).to_have_attribute("aria-valuenow", "0")
    page.keyboard.press("End")
    expect(slider).to_have_attribute("aria-valuenow", "2")
    page.keyboard.press("ArrowLeft")
    expect(slider).to_have_attribute("aria-valuenow", "1")
    page.evaluate("applyTheme('dark'); applyAccent('#cf6475')")
    assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accent-color').trim()") == "#cf6475"
    assert page.locator(".response-mode-indicator").evaluate("node => getComputedStyle(node).fill") != "none"
    shot(page, "dark-red-accent-optical")
    page.evaluate("applyTheme('monochrome')")
    shot(page, "monochrome-optical")
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(80)
    assert page.locator("#chat").evaluate("el => el.scrollWidth <= el.clientWidth")
    shot(page, "mobile-optical")
    assert errors == []
