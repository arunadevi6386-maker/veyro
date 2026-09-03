import io
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from database import (
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
    load_messages,
    save_message,
)
from app import app


ROOT = Path(__file__).resolve().parents[1]


class Day6Block1PrivacyTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def test_privacy_page_is_public_and_is_a_product_disclosure(self):
        response = self.client.get("/privacy")
        self.assertEqual(response.status_code, 200)
        text = response.get_data(as_text=True).lower()
        self.assertIn("privacy", text)
        self.assertIn("session cookie", text)
        self.assertIn("not legal advice", text)
        self.assertNotIn("gdpr compliant", text)
        self.assertNotIn("ccpa", text)
        self.assertNotIn("sk-", text)
        self.assertNotIn("nvapi-", text)
        self.assertNotIn("gocspx", text)

    def test_login_and_register_link_to_privacy(self):
        login = self.client.get("/login").get_data(as_text=True)
        register = self.client.get("/register").get_data(as_text=True)
        self.assertIn('href="/privacy?from=login"', login)
        self.assertIn('href="/privacy?from=register"', register)

    def test_settings_legal_pages_render_chat_back_links_without_javascript(self):
        for route in ("/privacy", "/terms", "/acceptable-use"):
            page = self.client.get(f"{route}?from=settings").get_data(as_text=True)
            self.assertIn('data-legal-source="settings"', page)
            self.assertIn('data-legal-back href="/"', page)
            self.assertIn('>Back to chat</a>', page)
            self.assertIn('legal.js?v=legal-back-v3', page)

    def test_chat_ui_exposes_logout_and_privacy(self):
        suffix = uuid.uuid4().hex[:10]
        email = f"ui-{suffix}@example.com"
        create_user(f"ui{suffix}", email, "test-pass-123")
        user = get_user_by_email(email)
        try:
            with self.client.session_transaction() as sess:
                sess["user_id"] = user["id"]
                sess["role"] = "user"
            page = self.client.get("/").get_data(as_text=True)
            self.assertIn('href="/logout"', page)
            self.assertIn('href="/privacy?from=settings"', page)
        finally:
            delete_user(user["id"])

    def test_frontend_scripts_do_not_embed_provider_secrets(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        self.assertNotIn("nvapi-", script)
        self.assertNotIn("sk-or-", script)
        self.assertNotIn("GOCSPX-", script)
        self.assertNotIn("Bearer ", script)


class Day6Block1AuthSessionTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email = f"auth-{suffix}@example.com"
        self.password = "test-pass-123"
        create_user(f"auth{suffix}", self.email, self.password)
        self.user = get_user_by_email(self.email)

    def tearDown(self):
        delete_user(self.user["id"])

    def test_signup_then_login_logout_clears_session(self):
        suffix = uuid.uuid4().hex[:10]
        email = f"signup-{suffix}@example.com"
        created = self.client.post(
            "/register",
            data={
                "username": f"su{suffix}",
                "email": email,
                "password": "test-pass-123",
                "terms_consent": "true",
            },
        )
        self.assertEqual(created.status_code, 200)
        self.assertTrue(created.get_json().get("success"))

        logged_in = self.client.post(
            "/login",
            data={"email": email, "password": "test-pass-123"},
        )
        self.assertEqual(logged_in.status_code, 200)
        self.assertTrue(logged_in.get_json().get("success"))
        with self.client.session_transaction() as sess:
            self.assertIn("user_id", sess)

        self.client.get("/logout")
        with self.client.session_transaction() as sess:
            self.assertNotIn("user_id", sess)
            self.assertNotIn("conversation_id", sess)

        blocked = self.client.post("/ask", data={"message": "hello"})
        self.assertEqual(blocked.status_code, 401)
        new_user = get_user_by_email(email)
        if new_user:
            delete_user(new_user["id"])

    def test_invalid_login_does_not_create_session(self):
        response = self.client.post(
            "/login",
            data={"email": self.email, "password": "wrong-password"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json().get("success"))
        with self.client.session_transaction() as sess:
            self.assertNotIn("user_id", sess)

    def test_stale_session_without_user_is_unauthorized(self):
        with self.client.session_transaction() as sess:
            sess.clear()
        response = self.client.get("/conversations")
        self.assertEqual(response.status_code, 401)


class Day6Block1DeletionTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email_a = f"del-a-{suffix}@example.com"
        self.email_b = f"del-b-{suffix}@example.com"
        create_user(f"dela{suffix}", self.email_a, "test-pass-123")
        create_user(f"delb{suffix}", self.email_b, "test-pass-123")
        self.user_a = get_user_by_email(self.email_a)
        self.user_b = get_user_by_email(self.email_b)
        self.conv_a = create_conversation(self.user_a["id"], "Keep me")
        self.conv_b = create_conversation(self.user_b["id"], "Secret B")
        save_message(self.conv_a, "user", "private-a")
        save_message(self.conv_b, "user", "private-b")

    def tearDown(self):
        delete_user(self.user_a["id"])
        delete_user(self.user_b["id"])

    def _login(self, user, conv):
        with self.client.session_transaction() as sess:
            sess["user_id"] = user["id"]
            sess["role"] = "user"
            sess["conversation_id"] = conv

    def test_user_can_delete_own_chat(self):
        self._login(self.user_a, self.conv_a)
        extra = create_conversation(self.user_a["id"], "Extra")
        save_message(extra, "user", "extra-msg")
        response = self.client.post("/delete_chat", json={"id": extra})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json().get("success"))
        listed = [row["id"] for row in self.client.get("/conversations").get_json()]
        self.assertNotIn(extra, listed)
        self.assertIn(self.conv_a, listed)
        self.assertEqual(load_messages(extra), [])

    def test_user_cannot_delete_other_users_chat(self):
        self._login(self.user_a, self.conv_a)
        response = self.client.post("/delete_chat", json={"id": self.conv_b})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(load_messages(self.conv_b)[0][1], "private-b")

    def test_guessed_id_and_malformed_delete_are_safe(self):
        self._login(self.user_a, self.conv_a)
        missing = self.client.post("/delete_chat", json={"id": 99999999})
        self.assertEqual(missing.status_code, 403)
        bad = self.client.post(
            "/delete_chat",
            data="not-json",
            content_type="application/json",
        )
        self.assertEqual(bad.status_code, 400)
        unauth = app.test_client().post("/delete_chat", json={"id": self.conv_a})
        self.assertEqual(unauth.status_code, 401)

    def test_deleting_active_chat_moves_session(self):
        self._login(self.user_a, self.conv_a)
        other = create_conversation(self.user_a["id"], "Other")
        response = self.client.post("/delete_chat", json={"id": self.conv_a})
        self.assertEqual(response.status_code, 200)
        with self.client.session_transaction() as sess:
            self.assertNotEqual(sess.get("conversation_id"), self.conv_a)
            self.assertEqual(sess.get("conversation_id"), other)

    def test_non_admin_cannot_delete_accounts(self):
        self._login(self.user_a, self.conv_a)
        response = self.client.post(
            "/admin/delete_user",
            json={"id": self.user_b["id"]},
        )
        self.assertEqual(response.status_code, 403)
        self.assertIsNotNone(get_user_by_email(self.email_b))


class Day6Block1QaMatrixTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email = f"qa-{suffix}@example.com"
        create_user(f"qa{suffix}", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conv = create_conversation(self.user["id"], "QA chat")

    def tearDown(self):
        delete_user(self.user["id"])

    def _login(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.user["id"]
            sess["role"] = "user"
            sess["conversation_id"] = self.conv

    @patch("app.complete_text", return_value="ok")
    def test_chat_new_rename_and_refresh_persistence(self, _mock_text):
        self._login()
        asked = self.client.post("/ask", data={"message": "hello there"})
        self.assertEqual(asked.status_code, 200)
        renamed = self.client.post(
            "/rename_chat",
            json={"id": self.conv, "title": "Renamed QA"},
        )
        self.assertEqual(renamed.status_code, 200)
        loaded = self.client.get(f"/conversation/{self.conv}")
        contents = [row.get("content") for row in loaded.get_json()]
        self.assertIn("hello there", contents)
        new_chat = self.client.post("/new_chat")
        self.assertEqual(new_chat.status_code, 200)
        listed = self.client.get("/conversations").get_json()
        titles = [row["title"] for row in listed]
        self.assertIn("Renamed QA", titles)

    def test_empty_and_oversized_and_invalid_conversation(self):
        self._login()
        empty = self.client.post("/ask", data={"message": ""})
        self.assertEqual(empty.status_code, 400)
        huge = self.client.post("/ask", data={"message": "x" * 8001})
        self.assertEqual(huge.status_code, 400)
        missing = self.client.get("/conversation/99999999")
        self.assertEqual(missing.status_code, 403)

    @patch("app.describe_images", return_value=[{
        "positions": (0,), "display_name": "dot.jpg", "text": "vision-ok",
    }])
    def test_image_only_and_caption(self, _mock_vision):
        from tests.test_day4_vision import jpeg_bytes

        self._login()
        image_only = self.client.post(
            "/ask",
            data={"image": (io.BytesIO(jpeg_bytes(20, 20)), "dot.jpg")},
        )
        self.assertEqual(image_only.status_code, 200)
        self.assertEqual(image_only.get_json().get("reply"), "vision-ok")
        captioned = self.client.post(
            "/ask",
            data={
                "message": "what is this",
                "image": (io.BytesIO(jpeg_bytes(20, 20)), "dot.jpg"),
            },
        )
        self.assertEqual(captioned.status_code, 200)

    def test_health_ok(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
