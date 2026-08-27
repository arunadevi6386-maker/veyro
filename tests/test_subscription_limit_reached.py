import pathlib
import unittest

from lxml import html

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app, subscription_limit_error_response
from services.rate_limit import _too_many
from services.subscription_catalog import SUBSCRIPTION_PLANS
from services.subscription_limit_errors import (
    SUBSCRIPTION_LIMIT_REACHED_CODE,
    build_subscription_limit_error,
)


ROOT = pathlib.Path(__file__).resolve().parents[1]


class SubscriptionLimitContractTests(unittest.TestCase):
    def test_01_stable_structured_error_code_exists(self):
        payload = build_subscription_limit_error("free", "chat")
        self.assertEqual(payload["error"]["code"], SUBSCRIPTION_LIMIT_REACHED_CODE)

    def test_02_generic_rate_limit_response_is_distinct(self):
        with app.app_context():
            response, status = _too_many("Too many requests.")
        self.assertEqual(status, 429)
        self.assertEqual(response.get_json(), {"error": "Too many requests."})
        self.assertNotEqual(response.get_json()["error"], SUBSCRIPTION_LIMIT_REACHED_CODE)

    def test_03_unknown_features_are_rejected(self):
        with self.assertRaises(ValueError):
            build_subscription_limit_error("free", "anything_else")

    def test_04_free_chat_metadata_is_84_hours_per_week(self):
        self.assertEqual(build_subscription_limit_error("free", "chat")["error"]["limit"], {
            "value": 84, "unit": "hour", "period": "week",
        })

    def test_05_free_voice_metadata_is_21_hours_per_week(self):
        self.assertEqual(build_subscription_limit_error("free", "voice")["error"]["limit"], {
            "value": 21, "unit": "hour", "period": "week",
        })

    def test_06_free_image_metadata_is_7_generations_per_week(self):
        self.assertEqual(build_subscription_limit_error("free", "image_generation")["error"]["limit"], {
            "value": 7, "unit": "generation", "period": "week",
        })

    def test_07_free_screen_guide_metadata_is_7_hours_per_week(self):
        self.assertEqual(build_subscription_limit_error("free", "screen_guide")["error"]["limit"], {
            "value": 7, "unit": "hour", "period": "week",
        })

    def test_08_pro_chat_metadata_is_the_24_hour_fair_use_ceiling(self):
        self.assertEqual(build_subscription_limit_error("pro", "chat")["error"]["limit"], {
            "value": 24, "unit": "hour", "period": "day", "fair_use_ceiling": True,
        })

    def test_09_pro_voice_metadata_is_12_hours_per_day(self):
        self.assertEqual(build_subscription_limit_error("pro", "voice")["error"]["limit"], {
            "value": 12, "unit": "hour", "period": "day",
        })

    def test_10_starter_has_no_invented_numeric_limit(self):
        self.assertEqual(SUBSCRIPTION_PLANS["starter"]["limits"]["chat"]["kind"], "descriptive")
        with self.assertRaises(ValueError):
            build_subscription_limit_error("starter", "chat")

    def test_11_plus_has_no_invented_numeric_limit(self):
        self.assertEqual(SUBSCRIPTION_PLANS["plus"]["limits"]["chat"]["kind"], "descriptive")
        with self.assertRaises(ValueError):
            build_subscription_limit_error("plus", "chat")

    def test_12_pro_image_has_no_invented_numeric_limit(self):
        with self.assertRaises(ValueError):
            build_subscription_limit_error("pro", "image_generation")

    def test_13_pro_screen_guide_has_no_invented_numeric_limit(self):
        with self.assertRaises(ValueError):
            build_subscription_limit_error("pro", "screen_guide")

    def test_14_helper_is_server_response_shaped_and_accepts_authoritative_reset(self):
        with app.app_context():
            response, status = subscription_limit_error_response(
                "free", "chat", reset_at="2030-01-01T00:00:00Z"
            )
        self.assertEqual(status, 429)
        self.assertEqual(response.get_json()["error"]["reset_at"], "2030-01-01T00:00:00Z")

    def test_15_browser_cannot_self_declare_a_limit_hit(self):
        client = app.test_client()
        self.assertEqual(client.post("/api/subscription/limit-hit").status_code, 404)
        self.assertEqual(
            client.patch("/api/subscription", json={"plan": "free", "subscription_limit_hit": True}).status_code,
            401,
        )


class SubscriptionLimitFrontendContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        cls.template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        start = cls.script.index("const SUBSCRIPTION_LIMIT_REACHED_CODE")
        end = cls.script.index("function closeSubscriptionConfirmation", start)
        cls.feature = cls.script[start:end]

    def test_01_exact_structured_error_opens_the_shared_handler(self):
        self.assertIn("function handleSubscriptionLimitReached(responsePayload)", self.feature)
        self.assertIn("error.code !== SUBSCRIPTION_LIMIT_REACHED_CODE", self.feature)
        self.assertIn("requestSubscriptionLimitDialogPresentation()", self.feature)

    def test_02_generic_429_is_not_inferred_as_a_plan_limit(self):
        self.assertNotIn("status === 429", self.feature)
        self.assertIn("if (handleSubscriptionLimitReached(data))", self.script)

    def test_03_free_cta_is_view_plans(self):
        self.assertIn('model.plan === "free" ? "View plans"', self.feature)

    def test_04_starter_cta_is_upgrade(self):
        self.assertIn('model.plan === "free" ? "View plans" : "Upgrade"', self.feature)

    def test_05_plus_cta_is_upgrade(self):
        self.assertIn('model.plan === "free" ? "View plans" : "Upgrade"', self.feature)

    def test_06_pro_cta_is_view_limits(self):
        self.assertIn('isPro ? "View limits"', self.feature)

    def test_07_pro_never_displays_upgrade(self):
        self.assertIn('isPro ? "View limits" : model.plan === "free" ? "View plans" : "Upgrade"', self.feature)

    def test_08_close_icon_closes_the_dialog(self):
        self.assertIn("subscriptionLimitCloseIcon.addEventListener(\"click\", closeSubscriptionLimitDialog)", self.feature)

    def test_09_close_button_closes_the_dialog(self):
        self.assertIn("subscriptionLimitClose.addEventListener(\"click\", closeSubscriptionLimitDialog)", self.feature)

    def test_10_close_keeps_the_app_usable(self):
        self.assertIn("subscriptionLimitDialog.hidden = true", self.feature)
        self.assertNotIn("sendBtn.disabled", self.feature)

    def test_11_handler_does_not_disable_the_composer(self):
        self.assertNotIn("input.disabled", self.feature)
        self.assertNotIn("input.value =", self.feature)

    def test_12_authoritative_reset_metadata_is_rendered(self):
        self.assertIn("function subscriptionLimitResetText(resetAt)", self.feature)
        self.assertIn("return `Resets ${resetDate.toLocaleString()}.`", self.feature)

    def test_13_missing_reset_metadata_has_a_safe_fallback(self):
        self.assertIn("after the current usage period resets", self.feature)

    def test_14_repeated_events_use_duplicate_suppression(self):
        self.assertIn("SUBSCRIPTION_LIMIT_DIALOG_DEDUPE_MS = 3 * 60 * 1000", self.feature)
        self.assertIn("showSubscriptionLimitNotice(model)", self.feature)

    def test_15_plan_change_clears_stale_limit_state(self):
        self.assertIn("function clearSubscriptionLimitState()", self.feature)
        self.assertIn("clearSubscriptionLimitState();", self.script)

    def test_16_pro_limit_hit_does_not_replace_manage_plan_action(self):
        self.assertIn('return { visible: true, label: "Manage Plan" }', self.script)
        self.assertNotIn('label: "Limits"', self.script)

    def test_17_pro_without_an_active_limit_still_manages_the_plan(self):
        self.assertIn('if (planCode === "pro")', self.script)
        self.assertIn('return { visible: true, label: "Manage Plan" }', self.script)

    def test_18_wellbeing_state_remains_separate(self):
        self.assertNotIn("continuousActiveMs", self.feature)
        self.assertNotIn("BREAK_REMINDER_THRESHOLD_MS", self.feature)

    def test_19_modal_stacking_is_prevented(self):
        self.assertIn("function isAnotherSubscriptionLimitModalOpen()", self.feature)
        self.assertIn("[role=\"dialog\"], [role=\"alertdialog\"]", self.feature)

    def test_20_mobile_markup_is_responsive(self):
        self.assertIn(".subscription-limit-dialog", self.css)
        self.assertIn(".subscription-limit-actions > button", self.css)
        self.assertIn("env(safe-area-inset-bottom)", self.css)

    def test_21_dialog_is_accessible_and_theme_aware(self):
        document = html.fromstring(self.template)
        dialog = document.xpath('//*[@id="subscriptionLimitDialog"]')[0]
        self.assertEqual(dialog.get("role"), "dialog")
        self.assertEqual(dialog.get("aria-modal"), "true")
        self.assertTrue(document.xpath('//*[@id="subscriptionLimitCloseIcon"][@aria-label]'))
        for theme in ("dark", "light", "glass"):
            self.assertIn(f'html[data-theme="{theme}"] .subscription-limit-card', self.css)


if __name__ == "__main__":
    unittest.main()
