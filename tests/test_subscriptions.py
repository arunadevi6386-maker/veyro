import pathlib
import re
import unittest
import uuid

from lxml import html

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import (
    create_user,
    delete_user,
    get_user_by_email,
    get_user_subscription,
)
from services.subscription_catalog import (
    PLAN_CODES,
    SUBSCRIPTION_PLANS,
    get_feature_limit,
    get_subscription_action_state,
    is_numeric_limit,
)


ROOT = pathlib.Path(__file__).resolve().parents[1]


class SubscriptionCatalogTests(unittest.TestCase):
    def test_owner_plan_catalog_is_exact_and_uses_only_approved_limits(self):
        self.assertEqual(PLAN_CODES, ("free", "starter", "plus", "pro"))
        self.assertEqual(set(SUBSCRIPTION_PLANS), set(PLAN_CODES))
        self.assertEqual(
            [SUBSCRIPTION_PLANS[code]["price_monthly_inr"] for code in PLAN_CODES],
            [0, 499, 1499, 2999],
        )
        self.assertEqual(
            [get_subscription_action_state(code) for code in PLAN_CODES],
            [
                {"visible": True, "label": "Buy Subscription"},
                {"visible": True, "label": "Upgrade"},
                {"visible": True, "label": "Upgrade"},
                {"visible": True, "label": "Manage Plan"},
            ],
        )
        self.assertEqual(
            get_subscription_action_state("pro", limit_hit=True),
            {"visible": True, "label": "Manage Plan"},
        )

        free = SUBSCRIPTION_PLANS["free"]["limits"]
        self.assertEqual(
            free,
            {
                "chat": {
                    "kind": "numeric", "value": 84, "unit": "hour",
                    "period": "week", "fair_use": True,
                    "fair_use_ceiling": False, "enforceable": True,
                },
                "voice": {
                    "kind": "numeric", "value": 21, "unit": "hour",
                    "period": "week", "fair_use": True,
                    "fair_use_ceiling": False, "enforceable": True,
                },
                "image_generation": {
                    "kind": "numeric", "value": 7, "unit": "generation",
                    "period": "week", "fair_use": False,
                    "fair_use_ceiling": False, "enforceable": True,
                },
                "screen_guide": {
                    "kind": "numeric", "value": 7, "unit": "hour",
                    "period": "week", "fair_use": True,
                    "fair_use_ceiling": False, "enforceable": True,
                },
            },
        )

        for code in ("starter", "plus"):
            self.assertTrue(all(
                limit["kind"] == "descriptive" and not limit["enforceable"]
                for limit in SUBSCRIPTION_PLANS[code]["limits"].values()
            ))

        pro = SUBSCRIPTION_PLANS["pro"]["limits"]
        self.assertEqual(get_feature_limit("pro", "chat")["value"], 24)
        self.assertEqual(pro["chat"]["period"], "day")
        self.assertTrue(pro["chat"]["fair_use_ceiling"])
        self.assertEqual(pro["voice"]["value"], 12)
        self.assertEqual(pro["voice"]["period"], "day")
        self.assertEqual(pro["image_generation"]["label"], "Highest paid allowance")
        self.assertEqual(pro["screen_guide"]["label"], "Highest paid allowance")
        self.assertTrue(is_numeric_limit(free["chat"]))
        self.assertFalse(is_numeric_limit(SUBSCRIPTION_PLANS["starter"]["limits"]["chat"]))


class SubscriptionApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:12]
        self.user_a = self._create_user(f"subscription-a-{suffix}@example.com")
        self.user_b = self._create_user(f"subscription-b-{suffix}@example.com")

    def tearDown(self):
        for user_id in (self.user_a, self.user_b):
            try:
                delete_user(user_id)
            except Exception:
                pass

    def _create_user(self, email):
        create_user(email.split("@", 1)[0], email, "test-pass-123")
        return get_user_by_email(email)["id"]

    def _login(self, user_id):
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = user_id
            session_data["role"] = "user"

    def test_new_and_existing_accounts_resolve_to_free(self):
        self.assertEqual(get_user_subscription(self.user_a)["plan_code"], "free")
        self._login(self.user_b)
        response = self.client.get("/api/subscription")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["current_plan"], "free")
        self.assertFalse(data["payment_verified"])
        self.assertFalse(data["payments_connected"])
        self.assertFalse(data["subscription_limit_hit"])
        self.assertEqual(data["top_action"], {"visible": True, "label": "Buy Subscription"})
        self.assertEqual(data["current_subscription"]["selection_source"], "default")
        self.assertNotIn("user_id", data["current_subscription"])

    def test_subscription_requires_authentication(self):
        self.assertEqual(self.client.get("/api/subscription").status_code, 401)
        self.assertEqual(
            self.client.patch("/api/subscription", json={"plan": "plus"}).status_code,
            401,
        )

    def test_valid_manual_selection_persists_and_never_verifies_payment(self):
        self._login(self.user_a)
        changed = self.client.patch("/api/subscription", json={"plan": "plus"})
        self.assertEqual(changed.status_code, 200)
        data = changed.get_json()
        self.assertEqual(data["current_plan"], "plus")
        self.assertEqual(data["current_subscription"]["plan_code"], "plus")
        self.assertFalse(data["current_subscription"]["payment_verified"])
        self.assertEqual(data["current_subscription"]["selection_source"], "manual_test")
        self.assertEqual(self.client.get("/api/subscription").get_json()["current_plan"], "plus")

        page = self.client.get("/").get_data(as_text=True)
        sidebar = page.split("<aside", 1)[1].split("</aside>", 1)[0]
        settings = page.split('id="settingsPanel"', 1)[1]
        self.assertIn('id="subscriptionTopLabel">Upgrade', page)
        self.assertIn('id="sidebarPlanLabel">Plus', sidebar)
        self.assertNotIn("@example.com", sidebar)
        self.assertIn("subscription-a-", settings)

    def test_top_action_follows_the_canonical_plan_state(self):
        self._login(self.user_a)
        expected_actions = {
            "free": {"visible": True, "label": "Buy Subscription"},
            "starter": {"visible": True, "label": "Upgrade"},
            "plus": {"visible": True, "label": "Upgrade"},
            "pro": {"visible": True, "label": "Manage Plan"},
        }
        for plan_code, expected_action in expected_actions.items():
            if plan_code != "free":
                self.assertEqual(
                    self.client.patch("/api/subscription", json={"plan": plan_code}).status_code,
                    200,
                )
            data = self.client.get("/api/subscription").get_json()
            self.assertEqual(data["current_plan"], plan_code)
            self.assertEqual(data["top_action"], expected_action)

        self.assertNotEqual(expected_actions["pro"]["label"], "Upgrade")
        self.assertNotEqual(expected_actions["pro"]["label"], "Buy Subscription")

    def test_strict_payload_rejection_and_user_scoping(self):
        self._login(self.user_a)
        for payload in (
            {}, {"plan": "enterprise"}, {"plan": 3},
            {"plan": "pro", "user_id": self.user_b},
            {"plan": "pro", "payment_verified": True},
            {"plan": "pro", "price": 1},
            {"plan": "pro", "limits": {}},
            {"plan": "pro", "selection_source": "manual_test"},
            {"plan": "pro", "status": "active"},
        ):
            self.assertEqual(
                self.client.patch("/api/subscription", json=payload).status_code,
                400,
            )

        self.assertEqual(
            self.client.patch("/api/subscription", json={"plan": "pro"}).status_code,
            200,
        )
        self.assertEqual(get_user_subscription(self.user_a)["plan_code"], "pro")
        self.assertEqual(get_user_subscription(self.user_b)["plan_code"], "free")
        pro_data = self.client.get("/api/subscription").get_json()
        self.assertEqual(pro_data["top_action"], {"visible": True, "label": "Manage Plan"})
        pro_page = html.fromstring(self.client.get("/").get_data(as_text=True))
        pro_top_action = pro_page.xpath('//*[@id="subscriptionButton"]')[0]
        self.assertNotIn("hidden", pro_top_action.attrib)
        self.assertEqual(
            " ".join(pro_top_action.xpath('.//*[@id="subscriptionTopLabel"]//text()')).strip(),
            "Manage Plan",
        )
        self.assertIn("Pro", " ".join(pro_page.xpath('//*[@id="sidebarPlanLabel"]//text()')))
        self.assertTrue(pro_page.xpath('//*[@id="openSubscriptionFromSettings"]'))

    def test_rendered_home_keeps_composer_children_outside_hidden_edit_notice(self):
        self._login(self.user_a)
        document = html.fromstring(self.client.get("/").get_data(as_text=True))
        composers = document.xpath(
            '//*[contains(concat(" ", normalize-space(@class), " "), " input-box ")]'
        )
        self.assertEqual(len(composers), 1)
        composer = composers[0]
        self.assertEqual(composer.getparent().tag, "footer")
        self.assertIn("bottom", composer.getparent().get("class", "").split())

        direct_ids = {child.get("id") for child in composer.xpath("./*")}
        self.assertTrue({"editResendNotice", "selectedContextChip", "message"} <= direct_ids)
        self.assertEqual(
            len(composer.xpath(
                './div[contains(concat(" ", normalize-space(@class), " "), " input-toolbar ")]'
            )),
            1,
        )
        for element_id in ("attachBtn", "pluginBtn", "responseModeButton", "visionBtn", "micBtn", "sendBtn"):
            self.assertEqual(len(composer.xpath(f'.//*[@id="{element_id}"]')), 1)

        edit_notice = composer.xpath('./*[@id="editResendNotice"]')[0]
        self.assertFalse(edit_notice.xpath('.//*[@id="message"]'))
        self.assertFalse(edit_notice.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " input-toolbar ")]'))


