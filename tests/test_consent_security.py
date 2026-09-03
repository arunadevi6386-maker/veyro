import os
import shutil
import sqlite3
import tempfile
import unittest
import uuid
from unittest.mock import Mock, patch

import database as database_module
from app import app
from database import (
    CURRENT_TERMS_VERSION,
    create_user,
    delete_user,
    get_user_by_email,
    init_db,
)


class ConsentSecurityTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def test_registration_requires_explicit_consent_and_records_audit(self):
        suffix = uuid.uuid4().hex[:10]
        email = f"consent-{suffix}@example.com"
        payload = {
            "username": f"consent{suffix}",
            "email": email,
            "password": "test-pass-123",
        }
        rejected = self.client.post("/register", data=payload)
        self.assertEqual(rejected.status_code, 400)
        self.assertIsNone(get_user_by_email(email))

        accepted = self.client.post(
            "/register",
            data={**payload, "terms_consent": "true"},
        )
        self.assertEqual(accepted.status_code, 200)
        user = get_user_by_email(email)
        try:
            self.assertEqual(user["terms_version"], CURRENT_TERMS_VERSION)
            self.assertTrue(user["terms_accepted_at"].endswith("+00:00"))
        finally:
            delete_user(user["id"])

    def test_false_consent_is_rejected(self):
        suffix = uuid.uuid4().hex[:10]
        email = f"false-{suffix}@example.com"
        response = self.client.post(
            "/register",
            data={
                "username": f"false{suffix}",
                "email": email,
                "password": "test-pass-123",
                "terms_consent": "false",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Terms", response.get_json()["error"])
        self.assertIsNone(get_user_by_email(email))

    def test_consent_migration_preserves_existing_data(self):
        original = database_module.DATABASE
        root = tempfile.mkdtemp(prefix="veyro-consent-")
        path = os.path.join(root, "legacy.db")
        try:
            database_module.DATABASE = path
            conn = sqlite3.connect(path)
            conn.executescript(
                """
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    role TEXT DEFAULT 'user',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                INSERT INTO users(username, email, password)
                VALUES ('legacy', 'legacy@example.com', 'hash');
                CREATE TABLE conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                INSERT INTO conversations(title) VALUES ('legacy chat');
                CREATE TABLE chats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    message TEXT NOT NULL
                );
                INSERT INTO chats(conversation_id, role, message)
                VALUES (1, 'user', 'legacy message');
                """
            )
            conn.commit()
            conn.close()

            init_db()
            conn = database_module.connect_db()
            columns = {
                row[1] for row in conn.execute("PRAGMA table_info(users)")
            }
            self.assertIn("terms_accepted_at", columns)
            self.assertIn("terms_version", columns)
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM users").fetchone()[0], 1
            )
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0],
                1,
            )
            self.assertEqual(
                conn.execute("SELECT message FROM chats").fetchone()[0],
                "legacy message",
            )
            conn.close()
        finally:
            database_module.DATABASE = original
            shutil.rmtree(root, ignore_errors=True)

    @patch("google.auth.transport.requests.Request")
    @patch("google.oauth2.id_token.verify_oauth2_token")
    @patch("app.requests.post")
    def test_google_callback_requires_consent_before_session_or_user(
        self,
        mock_post,
        mock_verify,
        _mock_request,
    ):
        suffix = uuid.uuid4().hex[:10]
        email = f"google-{suffix}@example.com"
        mock_post.return_value = Mock(status_code=200, json=lambda: {"id_token": "jwt"})
        mock_verify.return_value = {
            "sub": f"google-sub-{suffix}",
            "email": email,
            "email_verified": True,
            "name": "Google Person",
        }
        with patch("app.google_oauth_configured", return_value=True):
            with self.client.session_transaction() as session_data:
                session_data["oauth_state"] = "expected"
            response = self.client.get(
                "/auth/google/callback?code=code&state=expected"
            )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/auth/google/consent")
        self.assertIsNone(get_user_by_email(email))
        with self.client.session_transaction() as session_data:
            self.assertNotIn("user_id", session_data)
            self.assertIn("pending_google", session_data)

        accepted = self.client.post(
            "/auth/google/consent",
            data={"terms_consent": "true"},
        )
        self.assertEqual(accepted.status_code, 302)
        user = get_user_by_email(email)
        try:
            self.assertEqual(user["terms_version"], CURRENT_TERMS_VERSION)
            with self.client.session_transaction() as session_data:
                self.assertEqual(session_data["user_id"], user["id"])
                self.assertNotIn("pending_google", session_data)
        finally:
            delete_user(user["id"])

    def test_legal_routes_and_policy_links_are_public(self):
        for route in ("/privacy", "/terms", "/acceptable-use"):
            response = self.client.get(route)
            self.assertEqual(response.status_code, 200)
        login = self.client.get("/login").get_data(as_text=True)
        self.assertIn('href="/acceptable-use?from=login"', login)


if __name__ == "__main__":
    unittest.main()
