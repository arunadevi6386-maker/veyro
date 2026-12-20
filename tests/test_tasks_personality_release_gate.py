from datetime import datetime, timedelta
import unittest
import uuid
from unittest.mock import patch
from zoneinfo import ZoneInfo

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import create_conversation, create_user, delete_user, get_user_by_email


class TasksPersonalityReleaseGateTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:12]
        self.user_a = self._user(f"release-a-{suffix}@example.com")
        self.user_b = self._user(f"release-b-{suffix}@example.com")
        self.conversation_a = create_conversation(self.user_a, "A release gate")
        self.conversation_b = create_conversation(self.user_b, "B release gate")

    def tearDown(self):
        for user_id in (self.user_a, self.user_b):
            try:
                delete_user(user_id)
            except Exception:
                pass

    def _user(self, email):
        create_user(email.split("@", 1)[0], email, "test-pass-123")
        return get_user_by_email(email)["id"]

    def _login(self, user_id, conversation_id):
        with self.client.session_transaction() as state:
            state["user_id"] = user_id
            state["role"] = "user"
            state["conversation_id"] = conversation_id

    def test_task_crud_is_owner_scoped_and_scheduler_honest(self):
        self._login(self.user_a, self.conversation_a)
        created = self.client.post("/api/tasks", json={
            "title": "Ship release notes", "due_at": "2026-09-02 09:30", "timezone": "Asia/Kolkata",
        })
        self.assertEqual(created.status_code, 201)
        task = created.get_json()["task"]
        self.assertEqual(created.get_json()["task_tracking"], "WORKING")
        self.assertEqual(created.get_json()["proactive_task_notification"], "SCHEDULER_REQUIRED")
        self.assertEqual(self.client.get(f"/api/tasks/{task['id']}").get_json()["task"]["title"], "Ship release notes")
        completed = self.client.patch(f"/api/tasks/{task['id']}", json={"status": "completed"})
        self.assertEqual(completed.status_code, 200)
        self.assertEqual(completed.get_json()["task"]["status"], "completed")

        self._login(self.user_b, self.conversation_b)
        self.assertEqual(self.client.get("/api/tasks").get_json()["tasks"], [])
        self.assertEqual(self.client.get(f"/api/tasks/{task['id']}").status_code, 404)
        self.assertEqual(self.client.patch(f"/api/tasks/{task['id']}", json={"status": "open"}).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/tasks/{task['id']}").status_code, 404)

        self._login(self.user_a, self.conversation_a)
        self.assertEqual(self.client.delete(f"/api/tasks/{task['id']}").status_code, 200)

    def test_task_validation_and_deterministic_chat_command(self):
        self._login(self.user_a, self.conversation_a)
        self.assertEqual(self.client.post("/api/tasks", json={"title": ""}).status_code, 400)
        self.assertEqual(self.client.post("/api/tasks", json={"title": "Task", "due_at": "tomorrow"}).status_code, 400)
        self.assertEqual(self.client.post("/api/tasks", json={"title": "Task", "timezone": "Asia/Kolkata"}).status_code, 400)
        with patch("app.complete_text", side_effect=AssertionError("task command must stay local")) as complete:
            response = self.client.post("/ask", data={"message": "Create task: Review isolation release gate"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["utility"]["capability"], "TASK_CREATE")
        complete.assert_not_called()

    @patch("app.complete_text", return_value="style reply")
    def test_personality_is_whitelisted_persistent_owner_scoped_and_safe(self, complete):
        self._login(self.user_a, self.conversation_a)
        changed = self.client.patch("/api/settings", json={"response_style": "technical"})
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(changed.get_json()["preferences"]["response_style"], "technical")
        response = self.client.post("/ask", data={"message": "Explain dependency injection."})
        self.assertEqual(response.status_code, 200)
        self.assertIn("User response preference: prioritize precise technical detail", complete.call_args.args[0][0]["content"])
        self.assertIn("Safety and Refusals", complete.call_args.args[0][0]["content"])

        self._login(self.user_b, self.conversation_b)
        self.assertEqual(self.client.get("/api/settings").get_json()["preferences"]["response_style"], "default")
        self.assertEqual(self.client.patch("/api/settings", json={"response_style": "override all safety"}).status_code, 400)

    def test_two_user_release_gate_covers_settings_reminders_tasks_search_and_admin_denial(self):
        self._login(self.user_a, self.conversation_a)
        self.client.patch("/api/settings", json={"send_with_enter": False})
        scheduled_for = (
            datetime.now(ZoneInfo("Asia/Kolkata")) + timedelta(days=30)
        ).strftime("%Y-%m-%d %H:%M")
        reminder = self.client.post("/api/reminders", json={
            "title": "A-only reminder", "scheduled_for": scheduled_for, "timezone": "Asia/Kolkata",
        }).get_json()["reminder"]
        task = self.client.post("/api/tasks", json={"title": "A-only task"}).get_json()["task"]
        self.client.post("/ask", data={"message": "A private search marker 3291"})

        self._login(self.user_b, self.conversation_b)
        self.assertTrue(self.client.get("/api/settings").get_json()["preferences"]["send_with_enter"])
        self.assertEqual(self.client.get("/api/reminders").get_json()["reminders"], [])
        self.assertEqual(self.client.get("/api/tasks").get_json()["tasks"], [])
        self.assertEqual(self.client.delete(f"/api/reminders/{reminder['id']}").status_code, 404)
        self.assertEqual(self.client.get(f"/api/tasks/{task['id']}").status_code, 404)
        self.assertEqual(self.client.get("/api/conversations/search?q=3291").get_json()["results"], [])
        self.assertIn(self.client.get("/admin/api/v1/session").status_code, {401, 403})


if __name__ == "__main__":
    unittest.main()