class SubscriptionFrontendContractTests(unittest.TestCase):
    def test_shared_state_drives_subscription_ui_without_payment_forms(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

        for element_id in (
            "subscriptionButton", "subscriptionTopLabel", "sidebarPlanLabel",
            "settingsSubscriptionSection", "settingsLimitsSection",
            "openSubscriptionFromSettings", "subscriptionPanel",
            "subscriptionPlanCards", "subscriptionConfirmDialog",
        ):
            self.assertIn(f'id="{element_id}"', template)
        self.assertIn('id="settingsAccountSection"', template)
        self.assertIn('{{ account_profile.email or "Veyro account" }}', template)
        self.assertIn("function getSubscriptionActionState(subscriptionState)", script)
        self.assertIn("const serverAction = subscriptionState?.top_action", script)
        self.assertIn('planCode === "pro"', script)
        self.assertIn('label: "Manage Plan"', script)
        self.assertIn('label: "Buy Subscription"', script)
        self.assertIn("subscriptionButton.hidden = !topAction.visible", script)
        action_handler = script.split('subscriptionButton.addEventListener("click", function () {', 1)[1].split("});", 1)[0]
        self.assertIn("openSubscriptionPanel();", action_handler)
        self.assertNotIn("openSettingsPanel", action_handler)
        self.assertIn('fetch("/api/subscription")', script)
        self.assertIn('method: "PATCH"', script)
        self.assertIn('No payment will be charged. This selection is for testing.', script)
        self.assertNotIn("Razorpay", script + template)
        self.assertNotIn("Stripe", script + template)
        self.assertIn("grid-template-columns: repeat(4, minmax(0, 1fr))", css)
        self.assertIn("grid-template-columns: 1fr", css)
        self.assertIn(".status-subscription", css)
        self.assertIn("min-height: 40px", css)
        self.assertIn("@media (max-width: 768px)", css)
        self.assertIn(".top-right", css)
        self.assertIn("env(safe-area-inset-bottom)", css)
        for theme in ("dark", "light", "glass"):
            self.assertIn(f'html[data-theme="{theme}"] .subscription-panel-card', css)

    def test_composer_markup_remains_structural_and_subscription_css_is_scoped(self):
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        document = html.fromstring(template)
        composer = document.xpath('//*[contains(concat(" ", normalize-space(@class), " "), " input-box ")]')
        self.assertEqual(len(composer), 1)
        composer = composer[0]
        self.assertEqual(composer.getparent().tag, "footer")
        self.assertIn("bottom", composer.getparent().get("class", "").split())
        for element_id in (
            "message", "attachBtn", "pluginBtn", "responseModeButton", "visionBtn",
            "micBtn", "sendBtn", "selectedContextChip",
        ):
            self.assertEqual(len(composer.xpath(f'.//*[@id="{element_id}"]')), 1)
        self.assertEqual(len(document.xpath('//*[@id="subscriptionPanel"]')), 1)
        self.assertFalse(document.xpath('//*[contains(concat(" ", normalize-space(@class), " "), " bottom ")]//*[@id="subscriptionPanel"]'))
        self.assertNotIn(
            "</button>\n                </button>\n\n                <div\n                    id=\"selectedContextChip\"",
            template,
        )

        critical_selectors = (".input-box", ".bottom", "#message", ".input-toolbar")
        for selector_group, declarations in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
            if not any(selector in selector_group for selector in critical_selectors):
                continue
            # The existing mobile drawer intentionally hides the main content
            # while the sidebar covers it; it is not a collapsed composer.
            if ".sidebar.mobile-open ~ .main" in selector_group:
                continue
            normalised = re.sub(r"\s+", "", declarations.lower())
            self.assertNotIn("display:none", normalised, selector_group)
            self.assertNotIn("visibility:hidden", normalised, selector_group)
            self.assertNotIn("height:0", normalised, selector_group)
            self.assertNotIn("max-height:0", normalised, selector_group)

        subscription_css = css.split("SUBSCRIPTION FOUNDATION", 1)[1].split(
            ".message.ai.is-regenerating", 1
        )[0]
        for composer_selector in (".input-box", ".bottom", "#message", ".input-toolbar"):
            self.assertNotIn(composer_selector, subscription_css)
