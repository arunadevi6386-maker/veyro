import unittest
import uuid
from unittest.mock import patch

import app as app_module
from database import (
    CURRENT_TERMS_VERSION,
    create_user,
    delete_user,
    get_user_by_email,
)

app = app_module.app


class GoogleOAuthCallbackTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.created_user_ids = []

    def tearDown(self):
        for user_id in self.created_user_ids:
            delete_user(user_id)

    def _create_local_user(self, *, terms=True):
        suffix = uuid.uuid4().hex[:12]
        email = f"google-existing-{suffix}@example.test"
        create_user(
            f"google{suffix}", email, "Test-password-123!",
            "2026-09-02T00:00:00+00:00" if terms else None,
            CURRENT_TERMS_VERSION if terms else None,
        )
        user = get_user_by_email(email)
        self.created_user_ids.append(user["id"])
        return user

    def _state(self, value="expected"):
        with self.client.session_transaction() as session_data:
            session_data["oauth_state"] = value

    @staticmethod
    def _token_response():
        class Response:
            status_code = 200

            @staticmethod
            def json():
                return {"id_token": "mock-id-token"}

        return Response()

    def _callback(self, identity, *, state="expected", query_suffix=""):
        self._state(state)
        with patch("app.google_oauth_configured", return_value=True), patch(
            "app.requests.post", return_value=self._token_response()
        ), patch(
            "google.oauth2.id_token.verify_oauth2_token", return_value=identity
        ), patch("google.auth.transport.requests.Request"):
            return self.client.get(
                f"/auth/google/callback?code=mock-code&state={state}{query_suffix}"
            )

    @patch("app.requests.post", side_effect=RuntimeError)
    @patch("app.google_oauth_configured", return_value=True)
    def test_token_exchange_exception_redirects_to_styled_login_error(
        self,
        _configured,
        _post,
    ):
        with self.client.session_transaction() as session_data:
            session_data["oauth_state"] = "expected"

        response = self.client.get(
            "/auth/google/callback?code=code&state=expected"
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/login?error=google_failed")

    @patch("app.google_oauth_configured", side_effect=RuntimeError)
    def test_pre_exchange_exception_redirects_to_styled_login_error(
        self,
        _configured,
    ):
        with self.client.session_transaction() as session_data:
            session_data["oauth_state"] = "expected"

        response = self.client.get(
            "/auth/google/callback?code=code&state=expected"
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/login?error=google_failed")
        with self.client.session_transaction() as session_data:
            self.assertNotIn("oauth_state", session_data)

    def test_global_callback_fallback_redirects_to_styled_login_error(self):
        with app.test_request_context("/auth/google/callback"):
            response = app_module.handle_unhandled_exception(RuntimeError())

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/login?error=google_failed")

    def test_callback_rejects_missing_or_reused_state_before_token_exchange(self):
        with patch("app.google_oauth_configured", return_value=True), patch(
            "app.requests.post"
        ) as post:
            missing = self.client.get("/auth/google/callback?code=mock-code&state=attacker")
            self.assertEqual(missing.headers["Location"], "/login?error=google_failed")
            post.assert_not_called()

        self._state("one-time")
        with patch("app.google_oauth_configured", return_value=True), patch(
            "app.requests.post", return_value=self._token_response()
        ), patch(
            "google.oauth2.id_token.verify_oauth2_token",
            return_value={"sub": "sub-once", "email": "once@example.test", "email_verified": True},
        ), patch("google.auth.transport.requests.Request"):
            first = self.client.get("/auth/google/callback?code=mock-code&state=one-time")
            second = self.client.get("/auth/google/callback?code=mock-code&state=one-time")
        self.assertEqual(first.headers["Location"], "/auth/google/consent")
        self.assertEqual(second.headers["Location"], "/login?error=google_failed")

    def test_callback_cancel_clears_state_without_contacting_google(self):
        self._state()
        with patch("app.requests.post") as post:
            response = self.client.get("/auth/google/callback?error=access_denied")
        self.assertEqual(response.headers["Location"], "/login?error=google_cancelled")
        post.assert_not_called()
        with self.client.session_transaction() as session_data:
            self.assertNotIn("oauth_state", session_data)

    def test_callback_requires_verified_email_and_subject(self):
        response = self._callback({"sub": "subject", "email": "", "email_verified": True})
        self.assertEqual(response.headers["Location"], "/login?error=google_email")
        with self.client.session_transaction() as session_data:
            self.assertNotIn("user_id", session_data)
            self.assertNotIn("pending_google", session_data)

    def test_existing_local_account_is_linked_and_gets_a_secure_session(self):
        user = self._create_local_user()
        response = self._callback({
            "sub": "google-sub-" + uuid.uuid4().hex,
            "email": user["email"], "email_verified": True, "name": "Existing Person",
        }, query_suffix="&next=https://attacker.example/")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")
        linked = get_user_by_email(user["email"])
        self.assertTrue(linked["google_sub"])
        with self.client.session_transaction() as session_data:
            self.assertEqual(session_data["user_id"], user["id"])
            self.assertIn("session_version", session_data)
            self.assertIn("authenticated_at", session_data)
            self.assertNotIn("oauth_state", session_data)

    def test_new_google_identity_requires_consent_then_creates_only_one_account(self):
        suffix = uuid.uuid4().hex[:12]
        identity = {
            "sub": f"google-new-{suffix}", "email": f"google-new-{suffix}@example.test",
            "email_verified": True, "name": "New Person",
        }
        pending = self._callback(identity)
        self.assertEqual(pending.headers["Location"], "/auth/google/consent")
        self.assertIsNone(get_user_by_email(identity["email"]))

        accepted = self.client.post("/auth/google/consent", data={"terms_consent": "true"})
        self.assertEqual(accepted.headers["Location"], "/")
        user = get_user_by_email(identity["email"])
        self.created_user_ids.append(user["id"])
        self.assertEqual(user["google_sub"], identity["sub"])

        repeated = self._callback(identity)
        self.assertEqual(repeated.headers["Location"], "/")
        self.assertEqual(get_user_by_email(identity["email"])["id"], user["id"])


if __name__ == "__main__":
    unittest.main()
