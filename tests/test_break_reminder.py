import pathlib
import re
import unittest

from lxml import html


ROOT = pathlib.Path(__file__).resolve().parents[1]


class BreakReminderContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        cls.template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        start = cls.script.index("// Device-local wellbeing timing only.")
        end = cls.script.index("function selectedContextPreviewText", start)
        cls.feature = cls.script[start:end]

    def test_01_threshold_is_exactly_eight_active_hours(self):
        self.assertIn("BREAK_REMINDER_THRESHOLD_MS = 8 * 60 * 60 * 1000", self.feature)

    def test_02_not_due_before_eight_active_hours(self):
        self.assertIn("state.continuousActiveMs < BREAK_REMINDER_THRESHOLD_MS", self.feature)

    def test_03_free_uses_the_same_reminder_logic(self):
        self.assertNotIn('planCode === "free"', self.feature)

    def test_04_starter_uses_the_same_reminder_logic(self):
        self.assertNotIn('planCode === "starter"', self.feature)

    def test_05_plus_uses_the_same_reminder_logic(self):
        self.assertNotIn('planCode === "plus"', self.feature)

    def test_06_pro_uses_the_same_reminder_logic(self):
        self.assertNotIn('planCode === "pro"', self.feature)

    def test_07_no_subscription_or_limit_dependency_exists(self):
        for forbidden in (
            "currentSubscriptionState", "subscription_limit_hit", "payment_verified",
            "getSubscriptionActionState", "enforce_limit",
        ):
            self.assertNotIn(forbidden, self.feature)

    def test_08_hidden_tab_time_is_excluded(self):
        self.assertIn('document.visibilityState === "visible"', self.feature)
        self.assertIn("next.wasVisible && observedAt < activeUntil", self.feature)

    def test_09_idle_time_is_excluded_after_five_minutes(self):
        self.assertIn("IDLE_THRESHOLD_MS = 5 * 60 * 1000", self.feature)
        self.assertIn("const activeUntil = next.lastActivityAt + IDLE_THRESHOLD_MS", self.feature)

    def test_10_visible_meaningful_activity_is_counted(self):
        self.assertIn('["pointerdown", "keydown", "touchstart", "scroll"]', self.feature)
        self.assertIn("recordWellbeingActivity", self.feature)

    def test_11_fifteen_minute_away_period_resets_the_session(self):
        self.assertIn("SESSION_BREAK_RESET_MS = 15 * 60 * 1000", self.feature)
        self.assertIn("now - next.inactiveSinceAt >= SESSION_BREAK_RESET_MS", self.feature)
        self.assertIn("return createWellbeingState(now, visible)", self.feature)

    def test_12_short_hidden_interruptions_do_not_reset(self):
        reset_condition = re.search(
            r"now - next\.inactiveSinceAt >= SESSION_BREAK_RESET_MS", self.feature
        )
        self.assertIsNotNone(reset_condition)
        self.assertIn('document.addEventListener("visibilitychange"', self.feature)

    def test_13_continue_working_dismisses_without_lockout(self):
        self.assertIn("breakReminderContinue", self.feature)
        self.assertIn("button?.addEventListener(\"click\", dismissBreakReminder)", self.feature)

    def test_14_close_button_dismisses_without_lockout(self):
        self.assertIn("breakReminderClose", self.feature)
        self.assertIn("breakReminderDialog.hidden = true", self.feature)

    def test_15_take_a_break_is_advisory_and_dismissible(self):
        self.assertIn("breakReminderTakeBreak", self.feature)
        self.assertNotIn("disabled = true", self.feature)

    def test_16_the_composer_is_never_disabled_or_rewritten(self):
        self.assertNotIn("input.disabled", self.feature)
        self.assertNotIn("input.value =", self.feature)

    def test_17_dismissal_uses_a_two_hour_active_cooldown(self):
        self.assertIn("BREAK_REMINDER_COOLDOWN_MS = 2 * 60 * 60 * 1000", self.feature)
        self.assertIn("state.continuousActiveMs - state.lastReminderActiveMs >= BREAK_REMINDER_COOLDOWN_MS", self.feature)

    def test_18_refresh_restores_neutral_local_timing_state_without_counting_gap(self):
        self.assertIn('WELLBEING_SESSION_STORAGE_KEY = "veyro-wellbeing-continuous-session-v1"', self.feature)
        self.assertIn("localStorage.getItem(WELLBEING_SESSION_STORAGE_KEY)", self.feature)
        self.assertIn("A reload cannot prove that the intervening time was active", self.feature)

    def test_19_long_away_period_before_refresh_resets(self):
        self.assertIn("now - gapStartedAt >= SESSION_BREAK_RESET_MS", self.feature)

    def test_20_logout_clears_the_device_local_timer(self):
        self.assertIn("clearWellbeingSessionForLogout", self.feature)
        self.assertIn("localStorage.removeItem(WELLBEING_SESSION_STORAGE_KEY)", self.feature)
        self.assertIn("a[href=\"/logout\"]", self.feature)

    def test_21_existing_dialogs_defer_the_reminder(self):
        self.assertIn("isAnotherVeyroModalOpen", self.feature)
        self.assertIn("activeResponseDialog", self.feature)
        self.assertIn("[role=\"dialog\"], [role=\"alertdialog\"]", self.feature)
        self.assertIn("requestBreakReminderPresentation();", self.script)

    def test_22_active_composer_interaction_defers_briefly(self):
        self.assertIn("BREAK_REMINDER_COMPOSER_SETTLE_MS = 1500", self.feature)
        self.assertIn("lastComposerInteractionAt", self.feature)
        self.assertIn("composerInteractionIsSettled", self.feature)

    def test_23_dialog_is_accessible_and_theme_aware(self):
        document = html.fromstring(self.template)
        dialog = document.xpath('//*[@id="breakReminderDialog"]')[0]
        self.assertEqual(dialog.get("role"), "dialog")
        self.assertEqual(dialog.get("aria-modal"), "true")
        self.assertEqual(dialog.get("aria-labelledby"), "breakReminderTitle")
        self.assertIn("html[data-theme=\"dark\"] .break-reminder-card", self.css)
        self.assertIn("html[data-theme=\"light\"] .break-reminder-card", self.css)
        self.assertIn("html[data-theme=\"glass\"] .break-reminder-card", self.css)

    def test_24_mobile_dialog_uses_safe_margins_and_responsive_actions(self):
        mobile_css = self.css.split("@media (max-width: 768px) {", 1)[-1]
        self.assertIn(".break-reminder-dialog", mobile_css)
        self.assertIn("env(safe-area-inset-bottom)", mobile_css)
        self.assertIn(".break-reminder-actions > button", mobile_css)


if __name__ == "__main__":
    unittest.main()
