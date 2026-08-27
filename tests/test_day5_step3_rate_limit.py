import unittest
import uuid
from unittest.mock import patch

from database import (
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
    hit_rate_limit,
    init_db,
)
from services import rate_limit
from app import app


class Day5Step3HelperTests(unittest.TestCase):

    def setUp(self):
        init_db()
        self.bucket = f"test-{uuid.uuid4().hex}"

    def test_allows_until_limit_then_blocks(self):
        self.assertTrue(hit_rate_limit(self.bucket, 2, 60, now=1000))
        self.assertTrue(hit_rate_limit(self.bucket, 2, 60, now=1000))
        self.assertFalse(hit_rate_limit(self.bucket, 2, 60, now=1000))

    def test_limit_resets_after_window(self):
        self.assertTrue(hit_rate_limit(self.bucket, 1, 60, now=1000))
        self.assertFalse(hit_rate_limit(self.bucket, 1, 60, now=1059))
        self.assertTrue(hit_rate_limit(self.bucket, 1, 60, now=1060))

    def test_buckets_are_isolated(self):
        other = f"test-{uuid.uuid4().hex}"
        self.assertTrue(hit_rate_limit(self.bucket, 1, 60, now=2000))
        self.assertFalse(hit_rate_limit(self.bucket, 1, 60, now=2000))
        self.assertTrue(hit_rate_limit(other, 1, 60, now=2000))


class Day5Step3RouteTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email_a = f"rl-a-{suffix}@example.com"
        self.email_b = f"rl-b-{suffix}@example.com"
        create_user(f"rla{suffix}", self.email_a, "test-pass-123")
        create_user(f"rlb{suffix}", self.email_b, "test-pass-123")
        self.user_a = get_user_by_email(self.email_a)
        self.user_b = get_user_by_email(self.email_b)
        self.conv_a = create_conversation(self.user_a["id"], "A")
        self.conv_b = create_conversation(self.user_b["id"], "B")
        self._limits = dict(rate_limit.LIMITS)

    def tearDown(self):
        rate_limit.LIMITS.clear()
        rate_limit.LIMITS.update(self._limits)
        delete_user(self.user_a["id"])
        delete_user(self.user_b["id"])

    def _login(self, user, conv):
        with self.client.session_transaction() as sess:
            sess["user_id"] = user["id"]
            sess["role"] = "user"
            sess["conversation_id"] = conv

    @patch("app.complete_text", return_value="ok")
    def test_normal_ask_allowed_then_rate_limited(self, _mock_text):
        rate_limit.LIMITS["ask_user"] = (2, 60)
        self._login(self.user_a, self.conv_a)
        first = self.client.post("/ask", data={"message": "one"})
        second = self.client.post("/ask", data={"message": "two"})
        third = self.client.post("/ask", data={"message": "three"})
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(third.status_code, 429)
        self.assertIn("error", third.get_json())

    @patch("app.complete_text", return_value="ok")
    def test_users_are_isolated(self, _mock_text):
        rate_limit.LIMITS["ask_user"] = (1, 60)
        self._login(self.user_a, self.conv_a)
        self.assertEqual(
            self.client.post("/ask", data={"message": "a1"}).status_code,
            200,
        )
        self.assertEqual(
            self.client.post("/ask", data={"message": "a2"}).status_code,
            429,
        )
        self._login(self.user_b, self.conv_b)
        self.assertEqual(
            self.client.post("/ask", data={"message": "b1"}).status_code,
            200,
        )

    @patch("app.complete_text", return_value="ok")
    def test_rate_limit_does_not_block_conversations(self, _mock_text):
        rate_limit.LIMITS["ask_user"] = (1, 60)
        self._login(self.user_a, self.conv_a)
        self.assertEqual(
            self.client.post("/ask", data={"message": "a1"}).status_code,
            200,
        )
        self.assertEqual(
            self.client.post("/ask", data={"message": "a2"}).status_code,
            429,
        )
        listed = self.client.get("/conversations")
        self.assertEqual(listed.status_code, 200)
        self.assertIsInstance(listed.get_json(), list)

    def test_login_and_register_are_rate_limited(self):
        rate_limit.LIMITS["login_ip"] = (2, 600)
        rate_limit.LIMITS["login_email"] = (100, 600)
        rate_limit.LIMITS["register_ip"] = (2, 3600)
        headers = {"X-Forwarded-For": f"203.0.113.{uuid.uuid4().int % 200 + 20}"}

        self.assertEqual(
            self.client.post(
                "/login",
                data={"email": self.email_a, "password": "wrong"},
                headers=headers,
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                "/login",
                data={"email": self.email_a, "password": "wrong"},
                headers=headers,
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                "/login",
                data={"email": self.email_a, "password": "wrong"},
                headers=headers,
            ).status_code,
            429,
        )

        suffix = uuid.uuid4().hex[:8]
        first_reg = self.client.post(
            "/register",
            data={
                "username": f"n{suffix}",
                "email": f"n{suffix}@example.com",
                "password": "abcdef",
                "terms_consent": "true",
            },
            headers=headers,
        )
        second_reg = self.client.post(
            "/register",
            data={
                "username": f"m{suffix}",
                "email": f"m{suffix}@example.com",
                "password": "abcdef",
                "terms_consent": "true",
            },
            headers=headers,
        )
        third_reg = self.client.post(
            "/register",
            data={
                "username": f"o{suffix}",
                "email": f"o{suffix}@example.com",
                "password": "abcdef",
                "terms_consent": "true",
            },
            headers=headers,
        )
        self.assertEqual(first_reg.status_code, 200)
        self.assertEqual(second_reg.status_code, 200)
        self.assertEqual(third_reg.status_code, 429)
        for created in (f"n{suffix}@example.com", f"m{suffix}@example.com"):
            user = get_user_by_email(created)
            if user:
                delete_user(user["id"])
