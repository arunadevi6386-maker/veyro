import unittest
import uuid

from database import (
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
)
from app import app


class Day3AskAuthTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:12]
        self.email_a = f"day3a-{suffix}@example.com"
        self.email_b = f"day3b-{suffix}@example.com"
        self.user_ids = []

    def tearDown(self):
        for user_id in self.user_ids:
            try:
                delete_user(user_id)
            except Exception:
                pass

    def _make_user(self, email):
        create_user(email.split("@")[0], email, "test-pass-123")
        user = get_user_by_email(email)
        self.user_ids.append(user["id"])
        return user

    def test_ask_requires_login(self):
        response = self.client.post("/ask", data={"message": "hello"})
        self.assertEqual(response.status_code, 401)

    def test_rename_requires_login(self):
        response = self.client.post(
            "/rename_chat",
            json={"id": 1, "title": "x"},
        )
        self.assertEqual(response.status_code, 401)

    def test_user_cannot_load_another_users_conversation(self):
        user_a = self._make_user(self.email_a)
        user_b = self._make_user(self.email_b)
        conv_a = create_conversation(user_a["id"], "A chat")

        with self.client.session_transaction() as sess:
            sess["user_id"] = user_b["id"]
            sess["role"] = "user"
            sess["conversation_id"] = create_conversation(user_b["id"], "B chat")

        response = self.client.get(f"/conversation/{conv_a}")
        self.assertEqual(response.status_code, 403)

    def test_ask_rejects_foreign_session_conversation(self):
        user_a = self._make_user(self.email_a)
        user_b = self._make_user(self.email_b)
        conv_a = create_conversation(user_a["id"], "A chat")

        with self.client.session_transaction() as sess:
            sess["user_id"] = user_b["id"]
            sess["role"] = "user"
            sess["conversation_id"] = conv_a

        response = self.client.post("/ask", data={"message": "hello"})
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
