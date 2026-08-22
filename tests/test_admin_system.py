import os
import shutil
import sqlite3
import tempfile
import time
import unittest
import uuid
from unittest.mock import patch

import database as database_module
from app import app
from database import (
    CURRENT_TERMS_VERSION,
    connect_db,
    create_conversation,
    create_user,
    get_user_by_email,
    init_db,
    save_message,
)
from services.admin_repository import (
    ADMIN_PERMISSIONS,
    append_audit_event,
    get_user_permissions,
    migrate_admin_schema,
    record_auth_event,
    record_ai_event,
)


class AdminSystemTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_database = database_module.DATABASE
        cls.temp_root = tempfile.mkdtemp(prefix="veyro-admin-tests-")
        database_module.DATABASE = os.path.join(cls.temp_root, "admin.db")
        init_db()
        cls.users = {}
        for role in ("superadmin", "admin", "moderator", "support", "user"):
            email = f"{role}@example.test"
            create_user(
                role,
                email,
                "Valid-test-password-123!",
                "2026-08-22T00:00:00+00:00",
                CURRENT_TERMS_VERSION,
            )
            cls.users[role] = get_user_by_email(email)
        conn = connect_db()
        try:
            for role in ("superadmin", "admin", "moderator", "support"):
                conn.execute("UPDATE users SET role = ? WHERE id = ?", (role, cls.users[role]["id"]))
            conn.commit()
        finally:
            conn.close()
        migrate_admin_schema()
        cls.conversation_id = create_conversation(cls.users["user"]["id"], "Report test")
        save_message(cls.conversation_id, "user", "Please verify this answer")
        cls.assistant_message_id = save_message(cls.conversation_id, "assistant", "A referenced answer")
        app.config.update(TESTING=True)

    @classmethod
    def tearDownClass(cls):
        database_module.DATABASE = cls.original_database
        shutil.rmtree(cls.temp_root, ignore_errors=True)

    def setUp(self):
        self.client = app.test_client()

    def login(self, role, *, recent=True):
        user = self.users[role]
        conn = connect_db()
        version = conn.execute("SELECT session_version FROM users WHERE id = ?", (user["id"],)).fetchone()[0]
        conn.close()
        token = "csrf-test-token-0123456789-abcdefghij"
        with self.client.session_transaction() as session:
            session["user_id"] = user["id"]
            session["role"] = role
            session["conversation_id"] = self.conversation_id
            session["session_version"] = version
            session["authenticated_at"] = int(time.time())
            session["reauthenticated_at"] = int(time.time()) if recent else 0
            session["admin_csrf_token"] = token
        return token

    def test_schema_and_rbac_seed_are_idempotent(self):
        migrate_admin_schema()
        migrate_admin_schema()
        conn = connect_db()
        try:
            version = conn.execute("SELECT schema_version FROM admin_schema_meta WHERE id = 1").fetchone()[0]
            roles = conn.execute("SELECT COUNT(*) FROM admin_roles").fetchone()[0]
            settings = conn.execute("SELECT COUNT(*) FROM admin_settings").fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(version, 1)
        self.assertEqual(roles, 4)
        self.assertGreaterEqual(settings, 7)

    def test_role_permission_matrix_is_deny_by_default(self):
        super_permissions = set(get_user_permissions(self.users["superadmin"]["id"]))
        admin_permissions = set(get_user_permissions(self.users["admin"]["id"]))
        moderator_permissions = set(get_user_permissions(self.users["moderator"]["id"]))
        support_permissions = set(get_user_permissions(self.users["support"]["id"]))
        self.assertEqual(super_permissions, set(ADMIN_PERMISSIONS))
        self.assertNotIn("users.delete", admin_permissions)
        self.assertNotIn("roles.manage", admin_permissions)
        self.assertIn("reports.manage", moderator_permissions)
        self.assertNotIn("settings.manage", moderator_permissions)
        self.assertIn("users.view", support_permissions)
        self.assertNotIn("users.manage_status", support_permissions)
        self.assertEqual(get_user_permissions(self.users["user"]["id"]), [])

    def test_admin_api_response_is_safe_and_structured(self):
        self.login("superadmin")
        response = self.client.get("/admin/api/v1/session")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(set(("ok", "data", "error", "request_id")) - set(payload), set())
        serialized = str(payload).lower()
        self.assertNotIn("password", serialized)
        self.assertNotIn("api_key", serialized)
        self.assertGreaterEqual(len(payload["data"]["csrf_token"]), 32)

    def test_permission_checks_use_database_role_not_session_role(self):
        token = self.login("support")
        with self.client.session_transaction() as session:
            session["role"] = "superadmin"
        self.assertEqual(self.client.get("/admin/api/v1/users").status_code, 200)
        denied = self.client.patch(
            f"/admin/api/v1/users/{self.users['user']['id']}/status",
            json={"status": "suspended"},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(denied.status_code, 403)

    def test_state_changes_require_csrf(self):
        self.login("superadmin")
        response = self.client.patch(
            f"/admin/api/v1/users/{self.users['user']['id']}/status",
            json={"status": "suspended"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn("CSRF", response.get_json()["error"])

    def test_user_search_pagination_and_date_filters_are_server_side(self):
        self.login("superadmin")
        response = self.client.get(
            "/admin/api/v1/users?q=support%40example.test&role=support&page=1&page_size=1"
            "&date_from=2020-01-01&date_to=2030-12-31&sort=email&direction=asc"
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["pagination"]["page_size"], 1)
        self.assertEqual(payload["pagination"]["total"], 1)
        self.assertEqual(payload["data"][0]["effective_role"], "support")
        self.assertNotIn("password", str(payload).lower())

    def test_status_change_revokes_sessions_and_is_audited(self):
        token = self.login("superadmin")
        target = self.users["user"]["id"]
        conn = connect_db()
        before = conn.execute("SELECT session_version FROM users WHERE id = ?", (target,)).fetchone()[0]
        conn.close()
        response = self.client.patch(
            f"/admin/api/v1/users/{target}/status",
            json={"status": "suspended"},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(response.status_code, 200)
        conn = connect_db()
        after = conn.execute("SELECT status, session_version FROM users WHERE id = ?", (target,)).fetchone()
        audit = conn.execute(
            "SELECT action FROM admin_audit_events WHERE target_id = ? ORDER BY id DESC LIMIT 1",
            (str(target),),
        ).fetchone()
        conn.close()
        self.assertEqual(after[0], "suspended")
        self.assertGreater(after[1], before)
        self.assertEqual(audit[0], "user.status_changed")
        self.client.patch(
            f"/admin/api/v1/users/{target}/status",
            json={"status": "active"},
            headers={"X-CSRF-Token": token},
        )

    def test_self_suspension_is_blocked(self):
        token = self.login("superadmin")
        response = self.client.patch(
            f"/admin/api/v1/users/{self.users['superadmin']['id']}/status",
            json={"status": "suspended"},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("own account", response.get_json()["error"])

    def test_role_change_requires_recent_authentication(self):
        token = self.login("superadmin", recent=False)
        target = self.users["support"]["id"]
        denied = self.client.patch(
            f"/admin/api/v1/users/{target}/role",
            json={"role": "moderator"},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(denied.status_code, 401)
        allowed = self.client.patch(
            f"/admin/api/v1/users/{target}/role",
            json={"role": "moderator", "reauth_password": "Valid-test-password-123!"},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(allowed.status_code, 200)
        # Restore the fixture role with the now-recent session.
        self.client.patch(
            f"/admin/api/v1/users/{target}/role",
            json={"role": "support"},
            headers={"X-CSRF-Token": token},
        )

    def test_session_revocation_invalidates_existing_session_version(self):
        token = self.login("superadmin")
        target = self.users["admin"]["id"]
        response = self.client.post(
            f"/admin/api/v1/users/{target}/sessions/revoke",
            json={},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(response.status_code, 200)
        conn = connect_db()
        version = conn.execute("SELECT session_version FROM users WHERE id = ?", (target,)).fetchone()[0]
        conn.close()
        self.assertGreater(version, 1)

    def test_audit_and_authentication_events_are_immutable(self):
        append_audit_event(self.users["superadmin"]["id"], "test.event", "test", "1", "success", "test-request")
        record_auth_event(self.users["superadmin"]["id"], "login_local", "success", "auth-test-request")
        conn = connect_db()
        try:
            audit_id = conn.execute("SELECT MAX(id) FROM admin_audit_events").fetchone()[0]
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE admin_audit_events SET result = 'failure' WHERE id = ?", (audit_id,))
            conn.rollback()
            auth_id = conn.execute("SELECT MAX(id) FROM auth_security_events").fetchone()[0]
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM auth_security_events WHERE id = ?", (auth_id,))
            conn.rollback()
            security_audit = conn.execute(
                "SELECT action FROM admin_audit_events WHERE request_id = 'auth-test-request'"
            ).fetchone()
            self.assertEqual(security_audit[0], "security.login_local")
        finally:
            conn.close()

    def test_typed_settings_validate_and_public_announcement_is_escaped(self):
        token = self.login("superadmin")
        too_long = self.client.patch(
            "/admin/api/v1/settings/announcement_text",
            json={"value": "x" * 241},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(too_long.status_code, 400)
        saved = self.client.patch(
            "/admin/api/v1/settings/announcement_text",
            json={"value": "<b>Maintenance notice</b>"},
            headers={"X-CSRF-Token": token},
        )
        enabled = self.client.patch(
            "/admin/api/v1/settings/announcement_enabled",
            json={"value": True},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(saved.status_code, 200)
        self.assertEqual(enabled.status_code, 200)
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("&lt;b&gt;Maintenance notice&lt;/b&gt;", page)
        self.assertNotIn("<b>Maintenance notice</b>", page)

    def test_user_can_report_owned_assistant_response_without_content_duplication(self):
        self.login("user")
        response = self.client.post(
            "/report_response",
            json={
                "conversation_id": self.conversation_id,
                "assistant_message_id": self.assistant_message_id,
                "category": "incorrect",
                "note": "Please review",
            },
        )
        self.assertEqual(response.status_code, 201)
        conn = connect_db()
        row = conn.execute(
            "SELECT conversation_id, assistant_message_id, user_note FROM content_reports WHERE reporter_user_id = ?",
            (self.users["user"]["id"],),
        ).fetchone()
        conn.close()
        self.assertEqual(row[:2], (self.conversation_id, self.assistant_message_id))
        self.assertEqual(row[2], "Please review")

    def test_report_content_has_separate_elevated_permission_and_audit(self):
        self.test_user_can_report_owned_assistant_response_without_content_duplication()
        self.login("support")
        listing = self.client.get("/admin/api/v1/reports")
        report_id = listing.get_json()["data"][0]["id"]
        self.assertEqual(self.client.get(f"/admin/api/v1/reports/{report_id}/content").status_code, 403)
        self.login("superadmin")
        content = self.client.get(f"/admin/api/v1/reports/{report_id}/content")
        self.assertEqual(content.status_code, 200)
        self.assertEqual(content.get_json()["data"]["assistant_content"], "A referenced answer")

    def test_csv_exports_neutralize_spreadsheet_formulas(self):
        email = "formula-export@example.test"
        if not get_user_by_email(email):
            create_user("=SUM(A1:A2)", email, "Valid-test-password-123!")
        self.login("superadmin")
        response = self.client.get("/admin/api/v1/exports/users?q=formula-export")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "text/csv")
        body = response.get_data(as_text=True)
        self.assertIn("'=SUM(A1:A2)", body)
        self.assertNotIn("password", body.lower())

    def test_configured_admin_email_is_idempotently_promoted(self):
        target = self.users["user"]
        try:
            with patch.dict(os.environ, {"ADMIN_EMAIL": target["email"]}, clear=False):
                migrate_admin_schema()
                migrate_admin_schema()
            self.assertIn("roles.manage", get_user_permissions(target["id"]))
            conn = connect_db()
            role = conn.execute("SELECT role FROM users WHERE id = ?", (target["id"],)).fetchone()[0]
            mappings = conn.execute("SELECT COUNT(*) FROM admin_user_roles WHERE user_id = ?", (target["id"],)).fetchone()[0]
            conn.close()
            self.assertEqual(role, "superadmin")
            self.assertEqual(mappings, 1)
        finally:
            conn = connect_db()
            conn.execute("DELETE FROM admin_user_roles WHERE user_id = ?", (target["id"],))
            conn.execute("UPDATE users SET role = 'user' WHERE id = ?", (target["id"],))
            conn.commit()
            conn.close()

    def test_health_and_ai_metrics_never_expose_secret_values(self):
        self.login("superadmin")
        health = self.client.get("/admin/api/v1/health")
        usage = self.client.get("/admin/api/v1/ai-usage?period=7d")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(usage.status_code, 200)
        serialized = (health.get_data(as_text=True) + usage.get_data(as_text=True)).lower()
        self.assertNotIn("authorization", serialized)
        self.assertNotIn("bearer ", serialized)
        self.assertNotIn("prompt", serialized)
        self.assertNotIn("response_text", serialized)

    def test_unauthenticated_admin_apis_are_401(self):
        for path in (
            "/admin/api/v1/session", "/admin/api/v1/overview", "/admin/api/v1/users",
            "/admin/api/v1/roles", "/admin/api/v1/reports", "/admin/api/v1/ai-usage",
            "/admin/api/v1/attachments", "/admin/api/v1/legal", "/admin/api/v1/audit",
            "/admin/api/v1/health", "/admin/api/v1/settings",
        ):
            with self.subTest(path=path):
                response = app.test_client().get(path)
                self.assertEqual(response.status_code, 401)
                self.assertFalse(response.get_json()["ok"])

    def test_read_endpoint_permissions_match_each_role(self):
        endpoints = {
            "/admin/api/v1/overview": "dashboard.view",
            "/admin/api/v1/users": "users.view",
            "/admin/api/v1/roles": "roles.view",
            "/admin/api/v1/feedback": "feedback.view",
            "/admin/api/v1/reports": "reports.view",
            "/admin/api/v1/ai-usage": "ai_metrics.view",
            "/admin/api/v1/attachments": "attachments.view_metadata",
            "/admin/api/v1/legal": "consent.view",
            "/admin/api/v1/audit": "audit.view",
            "/admin/api/v1/health": "health.view",
            "/admin/api/v1/settings": "settings.view",
        }
        for role in ("superadmin", "admin", "moderator", "support", "user"):
            self.login(role)
            granted = set(get_user_permissions(self.users[role]["id"]))
            for path, permission in endpoints.items():
                with self.subTest(role=role, path=path):
                    response = self.client.get(path)
                    self.assertEqual(response.status_code, 200 if permission in granted else 403)

    def test_sql_like_filters_and_unknown_sort_fields_are_harmless(self):
        self.login("superadmin")
        response = self.client.get(
            "/admin/api/v1/users?q=%27%20OR%201%3D1--&sort=password&direction=sideways&page_size=9999"
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertLessEqual(payload["pagination"]["page_size"], 100)
        self.assertNotIn("password", str(payload).lower())

    def test_last_superadmin_and_self_demotion_are_blocked(self):
        token = self.login("superadmin")
        response = self.client.patch(
            f"/admin/api/v1/users/{self.users['superadmin']['id']}/role",
            json={"role": "moderator"},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("superadmin", response.get_json()["error"].lower())

    def test_permanent_delete_requires_confirmation_and_retains_audit(self):
        suffix = uuid.uuid4().hex[:8]
        email = f"delete-{suffix}@example.test"
        create_user(f"delete{suffix}", email, "Valid-test-password-123!")
        target = get_user_by_email(email)
        conversation = create_conversation(target["id"], "Delete transaction")
        save_message(conversation, "user", "Owned content")
        token = self.login("superadmin")
        denied = self.client.post(
            f"/admin/api/v1/users/{target['id']}/permanent-delete",
            json={"confirmation": "DELETE wrong@example.test"},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(denied.status_code, 400)
        deleted = self.client.post(
            f"/admin/api/v1/users/{target['id']}/permanent-delete",
            json={"confirmation": f"DELETE {email}"},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(deleted.status_code, 200)
        self.assertIsNone(get_user_by_email(email))
        conn = connect_db()
        try:
            audit = conn.execute(
                "SELECT action FROM admin_audit_events WHERE target_id = ? ORDER BY id DESC LIMIT 1",
                (str(target["id"]),),
            ).fetchone()
            orphans = conn.execute("SELECT COUNT(*) FROM conversations WHERE user_id = ?", (target["id"],)).fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(audit[0], "user.permanent_delete")
        self.assertEqual(orphans, 0)

    def test_bulk_actions_are_bounded_and_do_not_offer_permanent_delete(self):
        token = self.login("superadmin")
        response = self.client.post(
            "/admin/api/v1/users/bulk",
            json={"user_ids": list(range(1, 102)), "action": "suspend"},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(response.status_code, 400)
        permanent = self.client.post(
            "/admin/api/v1/users/bulk",
            json={"user_ids": [self.users["user"]["id"]], "action": "permanent_delete"},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(permanent.status_code, 400)

    def test_report_idor_is_rejected(self):
        suffix = uuid.uuid4().hex[:8]
        email = f"other-{suffix}@example.test"
        create_user(f"other{suffix}", email, "Valid-test-password-123!")
        other = get_user_by_email(email)
        conversation = create_conversation(other["id"], "Other owner")
        message_id = save_message(conversation, "assistant", "Private answer")
        self.login("user")
        response = self.client.post(
            "/report_response",
            json={
                "conversation_id": conversation,
                "assistant_message_id": message_id,
                "category": "privacy",
            },
        )
        self.assertEqual(response.status_code, 403)

    def test_operational_ai_events_are_bounded_provider_neutral_metadata(self):
        record_ai_event("request-test", "configured-provider", "env/model-id", "text_primary", "success", False, 37)
        self.login("superadmin")
        response = self.client.get("/admin/api/v1/ai-usage?period=24h")
        self.assertEqual(response.status_code, 200)
        groups = response.get_json()["data"]["groups"]
        match = next(item for item in groups if item["model_id"] == "env/model-id")
        self.assertEqual(match["requests"], 1)
        self.assertEqual(match["successes"], 1)
        conn = connect_db()
        columns = {row[1] for row in conn.execute("PRAGMA table_info(ai_request_events)").fetchall()}
        conn.close()
        self.assertFalse({"prompt", "response", "document_text", "api_key"} & columns)

    def test_attachment_area_returns_aggregates_not_filenames_or_content(self):
        user_message_id = save_message(self.conversation_id, "user", "Attachment metadata")
        conn = connect_db()
        conn.execute(
            """
            INSERT INTO message_attachments
            (message_id, position, kind, display_name, mime_type, byte_size)
            VALUES (?, 0, 'document', 'sensitive-plan.pdf', 'application/pdf', 1234)
            """,
            (user_message_id,),
        )
        conn.commit()
        conn.close()
        self.login("superadmin")
        response = self.client.get("/admin/api/v1/attachments")
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn('"attachment_type":"pdf"', body)
        self.assertNotIn("sensitive-plan", body)
        self.assertNotIn("Attachment metadata", body)

    def test_maintenance_registration_and_announcement_flags_work_end_to_end(self):
        token = self.login("superadmin")
        try:
            disabled = self.client.patch(
                "/admin/api/v1/settings/registration_enabled",
                json={"value": False},
                headers={"X-CSRF-Token": token},
            )
            self.assertEqual(disabled.status_code, 200)
            registration = app.test_client().post(
                "/register",
                data={
                    "username": "blocked-registration",
                    "email": "blocked-registration@example.test",
                    "password": "Valid-test-password-123!",
                    "terms_consent": "true",
                },
            )
            self.assertEqual(registration.status_code, 403)
            maintenance = self.client.patch(
                "/admin/api/v1/settings/maintenance_mode",
                json={"value": True},
                headers={"X-CSRF-Token": token},
            )
            self.assertEqual(maintenance.status_code, 200)
            self.assertEqual(app.test_client().get("/").status_code, 503)
            self.assertEqual(app.test_client().get("/health").status_code, 200)
            self.assertEqual(app.test_client().get("/privacy").status_code, 200)
            self.assertEqual(self.client.get("/admin/api/v1/overview").status_code, 200)
        finally:
            self.client.patch(
                "/admin/api/v1/settings/maintenance_mode",
                json={"value": False},
                headers={"X-CSRF-Token": token},
            )
            self.client.patch(
                "/admin/api/v1/settings/registration_enabled",
                json={"value": True},
                headers={"X-CSRF-Token": token},
            )


if __name__ == "__main__":
    unittest.main()
