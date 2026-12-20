from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_premium_welcome_has_exact_feature_counts_and_labels():
    template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
    welcome = template.split('id="welcomeScreen"', 1)[1].split('<!-- Messages JS', 1)[0]

    assert welcome.count('class="quick-card veyro-feature-card"') == 4
    assert welcome.count('class="suggestion-chip"') == 4
    for label in (
        "Live Vision", "Screen Guide", "Vision Task", "Observe &amp; Act",
        "Veyro Browser", "AI Web Browsing", "Live Camera", "Real-time visual AI chat", "Enhanced Prompt",
        "Veyro Automation", "Veyro Dot", "Video Generating",
    ):
        assert label in welcome
    for removed_label in (">Code<", ">Search<", ">PDF<", ">Image<", "Build a website"):
        assert removed_label not in welcome


def test_premium_actions_reuse_real_controls_or_disclose_coming_soon():
    script = (ROOT / "static" / "premium_liquid_glass.js").read_text(encoding="utf-8")

    assert 'document.getElementById("visionBtn")?.click()' in script
    assert 'document.getElementById("generateVideo")' in script
    assert 'document.getElementById("generatePromptBtn")' in script
    assert 'window.location.assign("/shortcuts")' in script
    assert script.count("coming soon") >= 4
    assert "getUserMedia" not in script
    assert "fetch(" not in script


def test_premium_styles_keep_theme_tokens_responsive_layout_and_reduced_motion():
    css = (ROOT / "static" / "premium_liquid_glass.css").read_text(encoding="utf-8")

    for token in ("var(--surface-text)", "var(--surface-muted)", "var(--glass-border)", "var(--accent-color)"):
        assert token in css
    for width in ("1180px", "768px", "520px", "380px"):
        assert width in css
    assert '@media (prefers-reduced-motion: reduce)' in css
    assert 'html[data-theme="monochrome"]' in css
    assert 'html[data-theme="dark"] body' in css
    dark_background = css.split('html[data-theme="dark"] body', 1)[1].split("}", 1)[0]
    assert "radial-gradient" not in dark_background
    assert "linear-gradient" in dark_background


def test_sidebar_sections_and_identity_remain_dynamic():
    template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
    script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")

    assert "AI WORKSPACE" in template
    assert "{{ account_profile.display_name }}" in template
    assert "{{ subscription_plan_name }}" in template
    assert '"Pinned Chats" : "Previous Chats"' in script
    assert "showChatActionMenu" in script
    assert "togglePinChat" in script
    assert "renameChat" in script
    assert "deleteChat" in script
