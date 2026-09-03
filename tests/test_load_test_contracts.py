"""Offline contracts for the deterministic load-test boundary."""

import os
import unittest
import uuid
from io import BytesIO
from unittest.mock import patch

from PIL import Image

from app import app
from database import connect_db, create_conversation, create_user, delete_user, get_user_by_email
from services import load_test_provider
from tools.load_test import TINY_PNG


class LoadTestProviderContracts(unittest.TestCase):
    def setUp(self):
        suffix = uuid.uuid4().hex[:10]
        self.email = f"load-contract-{suffix}@example.test"
        create_user("loadcontract", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conversation = create_conversation(self.user["id"], "Load contract")
        self.client = app.test_client()
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = self.user["id"]
            session_data["role"] = "user"
            session_data["conversation_id"] = self.conversation

    def tearDown(self):
        delete_user(self.user["id"])

    def test_mock_mode_requires_both_explicit_switches(self):
        self.assertFalse(load_test_provider.enabled({}))
        self.assertFalse(load_test_provider.enabled({"VEYRO_LOAD_TEST_MODE": "1"}))
        self.assertTrue(load_test_provider.enabled({
            "VEYRO_LOAD_TEST_MODE": "true",
            "VEYRO_LOAD_TEST_ACK": "I_UNDERSTAND_MOCK_PROVIDER",
        }))

    def test_harness_attachment_fixture_is_a_valid_image(self):
        image = Image.open(BytesIO(TINY_PNG))
        image.verify()

    def test_mock_provider_exercises_real_ask_persistence_and_controlled_failures(self):
        environment = {
            "VEYRO_LOAD_TEST_MODE": "1",
            "VEYRO_LOAD_TEST_ACK": "I_UNDERSTAND_MOCK_PROVIDER",
        }
        with patch.dict(os.environ, environment, clear=False), patch("app.enforce_limit", return_value=None):
            success = self.client.post("/ask", data={"message": "normal [VEYRO_LOAD_PROVIDER_OUTCOME:success]"})
            timeout = self.client.post("/ask", data={"message": "timeout [VEYRO_LOAD_PROVIDER_OUTCOME:timeout]"})
            limited = self.client.post("/ask", data={"message": "limited [VEYRO_LOAD_PROVIDER_OUTCOME:429]"})
            unavailable = self.client.post("/ask", data={"message": "unavailable [VEYRO_LOAD_PROVIDER_OUTCOME:5xx]"})
        self.assertEqual(success.status_code, 200)
        self.assertEqual(success.get_json()["reply"], "Load-test provider response.")
        self.assertEqual(timeout.status_code, 503)
        self.assertEqual(limited.status_code, 429)
        self.assertEqual(unavailable.status_code, 503)
        conn = connect_db()
        try:
            categories = {
                row[0] for row in conn.execute(
                    "SELECT error_category FROM ai_request_events WHERE provider = 'load_test' AND error_category IS NOT NULL"
                ).fetchall()
            }
        finally:
            conn.close()
        self.assertTrue({"LOAD_TEST_TIMEOUT", "LOAD_TEST_5XX"}.issubset(categories))


if __name__ == "__main__":
    unittest.main()
