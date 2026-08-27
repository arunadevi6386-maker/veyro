import unittest
import uuid
from unittest.mock import patch

from database import (
    connect_db,
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
    save_message,
)
from app import app


class Day5Step4DbAuthTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email_a = f"db-a-{suffix}@example.com"
        self.email_b = f"db-b-{suffix}@example.com"
        create_user(f"dba{suffix}", self.email_a, "test-pass-123")
        create_user(f"dbb{suffix}", self.email_b, "test-pass-123")
        self.user_a = get_user_by_email(self.email_a)
        self.user_b = get_user_by_email(self.email_b)
        self.conv_a = create_conversation(self.user_a["id"], "Alpha chat")
        self.conv_b = create_conversation(self.user_b["id"], "Beta chat")
        save_message(self.conv_a, "user", "secret-a")
        save_message(self.conv_b, "user", "secret-b")

    def tearDown(self):
        delete_user(self.user_a["id"])
        delete_user(self.user_b["id"])

    def _login(self, user, conv, role="user"):
        with self.client.session_transaction() as sess:
            sess["user_id"] = user["id"]
            sess["role"] = role
            sess["conversation_id"] = conv

    def test_user_can_access_own_conversation(self):
        self._login(self.user_a, self.conv_a)
        response = self.client.get(f"/conversation/{self.conv_a}")
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertTrue(any("secret-a" in (row.get("content") or "") for row in body))
        listed = self.client.get("/conversations")
        ids = [row["id"] for row in listed.get_json()]
        self.assertIn(self.conv_a, ids)
        self.assertNotIn(self.conv_b, ids)

    def test_user_cannot_access_or_rename_other_conversation(self):
        self._login(self.user_a, self.conv_a)
        load_other = self.client.get(f"/conversation/{self.conv_b}")
        self.assertEqual(load_other.status_code, 403)
        rename_other = self.client.post(
            "/rename_chat",
            json={"id": self.conv_b, "title": "hijacked"},
        )
        self.assertEqual(rename_other.status_code, 403)

    def test_tag_route_is_user_scoped_and_24_char_limit(self):
        self._login(self.user_a, self.conv_a)

        long_tag = self.client.post(
            "/tag_chat",
            json={"id": self.conv_a, "tag": "x" * 25},
        )
        self.assertEqual(long_tag.status_code, 400)

        save_tag = self.client.post(
            "/tag_chat",
            json={"id": self.conv_a, "tag": "work"},
        )
        self.assertEqual(save_tag.status_code, 200)
        self.assertEqual(save_tag.get_json()["tag"], "work")

        listed = self.client.get("/conversations")
        self.assertIn("work", [row.get("tag") for row in listed.get_json()])

        other_user = self.client.post(
            "/tag_chat",
            json={"id": self.conv_b, "tag": "team"},
        )
        self.assertEqual(other_user.status_code, 403)

    def test_nonexistent_and_invalid_ids_are_safe(self):
        self._login(self.user_a, self.conv_a)
        missing = self.client.get("/conversation/99999999")
        self.assertEqual(missing.status_code, 403)
        self.assertNotIn("sql", (missing.get_json() or {}).get("error", "").lower())
        rename_missing = self.client.post(
            "/rename_chat",
            json={"id": 99999999, "title": "nope"},
        )
        self.assertEqual(rename_missing.status_code, 403)

    def test_non_admin_cannot_use_admin_apis(self):
        self._login(self.user_a, self.conv_a, role="admin")
        stats = self.client.get("/admin/stats")
        self.assertEqual(stats.status_code, 403)
        users = self.client.get("/admin/users")
        self.assertEqual(users.status_code, 403)
        deleted = self.client.post(
            "/admin/delete_user",
            json={"id": self.user_b["id"]},
        )
        self.assertEqual(deleted.status_code, 403)
        self.assertIsNotNone(get_user_by_email(self.email_b))

    def test_admin_authorization_uses_database_role(self):
        conn = connect_db()
        conn.execute(
            "UPDATE users SET role = ? WHERE id = ?",
            ("admin", self.user_a["id"]),
        )
        conn.commit()
        conn.close()
        self._login(self.user_a, self.conv_a, role="user")
        stats = self.client.get("/admin/stats")
        self.assertEqual(stats.status_code, 200)
        payload = stats.get_json()
        self.assertIsInstance(payload, dict)
        self.assertNotIn("password", str(payload).lower())

    def test_database_errors_do_not_leak_internals(self):
        self._login(self.user_a, self.conv_a)
        with patch(
            "app.rename_conversation",
            side_effect=Exception("SQL: no such table /app/chat_history.db"),
        ):
            response = self.client.post(
                "/rename_chat",
                json={"id": self.conv_a, "title": "safe"},
            )
        self.assertEqual(response.status_code, 500)
        text = response.get_data(as_text=True)
        self.assertNotIn("chat_history.db", text)
        self.assertNotIn("SQL:", text)
        self.assertNotIn("no such table", text)
