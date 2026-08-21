import unittest
from unittest.mock import patch

import app as app_module

app = app_module.app


class GoogleOAuthCallbackTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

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


if __name__ == "__main__":
    unittest.main()
