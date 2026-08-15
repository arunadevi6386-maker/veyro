import unittest
import uuid
from unittest.mock import patch

from database import (
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
    load_messages,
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

    @patch("app.complete_text", return_value="ok")
    def test_ask_valid_session_conversation(self, _mock_text):
        user = self._make_user(self.email_a)
        conv = create_conversation(user["id"], "Owned chat")

        with self.client.session_transaction() as sess:
            sess["user_id"] = user["id"]
            sess["role"] = "user"
            sess["conversation_id"] = conv

        response = self.client.post("/ask", data={"message": "hello"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json().get("reply"), "ok")

        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get("conversation_id"), conv)

    @patch("app.complete_text", return_value="ok")
    def test_ask_missing_session_conversation_recovers(self, _mock_text):
        user = self._make_user(self.email_a)
        owned = create_conversation(user["id"], "Latest owned")

        with self.client.session_transaction() as sess:
            sess["user_id"] = user["id"]
            sess["role"] = "user"
            sess.pop("conversation_id", None)

        response = self.client.post("/ask", data={"message": "hello"})
        self.assertEqual(response.status_code, 200)

        with self.client.session_transaction() as sess:
            recovered = sess.get("conversation_id")

        self.assertEqual(recovered, owned)

    @patch("app.complete_text", return_value="ok")
    def test_ask_stale_session_conversation_recovers(self, _mock_text):
        user = self._make_user(self.email_a)
        owned = create_conversation(user["id"], "Owned chat")

        with self.client.session_transaction() as sess:
            sess["user_id"] = user["id"]
            sess["role"] = "user"
            sess["conversation_id"] = 99999999

        response = self.client.post("/ask", data={"message": "hello"})
        self.assertEqual(response.status_code, 200)

        with self.client.session_transaction() as sess:
            recovered = sess.get("conversation_id")

        self.assertEqual(recovered, owned)
        self.assertNotEqual(recovered, 99999999)

    @patch("app.complete_text", return_value="ok")
    def test_ask_foreign_session_conversation_recovers_without_access(
        self,
        _mock_text,
    ):
        user_a = self._make_user(self.email_a)
        user_b = self._make_user(self.email_b)
        conv_a = create_conversation(user_a["id"], "A chat")
        conv_b = create_conversation(user_b["id"], "B chat")

        with self.client.session_transaction() as sess:
            sess["user_id"] = user_b["id"]
            sess["role"] = "user"
            sess["conversation_id"] = conv_a

        response = self.client.post("/ask", data={"message": "hello"})
        self.assertEqual(response.status_code, 200)

        with self.client.session_transaction() as sess:
            recovered = sess.get("conversation_id")

        self.assertEqual(recovered, conv_b)
        self.assertNotEqual(recovered, conv_a)
        self.assertEqual(load_messages(conv_a), [])

        load_res = self.client.get(f"/conversation/{conv_a}")
        self.assertEqual(load_res.status_code, 403)


if __name__ == "__main__":
    unittest.main()
