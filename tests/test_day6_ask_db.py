import sqlite3
import unittest
import uuid
from unittest.mock import patch

from database import (
    SQLITE_BUSY_TIMEOUT_SECONDS,
    connect_db,
    create_conversation,
    create_user,
    delete_conversation,
    delete_user,
    get_user_by_email,
    load_messages,
    save_message,
)
from app import app, log_ask_error


class Day6AskDbHardeningTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email_a = f"askdb-a-{suffix}@example.com"
        self.email_b = f"askdb-b-{suffix}@example.com"
        create_user(f"askdba{suffix}", self.email_a, "test-pass-123")
        create_user(f"askdbb{suffix}", self.email_b, "test-pass-123")
        self.user_a = get_user_by_email(self.email_a)
        self.user_b = get_user_by_email(self.email_b)
        self.conv_a = create_conversation(self.user_a["id"], "Alpha")
        self.conv_b = create_conversation(self.user_b["id"], "Beta")
        save_message(self.conv_b, "user", "secret-b")

    def tearDown(self):
        delete_user(self.user_a["id"])
        delete_user(self.user_b["id"])

    def _login(self, user, conv):
        with self.client.session_transaction() as sess:
            sess["user_id"] = user["id"]
            sess["role"] = "user"
            sess["conversation_id"] = conv

    def test_busy_timeout_is_bounded(self):
        self.assertEqual(SQLITE_BUSY_TIMEOUT_SECONDS, 15)
        conn = connect_db()
        try:
            row = conn.execute("PRAGMA foreign_keys").fetchone()
            self.assertEqual(row[0], 1)
        finally:
            conn.close()

    @patch("app.complete_text", return_value="ok")
    def test_stale_deleted_conversation_recovers_on_ask(self, _mock_text):
        self._login(self.user_a, self.conv_a)
        delete_conversation(self.conv_a, self.user_a["id"])
        response = self.client.post("/ask", data={"message": "hello after delete"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json().get("reply"), "ok")
        with self.client.session_transaction() as sess:
            new_id = sess.get("conversation_id")
        self.assertNotEqual(new_id, self.conv_a)
        self.assertNotEqual(new_id, self.conv_b)
        contents = [row[1] for row in load_messages(new_id)]
        self.assertIn("hello after delete", contents)
        self.assertEqual(load_messages(self.conv_b)[0][1], "secret-b")

    @patch("app.complete_text", return_value="ok")
    def test_foreign_key_failure_recovers_once(self, _mock_text):
        self._login(self.user_a, self.conv_a)
        real_save = save_message
        state = {"n": 0}

        def flaky(conversation_id, role, text):
            state["n"] += 1
            if state["n"] == 1:
                raise sqlite3.IntegrityError("FOREIGN KEY constraint failed")
            return real_save(conversation_id, role, text)

        with patch("app.save_message", side_effect=flaky):
            response = self.client.post("/ask", data={"message": "after fk"})
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(state["n"], 2)
        with self.client.session_transaction() as sess:
            new_id = sess.get("conversation_id")
        self.assertNotEqual(new_id, self.conv_b)
        self.assertIn("after fk", [row[1] for row in load_messages(new_id)])
        self.assertEqual(load_messages(self.conv_b)[0][1], "secret-b")

    @patch("app.complete_text", return_value="ok")
    def test_transient_lock_retries_once(self, _mock_text):
        self._login(self.user_a, self.conv_a)
        real_save = save_message
        state = {"n": 0}

        def flaky(conversation_id, role, text):
            state["n"] += 1
            if state["n"] == 1:
                raise sqlite3.OperationalError("database is locked")
            return real_save(conversation_id, role, text)

        with patch("app.save_message", side_effect=flaky):
            response = self.client.post("/ask", data={"message": "after lock"})
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(state["n"], 2)
        self.assertIn("after lock", [row[1] for row in load_messages(self.conv_a)])

    @patch("app.complete_text", return_value="ok")
    def test_ask_does_not_write_other_users_conversation(self, _mock_text):
        self._login(self.user_a, self.conv_b)
        response = self.client.post("/ask", data={"message": "hijack"})
        self.assertEqual(response.status_code, 200)
        b_messages = [row[1] for row in load_messages(self.conv_b)]
        self.assertNotIn("hijack", b_messages)
        self.assertIn("secret-b", b_messages)
        with self.client.session_transaction() as sess:
            self.assertNotEqual(sess.get("conversation_id"), self.conv_b)

    def test_sqlite_error_response_and_log_are_safe(self):
        self._login(self.user_a, self.conv_a)
        printed = []

        def capture(*args, **kwargs):
            printed.append(" ".join(str(a) for a in args))

        with patch(
            "app.save_message",
            side_effect=sqlite3.OperationalError("SQL: /data/chat_history.db"),
        ):
            with patch("builtins.print", side_effect=capture):
                response = self.client.post("/ask", data={"message": "hello"})
        self.assertEqual(response.status_code, 500)
        body = response.get_data(as_text=True)
        self.assertIn("Something went wrong", body)
        self.assertNotIn("/data", body)
        self.assertNotIn("chat_history.db", body)
        joined = "\n".join(printed)
        self.assertNotIn("/data", joined)
        self.assertNotIn("chat_history.db", joined)
        self.assertIn("OperationalError", joined)

    def test_log_ask_error_keeps_safe_sqlite_text(self):
        printed = []
        with patch("builtins.print", side_effect=lambda *a, **k: printed.append(" ".join(str(x) for x in a))):
            log_ask_error(sqlite3.IntegrityError("FOREIGN KEY constraint failed"))
            log_ask_error(sqlite3.OperationalError("database is locked"))
            log_ask_error(sqlite3.OperationalError("unable to open /data/chat_history.db"))
        joined = "\n".join(printed)
        self.assertIn("FOREIGN KEY constraint failed", joined)
        self.assertIn("database is locked", joined)
        self.assertNotIn("/data", joined)
        self.assertNotIn("chat_history.db", joined)


if __name__ == "__main__":
    unittest.main()
