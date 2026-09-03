import pathlib
import unittest
import uuid
from datetime import datetime, timezone
from unittest.mock import patch

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import create_conversation, create_user, delete_user, get_user_by_email
from services.utilities import UtilityError, calculate, current_datetime_payload


ROOT = pathlib.Path(__file__).resolve().parents[1]


class UtilityServiceTests(unittest.TestCase):
    def test_current_datetime_is_timezone_aware_and_explicit(self):
        payload = current_datetime_payload(
            "Asia/Kolkata", datetime(2026, 9, 1, 12, 0, tzinfo=timezone.utc)
        )
        self.assertEqual(payload["timezone"], "Asia/Kolkata")
        self.assertEqual(payload["timezone_source"], "explicit")
        self.assertEqual(payload["date"], "2026-09-01")
        self.assertEqual(payload["time"], "17:30:00")

    def test_invalid_timezone_is_rejected(self):
        with self.assertRaisesRegex(UtilityError, "valid IANA timezone"):
            current_datetime_payload("Not/AZone")

    def test_calculator_supports_safe_arithmetic(self):
        self.assertEqual(calculate("(25 * 17 + 0.5) / 2"), "212.75")
        self.assertEqual(calculate("2^8"), "256")
        self.assertEqual(calculate("10 % 3"), "1")

    def test_calculator_rejects_unsafe_or_abusive_expressions(self):
        for expression in (
            "__import__('os').system('whoami')",
            "(1).__class__",
            "2 ** 1000",
            "1+" * 100,
        ):
            with self.assertRaises(UtilityError):
                calculate(expression)
        with self.assertRaisesRegex(UtilityError, "divide by zero"):
            calculate("1 / 0")


class UtilityApiAndReminderTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:12]
        self.user_a = self._make_user(f"utility-a-{suffix}@example.com")
        self.user_b = self._make_user(f"utility-b-{suffix}@example.com")
        self.conversation_a = create_conversation(self.user_a, "Utilities")
        self.conversation_b = create_conversation(self.user_b, "Utilities")

    def tearDown(self):
        for user_id in (self.user_a, self.user_b):
            try:
                delete_user(user_id)
            except Exception:
                pass

    def _make_user(self, email):
        create_user(email.split("@", 1)[0], email, "test-pass-123")
        return get_user_by_email(email)["id"]

    def _login(self, user_id, conversation_id):
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = user_id
            session_data["role"] = "user"
            session_data["conversation_id"] = conversation_id

    def _create_reminder(self, title="Call Sam", when="2026-09-01 17:00"):
        return self.client.post("/api/reminders", json={
            "title": title,
            "scheduled_for": when,
            "timezone": "Asia/Kolkata",
        })

    def test_utility_apis_require_authentication(self):
        self.assertEqual(self.client.get("/api/utilities/current-datetime").status_code, 401)
        self.assertEqual(self.client.post("/api/utilities/calculate", json={"expression": "2+2"}).status_code, 401)
        self.assertEqual(self.client.get("/api/reminders").status_code, 401)
        self.assertEqual(self.client.get("/api/reminders/due").status_code, 401)

    def test_current_datetime_and_calculator_api_are_local_and_validated(self):
        self._login(self.user_a, self.conversation_a)
        time_response = self.client.get("/api/utilities/current-datetime?timezone=Asia/Kolkata")
        self.assertEqual(time_response.status_code, 200)
        self.assertEqual(time_response.get_json()["current_datetime"]["timezone"], "Asia/Kolkata")
        self.assertEqual(self.client.get("/api/utilities/current-datetime?timezone=Bad/Zone").status_code, 400)
        calculation = self.client.post("/api/utilities/calculate", json={"expression": "(3.5 + 2) * 4"})
        self.assertEqual(calculation.status_code, 200)
        self.assertEqual(calculation.get_json()["result"], "22")
        self.assertEqual(self.client.post("/api/utilities/calculate", json={"expression": "__import__('os')"}).status_code, 400)

    def test_reminders_create_list_cancel_due_and_owner_isolation(self):
        self._login(self.user_a, self.conversation_a)
        created = self._create_reminder(when="2020-01-01 00:00")
        self.assertEqual(created.status_code, 201)
        payload = created.get_json()
        reminder_id = payload["reminder"]["id"]
        self.assertTrue(payload["scheduler_required"])
        self.assertEqual(payload["delivery_status"], "SCHEDULER_REQUIRED")
        self.assertTrue(payload["reminder"]["scheduled_for"].endswith("Z"))
        listed = self.client.get("/api/reminders").get_json()["reminders"]
        self.assertEqual([item["id"] for item in listed], [reminder_id])
        self.assertEqual([item["id"] for item in self.client.get("/api/reminders/due").get_json()["reminders"]], [reminder_id])

        self._login(self.user_b, self.conversation_b)
        self.assertEqual(self.client.get("/api/reminders").get_json()["reminders"], [])
        self.assertEqual(self.client.delete(f"/api/reminders/{reminder_id}").status_code, 404)

        self._login(self.user_a, self.conversation_a)
        cancelled = self.client.delete(f"/api/reminders/{reminder_id}")
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.get_json()["reminder"]["status"], "cancelled")
        self.assertEqual(self.client.get("/api/reminders/due").get_json()["reminders"], [])

    def test_reminder_validation_is_strict(self):
        self._login(self.user_a, self.conversation_a)
        for payload in (
            {"title": "", "scheduled_for": "2026-09-01 17:00", "timezone": "Asia/Kolkata"},
            {"title": "x" * 161, "scheduled_for": "2026-09-01 17:00", "timezone": "Asia/Kolkata"},
            {"title": "Call", "scheduled_for": "tomorrow at five", "timezone": "Asia/Kolkata"},
            {"title": "Call", "scheduled_for": "2026-09-01 17:00", "timezone": "Bad/Zone"},
            {"title": "Call", "scheduled_for": "2026-09-01 17:00", "timezone": "Asia/Kolkata", "user_id": self.user_b},
        ):
            self.assertEqual(self.client.post("/api/reminders", json=payload).status_code, 400)

    @patch("app.complete_text", side_effect=AssertionError("provider must not be called"))
    def test_chat_routes_exact_utilities_without_provider_calls(self, mock_complete):
        self._login(self.user_a, self.conversation_a)
        time_response = self.client.post("/ask", data={"message": "What time is it in Asia/Kolkata?"})
        self.assertEqual(time_response.status_code, 200)
        self.assertEqual(time_response.get_json()["utility"]["capability"], "CURRENT_TIME")
        calculation = self.client.post("/ask", data={"message": "25 * 17"})
        self.assertEqual(calculation.status_code, 200)
        self.assertEqual(calculation.get_json()["reply"], "25 * 17 = 425")
        reminder = self.client.post("/ask", data={
            "message": "Remind me at 2026-09-01 17:00 Asia/Kolkata to call Sam"
        })
        self.assertEqual(reminder.status_code, 200)
        self.assertEqual(reminder.get_json()["utility"]["capability"], "REMINDER_CREATE")
        ambiguous = self.client.post("/ask", data={"message": "Remind me tomorrow at 5 PM to call Sam"})
        self.assertEqual(ambiguous.status_code, 200)
        self.assertEqual(ambiguous.get_json()["utility"]["error_code"], "reminder_schedule_required")
        mock_complete.assert_not_called()

    @patch("app.complete_text", return_value="provider reply")
    def test_ordinary_chat_is_not_hijacked_and_response_options_survive(self, mock_complete):
        self._login(self.user_a, self.conversation_a)
        response = self.client.post("/ask", data={
            "message": "Can you explain how time zones work?",
            "think_enabled": "true",
            "deep_research_enabled": "false",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["reply"], "provider reply")
        mock_complete.assert_called_once()


class UtilityFrontendBoundaryTests(unittest.TestCase):
    def test_no_fake_skill_or_reminder_scheduler_ui_is_added(self):
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        self.assertIn('id="skillsPanel"', template)
        self.assertIn("No additional skills are available yet.", template)
        self.assertNotIn('id="reminderScheduler"', template)
        self.assertNotIn("setInterval(createReminder", script)


if __name__ == "__main__":
    unittest.main()
