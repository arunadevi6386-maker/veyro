"""Structural coverage for Veyro's intentional overflow boundaries.

These tests guard CSS ownership rather than asserting a scrollbar is always
visible: a scrollbar should appear only after a region genuinely overflows.
"""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"
TEMPLATES = ROOT / "templates"


class ScrollbarUiTests(unittest.TestCase):
    def read_static(self, name):
        return (STATIC / name).read_text(encoding="utf-8")

    def read_template(self, name):
        return (TEMPLATES / name).read_text(encoding="utf-8")

    def test_shared_scrollbar_theme_tokens_cover_firefox_and_webkit(self):
        css = self.read_static("scrollbars.css")
        for token in (
            "--veyro-scrollbar-size",
            "--veyro-scrollbar-track",
            "--veyro-scrollbar-thumb",
            "--veyro-scrollbar-thumb-hover",
            "html[data-theme=\"light\"]",
            "html[data-theme=\"glass\"]",
            "scrollbar-width: thin",
            "scrollbar-color:",
            "::-webkit-scrollbar-track",
            "::-webkit-scrollbar-thumb",
            "::-webkit-scrollbar-corner",
        ):
            self.assertIn(token, css)

    def test_every_surface_loads_the_shared_scrollbar_theme(self):
        for template in (
            "index_v2.html",
            "index.html",
            "login.html",
            "register.html",
            "privacy.html",
            "google_consent.html",
            "terms.html",
            "acceptable_use.html",
            "admin.html",
            "dashbord.html",
        ):
            with self.subTest(template=template):
                self.assertIn("scrollbars.css", self.read_template(template))

    def test_main_chat_and_sidebar_keep_distinct_scroll_owners(self):
        css = self.read_static("style_v2.css")
        self.assertIn("html,\nbody", css)
        self.assertIn("overflow:hidden", css)
        self.assertIn(".chat{", css)
        self.assertIn(".chat{\n\n    flex:1;\n\n    overflow-y:auto", css)
        self.assertIn("#recentChats {\n    overflow-y: auto;", css)
        self.assertIn(".message pre", css)
        self.assertIn("overflow-x: auto", css)
        self.assertIn("#message", css)
        self.assertIn("max-height:180px", css)

    def test_main_frame_assigns_each_divider_to_one_surface(self):
        css = self.read_static("style_v2.css")
        self.assertIn("APP FRAME DIVIDER OWNERSHIP", css)
        self.assertIn("border-right: 1px solid var(--surface-divider)", css)
        self.assertIn("html[data-theme] .sidebar-header {\n    border-bottom: 0;", css)
        self.assertIn("html[data-theme] .topbar {\n    border: 0;\n    border-bottom: 1px solid var(--surface-divider);", css)
        self.assertIn("Do not paint a second, inset right-edge line", css)

    def test_sidebar_toggle_has_scoped_theme_aware_interaction_states(self):
        css = self.read_static("style_v2.css")
        self.assertIn("SIDEBAR TOGGLE INTERACTION STATES", css)
        self.assertIn("html[data-theme] :is(#sidebarToggle, #mobileMenuBtn)", css)
        self.assertIn("html[data-theme] :is(#sidebarToggle, #mobileMenuBtn):active", css)
        self.assertIn("html[data-theme] :is(#sidebarToggle, #mobileMenuBtn):focus-visible", css)
        self.assertIn("color: var(--sidebar-icon-color)", css)
        self.assertIn("color: var(--sidebar-icon-hover-color)", css)
        self.assertNotIn(".sidebar.collapsed #sidebarToggle:hover {\n        background: #303030;", css)

    def test_recent_chats_heading_has_no_unused_icon_slot(self):
        template = self.read_template("index_v2.html")
        css = self.read_static("style_v2.css")
        header = template.split('<div class="recent-header">', 1)[1].split("</div>", 1)[0]

        self.assertIn("Recent Chats", header)
        self.assertNotIn("<button", header)
        self.assertNotIn("fa-list", header)
        self.assertIn('id="recentChats"', template)
        self.assertIn("justify-content:flex-start;", css)

    def test_chat_settings_subscription_and_dialogs_have_bounded_scroll_regions(self):
        css = self.read_static("style_v2.css")
        for selector in (
            ".settings-panel",
            ".subscription-panel-card",
            ".break-reminder-card",
            ".subscription-limit-card",
            ".response-dialog-card",
            ".report-response-dialog",
            ".message-action-menu",
        ):
            with self.subTest(selector=selector):
                self.assertIn(selector, css)
        self.assertGreaterEqual(css.count("overscroll-behavior: contain"), 5)
        self.assertIn("max-height: calc(100dvh - 40px)", css)

    def test_authentication_and_register_pages_do_not_hide_scrollbars(self):
        login_css = self.read_static("login.css")
        register = self.read_template("register.html")
        self.assertNotIn("LOGIN PAGE - INVISIBLE SCROLL", login_css)
        self.assertNotIn("scrollbar-width: none", login_css)
        self.assertNotIn("::-webkit-scrollbar", login_css)
        self.assertNotIn("scrollbar-width: none", register)
        self.assertNotIn("display: none;\n            width: 0", register)
        self.assertIn("SCROLL / SMALL-VIEWPORT SAFETY", login_css)
        self.assertIn("overflow: visible !important", login_css)

    def test_legal_pages_remain_document_scrollers(self):
        privacy = self.read_template("privacy.html")
        terms = self.read_template("terms.html")
        acceptable_use = self.read_template("acceptable_use.html")
        login_css = self.read_static("login.css")
        self.assertIn('class="legal-body"', privacy)
        self.assertIn("overflow-y:auto", login_css)
        for source in (terms, acceptable_use):
            self.assertIn("overflow-y: auto", source)
            self.assertIn("scrollbars.css", source)

    def test_admin_tables_sidebar_and_dialog_body_own_their_overflow(self):
        css = self.read_static("admin.css")
        for declaration in (
            ".admin-sidebar",
            "overflow-y: auto",
            ".table-wrap",
            "overflow-x: auto",
            ".dialog-body",
            "overscroll-behavior: contain",
            "min-width: 0",
        ):
            self.assertIn(declaration, css)

    def test_legacy_dashboard_uses_existing_asset_and_scrollable_sidebar(self):
        template = self.read_template("dashbord.html")
        css = self.read_static("dashbord.css")
        self.assertIn("filename='dashbord.css'", template)
        self.assertIn(".sidebar{", css)
        self.assertIn("overflow-y:auto", css)
        self.assertIn(".content{", css)
        self.assertIn("min-width:0", css)

    def test_only_intentional_horizontal_carousels_hide_their_scrollbar(self):
        css = self.read_static("style_v2.css")
        self.assertIn(".suggestion-row::-webkit-scrollbar", css)
        self.assertIn("#imagePreview.attachment-preview::-webkit-scrollbar", css)
        self.assertNotRegex(css, r"(?m)^\s*html::-webkit-scrollbar")
        self.assertNotRegex(css, r"(?m)^\s*body::-webkit-scrollbar")


if __name__ == "__main__":
    unittest.main()
