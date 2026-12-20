from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class LegalNavigationContracts(unittest.TestCase):
    def test_auth_and_settings_legal_links_explicitly_preserve_their_source(self):
        login = (ROOT / "templates" / "login.html").read_text(encoding="utf-8")
        register = (ROOT / "templates" / "register.html").read_text(encoding="utf-8")
        workspace = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")

        for route in ("privacy", "terms", "acceptable-use"):
            self.assertIn(f'href="/{route}?from=login"', login)
            self.assertIn(f'href="/{route}?from=register"', register)
            self.assertIn(f'href="/{route}?from=settings"', workspace)

    def test_one_shared_legal_navigation_helper_handles_safe_fallback_and_settings_accent(self):
        script = (ROOT / "static" / "legal.js").read_text(encoding="utf-8")
        styles = (ROOT / "static" / "legal.css").read_text(encoding="utf-8")
        for template_name in ("privacy.html", "terms.html", "acceptable_use.html"):
            template = (ROOT / "templates" / template_name).read_text(encoding="utf-8")
            self.assertIn("data-legal-back", template)
            self.assertIn("legal.js", template)
        self.assertIn('settings: "/"', script)
        self.assertIn('Back to chat', script)
        self.assertIn('validSource ? destinations[validSource] : "/login"', script)
        self.assertIn('html[data-legal-source="settings"]', styles)
        self.assertIn('body[data-legal-source="settings"]', styles)
        workspace_script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        self.assertNotIn("restoreSettingsPanelFromNavigation", workspace_script)
        self.assertNotIn('openSettingsPanel("privacy")', workspace_script)


class ScopedUiPolishContracts(unittest.TestCase):
    def test_mobile_drawer_keeps_its_logo_toggle_and_hides_the_external_opener(self):
        styles = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        self.assertNotIn(".sidebar.mobile-open #sidebarToggle", styles)
        self.assertIn('html.mobile-sidebar-open #mobileMenuBtn[aria-expanded="true"]', styles)
        self.assertIn('sidebarToggle.setAttribute("aria-expanded", String(expanded))', script)
        self.assertIn("shouldCloseMobileSidebarFromSwipe", script)
        self.assertIn("sidebarOverlay.classList.toggle(\"active\", open)", script)

    def test_admin_dialog_is_explicitly_hidden_until_intentionally_opened(self):
        template = (ROOT / "templates" / "admin.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "admin.js").read_text(encoding="utf-8")
        styles = (ROOT / "static" / "admin.css").read_text(encoding="utf-8")
        self.assertIn('id="adminDialog" aria-labelledby="dialogTitle" aria-hidden="true" hidden', template)
        self.assertIn("adminDialog.hidden = false", script)
        self.assertIn("adminDialog.showModal()", script)
        self.assertIn("adminDialog.hidden = true", script)
        self.assertIn(".admin-dialog[hidden]", styles)

    def test_auth_brand_and_vision_notice_are_shared_and_accessible(self):
        login = (ROOT / "templates" / "login.html").read_text(encoding="utf-8")
        register = (ROOT / "templates" / "register.html").read_text(encoding="utf-8")
        auth_styles = (ROOT / "static" / "login.css").read_text(encoding="utf-8")
        workspace = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        for template in (login, register):
            self.assertIn("auth-brand-panel", template)
            self.assertIn("auth-signal-card", template)
        self.assertIn("prefers-reduced-motion: reduce", auth_styles)
        self.assertIn("A single navy surface carries the brand panel", auth_styles)
        self.assertIn("html[data-theme] .login-page .right-panel", auth_styles)
        self.assertIn("html[data-theme] .login-page .login-card", auth_styles)
        self.assertIn("blocked storage read", auth_styles)
        self.assertIn(".login-page .right-panel", auth_styles)
        self.assertIn("The two columns are layout only", auth_styles)
        self.assertIn("background: transparent;", auth_styles.split("The two columns are layout only", 1)[1])
        self.assertIn("shared auth canvas", auth_styles)
        self.assertIn("html[data-theme] .login-page::after", auth_styles)
        self.assertNotIn(".auth-brand-panel::before", auth_styles)
        orbital_rules = auth_styles.split("html[data-theme] .login-page::after", 1)[1].split("}", 1)[0]
        self.assertIn("position: fixed;", orbital_rules)
        self.assertIn("background artwork is bound", auth_styles)
        self.assertIn("overflow-x: clip !important;", auth_styles)
        self.assertIn("auth-scrollport-v8", login)
        self.assertIn("auth-scrollport-v8", register)
        desktop_scrollport = auth_styles.split("@media (min-width: 901px)", 1)[1]
        self.assertIn("overflow: hidden;", desktop_scrollport)
        self.assertIn("overflow: clip !important;", desktop_scrollport)
        self.assertIn("overflow-y: auto !important;", desktop_scrollport)
        self.assertIn("overscroll-behavior: contain;", desktop_scrollport)
        self.assertIn("overflow-y: auto !important;", register)
        self.assertIn('id="visionBtn"', workspace)
        self.assertNotIn('<span class="veyro-logo-mark" aria-hidden="true">✦</span>', workspace)
        self.assertIn('class="sidebar-brand-mark"', workspace)
        self.assertIn("script_v2.js', v='final-ui-v10'", workspace)
        self.assertIn('id="skillsPanelMessage"', workspace)
        self.assertIn("notice-v3", workspace)
        self.assertNotIn("visionComingSoon", workspace)
        self.assertIn('showSkillsPanelNotice(visionBtn, "Veyro Vision is coming soon.")', script)
        self.assertIn("function showSkillsPanelNotice", script)
        self.assertIn("openSkillsPanel(trigger, { message, autoDismiss: true })", script)
        self.assertIn("VeyroNoticeLifetime?.arm(skillsPanel", script)
        self.assertNotIn("skillsPanelNoticeTimer", script)
        self.assertNotIn("visionComingSoon", script)
        workspace_styles = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        self.assertIn("#visionBtn {\n        display: inline-flex !important;", workspace_styles)
        self.assertIn(".skills-menu", workspace_styles)
        self.assertIn(".skills-empty", workspace_styles)
        self.assertIn("var(--glass-bg)", workspace_styles)
        self.assertIn("var(--surface-text)", workspace_styles)
        self.assertIn("var(--accent-color)", workspace_styles)
        self.assertNotIn("vision-coming-soon", workspace_styles)
        premium_styles = (ROOT / "static" / "premium_liquid_glass.css").read_text(encoding="utf-8")
        self.assertIn(".welcome-screen .welcome-logo { display: none !important; }", premium_styles)
        self.assertIn(".quick-card.veyro-feature-card", premium_styles)
        self.assertIn("var(--glass-bg)", workspace_styles)
        self.assertIn('html[data-theme="glass"] .welcome-logo', workspace_styles)


if __name__ == "__main__":
    unittest.main()
