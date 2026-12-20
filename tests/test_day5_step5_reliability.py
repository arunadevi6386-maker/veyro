import io
import os
import shutil
import tempfile
import unittest
import uuid
from unittest.mock import patch

from tests.test_day4_vision import jpeg_bytes

from database import (
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
    init_db,
)
from services.ai import complete_vision
from app import app
import database as database_module


class Day5Step5HealthTests(unittest.TestCase):

    def test_health_is_ok_and_does_not_leak(self):
        client = app.test_client()
        with patch("app.complete_text") as mock_text:
            with patch("app.describe_images") as mock_vision:
                response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(body, {"status": "ok"})
        text = response.get_data(as_text=True)
        self.assertNotIn("sk-", text)
        self.assertNotIn("GOCSPX", text)
        self.assertNotIn("chat_history.db", text)
        self.assertNotIn("/data", text)
        mock_text.assert_not_called()
        mock_vision.assert_not_called()

    def test_health_unhealthy_when_db_fails(self):
        client = app.test_client()
        with patch("app.connect_db", side_effect=OSError("disk")):
            response = client.get("/health")
        self.assertEqual(response.status_code, 503)
        body = response.get_json()
        self.assertEqual(body.get("status"), "unhealthy")
        self.assertNotIn("disk", response.get_data(as_text=True))


class Day5Step5InitTests(unittest.TestCase):

    def test_init_db_keeps_existing_data_and_creates_dir(self):
        original = database_module.DATABASE
        root = tempfile.mkdtemp(prefix="immu-db-")
        db_path = os.path.join(root, "nested", "chat_history.db")
        email = f"keep-{uuid.uuid4().hex[:8]}@example.com"
        try:
            database_module.DATABASE = db_path
            init_db()
            self.assertTrue(os.path.isfile(db_path))
            create_user("keepuser", email, "test-pass-123")
            init_db()
            user = get_user_by_email(email)
            self.assertIsNotNone(user)
            self.assertEqual(user["email"], email)
        finally:
            database_module.DATABASE = original
            shutil.rmtree(root, ignore_errors=True)


class Day5Step5RecoveryTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email = f"rel-{suffix}@example.com"
        create_user(f"rel{suffix}", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conv = create_conversation(self.user["id"], "Rel chat")

    def tearDown(self):
        delete_user(self.user["id"])

    def _login(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.user["id"]
            sess["role"] = "user"
            sess["conversation_id"] = self.conv

    @patch("app.complete_text", side_effect=RuntimeError("provider down"))
    def test_ask_provider_failure_is_controlled(self, _mock_text):
        self._login()
        response = self.client.post("/ask", data={"message": "hello"})
        self.assertEqual(response.status_code, 500)
        body = response.get_json()
        text = response.get_data(as_text=True)
        self.assertIn("error", body)
        self.assertNotIn("provider down", text)
        self.assertNotIn("Traceback", text)

    @patch("app.describe_images", side_effect=RuntimeError("both vision down"))
    def test_ask_vision_both_providers_fail_safely(self, _mock_vision):
        self._login()
        data = {
            "message": "what is this",
            "image": (io.BytesIO(jpeg_bytes(20, 20)), "dot.jpg"),
        }
        response = self.client.post("/ask", data=data)
        self.assertEqual(response.status_code, 500)
        body = response.get_json()
        self.assertIn("error", body)
        self.assertNotIn("both vision down", response.get_data(as_text=True))

    def test_nvidia_timeout_still_falls_back(self):
        import requests

        with patch("services.ai.nvidia_vision", side_effect=requests.exceptions.Timeout("t")):
            with patch("services.ai.cloudflare_vision", return_value="cf-ok") as mock_cf:
                with patch("services.ai._cloudflare_text_configured", return_value=True):
                    reply = complete_vision("what", "abc", "image/jpeg")
        self.assertEqual(reply, "cf-ok")
        mock_cf.assert_called_once()

    def test_conversation_db_error_does_not_leak(self):
        self._login()
        with patch("app.load_messages", side_effect=OSError("SQL: /data/chat_history.db")):
            response = self.client.get(f"/conversation/{self.conv}")
        self.assertEqual(response.status_code, 500)
        text = response.get_data(as_text=True)
        self.assertNotIn("chat_history.db", text)
        self.assertNotIn("/data", text)
        self.assertNotIn("SQL:", text)
