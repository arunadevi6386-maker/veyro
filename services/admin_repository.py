"""SQLite repository and idempotent schema for Veyro administration.

Only bounded operational metadata is stored here.  Prompts, responses,
document text, raw attachments, credentials, tokens, and provider bodies are
deliberately outside this module's data model.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
from datetime import datetime, timezone

import database as database_module
from database import CURRENT_TERMS_VERSION, connect_db
from services.database_compat import inserted_id_from_returning


ADMIN_SCHEMA_VERSION = 1
ADMIN_ROLES = ("superadmin", "admin", "moderator", "support")
ADMIN_PERMISSIONS = (
    "dashboard.view",
    "analytics.view",
    "users.view",
    "users.manage_status",
    "users.delete",
    "users.export",
    "roles.view",
    "roles.manage",
    "reports.view",
    "reports.manage",
    "reports.view_content",
    "feedback.view",
    "ai_metrics.view",
    "attachments.view_metadata",
    "consent.view",
    "consent.export",
    "audit.view",
    "audit.export",
    "health.view",
    "settings.view",
    "settings.manage",
)

ROLE_PERMISSION_MAP = {
    "superadmin": set(ADMIN_PERMISSIONS),
    "admin": set(ADMIN_PERMISSIONS) - {"users.delete", "roles.manage"},
    "moderator": {
        "dashboard.view",
        "analytics.view",
        "users.view",
        "reports.view",
        "reports.manage",
        "reports.view_content",
        "feedback.view",
        "attachments.view_metadata",
        "consent.view",
        "health.view",
    },
    "support": {
        "dashboard.view",
        "users.view",
        "reports.view",
        "feedback.view",
        "consent.view",
        "health.view",
    },
}

ADMIN_SETTING_DEFINITIONS = {
    "registration_enabled": {
        "type": "bool",
        "default": True,
        "description": "Allow new local and Google account registration.",
    },
    "maintenance_mode": {
        "type": "bool",
        "default": False,
        "description": "Temporarily restrict the chat application to administrators.",
    },
    "announcement_enabled": {
        "type": "bool",
        "default": False,
        "description": "Show the site announcement in the chat application.",
    },
    "announcement_text": {
        "type": "string",
        "default": "",
        "description": "Accessible public announcement text (maximum 240 characters).",
    },
    "announcement_expires_at": {
        "type": "datetime",
        "default": None,
        "description": "Optional ISO-8601 expiry for the public announcement.",
    },
    "analytics_retention_days": {
        "type": "int",
        "default": 90,
        "description": "Retention period for bounded operational analytics events.",
    },
    "reports_enabled": {
        "type": "bool",
        "default": True,
        "description": "Allow users to report assistant responses.",
    },
}

USER_STATUSES = {"active", "suspended", "deactivated", "deleted"}
REPORT_STATUSES = {"open", "reviewing", "resolved", "dismissed", "escalated"}
REPORT_CATEGORIES = {
    "incorrect",
    "harmful",
    "privacy",
    "spam",
    "copyright",
    "other",
}
_SAFE_METADATA_KEY = re.compile(r"^[a-zA-Z0-9_.-]{1,40}$")


def utc_now_iso():
    return datetime.now(timezone.utc).isoformat()


def _column_exists(conn, table, column):
    return any(
        row[1] == column
        for row in conn.execute(f"PRAGMA table_info({table})").fetchall()
    )


def _add_column(conn, table, declaration):
    column = declaration.split()[0]
    if not _column_exists(conn, table, column):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {declaration}")


def _setting_json(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=True)


def migrate_admin_schema():
    """Create or upgrade the admin schema without rewriting existing rows."""
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        if database_module.DATABASE_BACKEND == "sqlite":
            _add_column(conn, "users", "status TEXT NOT NULL DEFAULT 'active'")
            _add_column(conn, "users", "session_version INTEGER NOT NULL DEFAULT 1")
            _add_column(conn, "users", "last_login_at TIMESTAMP")
            _add_column(conn, "users", "deleted_at TIMESTAMP")
            _add_column(conn, "chats", "created_at TIMESTAMP")
            conn.execute(
            """
            UPDATE chats
            SET created_at = COALESCE(
                created_at,
                (SELECT conversations.created_at
                 FROM conversations
                 WHERE conversations.id = chats.conversation_id),
                CURRENT_TIMESTAMP
            )
            WHERE created_at IS NULL
            """
            )

            conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS admin_schema_meta (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                schema_version INTEGER NOT NULL,
                migrated_at TIMESTAMP NOT NULL
            );

            CREATE TABLE IF NOT EXISTS admin_roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL,
                is_system INTEGER NOT NULL DEFAULT 1 CHECK (is_system IN (0, 1))
            );

            CREATE TABLE IF NOT EXISTS admin_permissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS admin_role_permissions (
                role_id INTEGER NOT NULL,
                permission_id INTEGER NOT NULL,
                PRIMARY KEY (role_id, permission_id),
                FOREIGN KEY (role_id) REFERENCES admin_roles(id) ON DELETE CASCADE,
                FOREIGN KEY (permission_id) REFERENCES admin_permissions(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS admin_user_roles (
                user_id INTEGER NOT NULL,
                role_id INTEGER NOT NULL,
                is_primary INTEGER NOT NULL DEFAULT 1 CHECK (is_primary IN (0, 1)),
                assigned_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                assigned_by INTEGER,
                PRIMARY KEY (user_id, role_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (role_id) REFERENCES admin_roles(id) ON DELETE CASCADE,
                FOREIGN KEY (assigned_by) REFERENCES users(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS admin_audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor_user_id INTEGER,
                action TEXT NOT NULL,
                target_type TEXT NOT NULL,
                target_id TEXT,
                result TEXT NOT NULL,
                request_id TEXT NOT NULL,
                metadata_json TEXT NOT NULL DEFAULT '{}',
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TRIGGER IF NOT EXISTS admin_audit_no_update
            BEFORE UPDATE ON admin_audit_events
            BEGIN
                SELECT RAISE(ABORT, 'admin audit records are immutable');
            END;

            CREATE TRIGGER IF NOT EXISTS admin_audit_no_delete
            BEFORE DELETE ON admin_audit_events
            BEGIN
                SELECT RAISE(ABORT, 'admin audit records are immutable');
            END;

            CREATE TABLE IF NOT EXISTS admin_settings (
                setting_key TEXT PRIMARY KEY,
                value_json TEXT NOT NULL,
                value_type TEXT NOT NULL,
                description TEXT NOT NULL,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_by INTEGER,
                FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS ai_request_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT,
                provider TEXT NOT NULL,
                model_id TEXT NOT NULL,
                stage TEXT NOT NULL,
                status TEXT NOT NULL,
                fallback_used INTEGER NOT NULL DEFAULT 0 CHECK (fallback_used IN (0, 1)),
                latency_ms INTEGER NOT NULL CHECK (latency_ms >= 0 AND latency_ms <= 300000),
                error_category TEXT,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS ai_model_readiness (
                model_key TEXT PRIMARY KEY,
                user_routing_enabled INTEGER NOT NULL DEFAULT 0 CHECK (user_routing_enabled IN (0, 1)),
                live_verified INTEGER NOT NULL DEFAULT 0 CHECK (live_verified IN (0, 1)),
                health_state TEXT,
                last_checked_at TIMESTAMP,
                last_success_at TIMESTAMP,
                last_failure_at TIMESTAMP,
                last_failure_class TEXT,
                cooldown_until TIMESTAMP,
                requests INTEGER NOT NULL DEFAULT 0,
                successes INTEGER NOT NULL DEFAULT 0,
                retryable_failures INTEGER NOT NULL DEFAULT 0,
                fallbacks INTEGER NOT NULL DEFAULT 0,
                approx_latency_ms INTEGER,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_by INTEGER,
                FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS ai_model_capability_readiness (
                model_key TEXT NOT NULL,
                capability TEXT NOT NULL,
                user_routing_enabled INTEGER NOT NULL DEFAULT 0 CHECK (user_routing_enabled IN (0, 1)),
                live_verified INTEGER NOT NULL DEFAULT 0 CHECK (live_verified IN (0, 1)),
                health_state TEXT,
                last_checked_at TIMESTAMP,
                last_success_at TIMESTAMP,
                last_failure_at TIMESTAMP,
                last_failure_class TEXT,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_by INTEGER,
                PRIMARY KEY (model_key, capability),
                FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS content_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reporter_user_id INTEGER,
                conversation_id INTEGER NOT NULL,
                assistant_message_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                user_note TEXT,
                status TEXT NOT NULL DEFAULT 'open',
                resolution_note TEXT,
                assigned_admin_id INTEGER,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (reporter_user_id, assistant_message_id),
                FOREIGN KEY (reporter_user_id) REFERENCES users(id) ON DELETE SET NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
                FOREIGN KEY (assistant_message_id) REFERENCES chats(id) ON DELETE CASCADE,
                FOREIGN KEY (assigned_admin_id) REFERENCES users(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS admin_user_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                author_user_id INTEGER,
                note TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (author_user_id) REFERENCES users(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS auth_security_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                event_type TEXT NOT NULL,
                result TEXT NOT NULL,
                request_id TEXT,
                safe_category TEXT,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TRIGGER IF NOT EXISTS auth_security_no_update
            BEFORE UPDATE ON auth_security_events
            BEGIN
                SELECT RAISE(ABORT, 'authentication security records are immutable');
            END;

            CREATE TRIGGER IF NOT EXISTS auth_security_no_delete
            BEFORE DELETE ON auth_security_events
            BEGIN
                SELECT RAISE(ABORT, 'authentication security records are immutable');
            END;

            CREATE TABLE IF NOT EXISTS attachment_validation_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                result TEXT NOT NULL,
                category TEXT NOT NULL,
                attachment_count INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_users_status_created
            ON users(status, created_at);
            CREATE INDEX IF NOT EXISTS idx_users_last_login
            ON users(last_login_at);
            CREATE INDEX IF NOT EXISTS idx_chats_created_role
            ON chats(created_at, role);
            CREATE INDEX IF NOT EXISTS idx_admin_user_roles_user
            ON admin_user_roles(user_id, is_primary);
            CREATE INDEX IF NOT EXISTS idx_admin_audit_created
            ON admin_audit_events(created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_admin_audit_actor_action
            ON admin_audit_events(actor_user_id, action);
            CREATE INDEX IF NOT EXISTS idx_ai_events_created_provider
            ON ai_request_events(created_at DESC, provider, status);
            CREATE INDEX IF NOT EXISTS idx_ai_model_readiness_updated
            ON ai_model_readiness(updated_at DESC);
            CREATE INDEX IF NOT EXISTS idx_reports_status_created
            ON content_reports(status, created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_reports_message
            ON content_reports(assistant_message_id);
            CREATE INDEX IF NOT EXISTS idx_admin_notes_user_created
            ON admin_user_notes(user_id, created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_auth_events_created_result
            ON auth_security_events(created_at DESC, result);
            CREATE INDEX IF NOT EXISTS idx_attachment_events_created_result
            ON attachment_validation_events(created_at DESC, result);
            """
        )

        for role in ADMIN_ROLES:
            conn.execute(
                """
                INSERT INTO admin_roles (name, description, is_system)
                VALUES (?, ?, 1)
                ON CONFLICT(name) DO UPDATE SET description = excluded.description
                """,
                (role, f"Built-in Veyro {role} role."),
            )
        for permission in ADMIN_PERMISSIONS:
            conn.execute(
                """
                INSERT INTO admin_permissions (name, description)
                VALUES (?, ?)
                ON CONFLICT(name) DO UPDATE SET description = excluded.description
                """,
                (permission, f"Allows {permission.replace('.', ' ')}."),
            )

        conn.execute("DELETE FROM admin_role_permissions")
        for role, permissions in ROLE_PERMISSION_MAP.items():
            for permission in permissions:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO admin_role_permissions
                    (role_id, permission_id)
                    SELECT role.id, permission.id
                    FROM admin_roles AS role, admin_permissions AS permission
                    WHERE role.name = ? AND permission.name = ?
                    """,
                    (role, permission),
                )

        # Preserve legacy `users.role = admin` accounts without trusting the
        # client session role.  Normal users do not need a mapping row.
        conn.execute(
            """
            INSERT OR IGNORE INTO admin_user_roles (user_id, role_id, is_primary)
            SELECT users.id, admin_roles.id, 1
            FROM users JOIN admin_roles ON admin_roles.name = users.role
            WHERE users.role IN ('superadmin', 'admin', 'moderator', 'support')
            """
        )

        configured_admin = os.getenv("ADMIN_EMAIL", "").strip().lower()
        if configured_admin:
            row = conn.execute(
                "SELECT id FROM users WHERE LOWER(email) = ?",
                (configured_admin,),
            ).fetchone()
            if row:
                conn.execute(
                    "UPDATE users SET role = 'superadmin' WHERE id = ?",
                    (row[0],),
                )
                conn.execute(
                    "UPDATE admin_user_roles SET is_primary = 0 WHERE user_id = ?",
                    (row[0],),
                )
                conn.execute(
                    """
                    INSERT INTO admin_user_roles (user_id, role_id, is_primary)
                    SELECT ?, id, 1 FROM admin_roles WHERE name = 'superadmin'
                    ON CONFLICT(user_id, role_id) DO UPDATE SET is_primary = 1
                    """,
                    (row[0],),
                )

        for key, definition in ADMIN_SETTING_DEFINITIONS.items():
            conn.execute(
                """
                INSERT OR IGNORE INTO admin_settings
                (setting_key, value_json, value_type, description)
                VALUES (?, ?, ?, ?)
                """,
                (
                    key,
                    _setting_json(definition["default"]),
                    definition["type"],
                    definition["description"],
                ),
            )

        conn.execute(
            """
            INSERT INTO admin_schema_meta (id, schema_version, migrated_at)
            VALUES (1, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                schema_version = excluded.schema_version,
                migrated_at = excluded.migrated_at
            """,
            (ADMIN_SCHEMA_VERSION, utc_now_iso()),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def safe_audit_metadata(metadata):
    cleaned = {}
    if not isinstance(metadata, dict):
        return cleaned
    for key, value in list(metadata.items())[:20]:
        key = str(key)
        if not _SAFE_METADATA_KEY.fullmatch(key):
            continue
        if isinstance(value, bool) or value is None:
            cleaned[key] = value
        elif isinstance(value, (int, float)):
            cleaned[key] = value
        elif isinstance(value, str):
            cleaned[key] = value[:160]
    return cleaned


def append_audit_event(
    actor_user_id,
    action,
    target_type,
    target_id,
    result,
    request_id,
    metadata=None,
):
    conn = connect_db()
    try:
        conn.execute(
            """
            INSERT INTO admin_audit_events
            (actor_user_id, action, target_type, target_id, result, request_id, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                actor_user_id,
                str(action)[:80],
                str(target_type)[:40],
                None if target_id is None else str(target_id)[:80],
                str(result)[:24],
                str(request_id or "unknown")[:80],
                json.dumps(safe_audit_metadata(metadata), separators=(",", ":")),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def record_auth_event(user_id, event_type, result, request_id=None, category=None):
    conn = connect_db()
    try:
        safe_event = str(event_type)[:48]
        safe_result = str(result)[:24]
        safe_request_id = str(request_id or "")[:80] or "unknown"
        safe_category = str(category or "")[:64] or None
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            """
            INSERT INTO auth_security_events
            (user_id, event_type, result, request_id, safe_category)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                safe_event,
                safe_result,
                None if safe_request_id == "unknown" else safe_request_id,
                safe_category,
            ),
        )
        conn.execute(
            """
            INSERT INTO admin_audit_events
            (actor_user_id, action, target_type, target_id, result, request_id, metadata_json)
            VALUES (?, ?, 'authentication', ?, ?, ?, ?)
            """,
            (
                user_id,
                f"security.{safe_event}"[:80],
                None if user_id is None else str(user_id),
                safe_result,
                safe_request_id,
                json.dumps({"category": safe_category}, separators=(",", ":")) if safe_category else "{}",
            ),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def record_ai_event(
    request_id,
    provider,
    model_id,
    stage,
    status,
    fallback_used,
    latency_ms,
    error_category=None,
):
    allowed_status = {"success", "rate_limited", "failure", "unavailable", "rejected"}
    normalized_status = status if status in allowed_status else "failure"
    conn = connect_db()
    try:
        conn.execute(
            """
            INSERT INTO ai_request_events
            (request_id, provider, model_id, stage, status, fallback_used, latency_ms, error_category)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(request_id or "")[:80] or None,
                str(provider or "unknown")[:40],
                str(model_id or "unknown")[:160],
                str(stage or "unknown")[:40],
                normalized_status,
                1 if fallback_used else 0,
                max(0, min(int(latency_ms or 0), 300_000)),
                str(error_category or "")[:64] or None,
            ),
        )
        conn.commit()
    except Exception:
        # Operational metrics must never break the user-facing provider path.
        pass
    finally:
        conn.close()


SQLITE_ATTACHMENT_REJECTION_INSERT = """
    INSERT INTO attachment_validation_events
    (result, category, attachment_count)
    VALUES ('rejected', ?, ?)
"""
POSTGRESQL_ATTACHMENT_REJECTION_INSERT = """
    INSERT INTO attachment_validation_events
    (result, category, attachment_count)
    VALUES ('rejected', %s, %s)
    RETURNING id
"""


def _attachment_rejection_insert_query(backend=None):
    """Return the reviewed dialect for the standalone Stage 4 event slice."""
    return (
        POSTGRESQL_ATTACHMENT_REJECTION_INSERT
        if (database_module.DATABASE_BACKEND if backend is None else backend) == "postgresql"
        else SQLITE_ATTACHMENT_REJECTION_INSERT
    )


def record_attachment_rejection(category, attachment_count=1):
    conn = connect_db()
    try:
        cursor = conn.execute(
            _attachment_rejection_insert_query(),
            (str(category or "invalid_attachment")[:64], max(1, int(attachment_count))),
            )
        if database_module.DATABASE_BACKEND == "postgresql":
            inserted_id_from_returning(cursor)
        conn.commit()
    finally:
        conn.close()


def get_user_security_state(user_id):
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            """
            SELECT id, username, email, password, google_sub, role, status,
                   session_version, last_login_at, terms_accepted_at, terms_version
            FROM users WHERE id = ?
            """,
            (user_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def mark_login_success(user_id):
    conn = connect_db()
    try:
        conn.execute(
            "UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE id = ?",
            (user_id,),
        )
        conn.commit()
    finally:
        conn.close()


def get_user_roles(user_id):
    conn = connect_db()
    try:
        rows = conn.execute(
            """
            SELECT roles.name
            FROM admin_user_roles AS mapping
            JOIN admin_roles AS roles ON roles.id = mapping.role_id
            WHERE mapping.user_id = ?
            ORDER BY mapping.is_primary DESC, roles.name
            """,
            (user_id,),
        ).fetchall()
        roles = {row[0] for row in rows}
        legacy = conn.execute(
            "SELECT role FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if legacy and legacy[0] in ADMIN_ROLES:
            roles.add(legacy[0])
        return sorted(roles)
    finally:
        conn.close()


def get_primary_role(user_id):
    conn = connect_db()
    try:
        row = conn.execute(
            """
            SELECT roles.name
            FROM admin_user_roles AS mapping
            JOIN admin_roles AS roles ON roles.id = mapping.role_id
            WHERE mapping.user_id = ?
            ORDER BY mapping.is_primary DESC, mapping.assigned_at DESC
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()
        if row:
            return row[0]
        legacy = conn.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone()
        return legacy[0] if legacy else None
    finally:
        conn.close()


def get_user_permissions(user_id):
    roles = get_user_roles(user_id)
    if not roles:
        return []
    placeholders = ",".join("?" for _ in roles)
    conn = connect_db()
    try:
        rows = conn.execute(
            f"""
            SELECT DISTINCT permissions.name
            FROM admin_permissions AS permissions
            JOIN admin_role_permissions AS mapping
              ON mapping.permission_id = permissions.id
            JOIN admin_roles AS roles ON roles.id = mapping.role_id
            WHERE roles.name IN ({placeholders})
            ORDER BY permissions.name
            """,
            roles,
        ).fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()


def user_has_permission(user_id, permission):
    if permission not in ADMIN_PERMISSIONS:
        return False
    return permission in get_user_permissions(user_id)


def list_roles_with_permissions():
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT roles.name AS role_name, roles.description,
                   permissions.name AS permission_name
            FROM admin_roles AS roles
            LEFT JOIN admin_role_permissions AS mapping ON mapping.role_id = roles.id
            LEFT JOIN admin_permissions AS permissions ON permissions.id = mapping.permission_id
            ORDER BY roles.id, permissions.name
            """
        ).fetchall()
    finally:
        conn.close()
    result = {}
    for row in rows:
        item = result.setdefault(row["role_name"], {
            "name": row["role_name"],
            "description": row["description"],
            "permissions": [],
        })
        if row["permission_name"]:
            item["permissions"].append(row["permission_name"])
    return list(result.values())


def count_active_superadmins():
    conn = connect_db()
    try:
        row = conn.execute(
            """
            SELECT COUNT(DISTINCT users.id)
            FROM users
            LEFT JOIN admin_user_roles AS mapping ON mapping.user_id = users.id
            LEFT JOIN admin_roles AS roles ON roles.id = mapping.role_id
            WHERE users.status = 'active'
              AND (users.role = 'superadmin' OR roles.name = 'superadmin')
            """
        ).fetchone()
        return int(row[0])
    finally:
        conn.close()


def _escape_like(value):
    return str(value).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


USER_SORT_FIELDS = {
    "id": "users.id",
    "username": "users.username",
    "email": "users.email",
    "created_at": "users.created_at",
    "last_login_at": "users.last_login_at",
    "status": "users.status",
    "role": "effective_role",
}


def query_users(filters):
    page = max(1, int(filters.get("page", 1)))
    page_size = min(100, max(1, int(filters.get("page_size", 25))))
    sort_key = filters.get("sort", "created_at")
    sort_column = USER_SORT_FIELDS.get(sort_key, USER_SORT_FIELDS["created_at"])
    direction = "ASC" if filters.get("direction") == "asc" else "DESC"
    where = []
    params = []

    search = str(filters.get("q") or "").strip()[:120]
    if search:
        escaped = f"%{_escape_like(search)}%"
        if search.isdigit():
            where.append("(users.id = ? OR users.username LIKE ? ESCAPE '\\' OR users.email LIKE ? ESCAPE '\\')")
            params.extend((int(search), escaped, escaped))
        else:
            where.append("(users.username LIKE ? ESCAPE '\\' OR users.email LIKE ? ESCAPE '\\')")
            params.extend((escaped, escaped))

    status = filters.get("status")
    if status in USER_STATUSES:
        where.append("users.status = ?")
        params.append(status)
    role = filters.get("role")
    if role in set(ADMIN_ROLES) | {"user"}:
        where.append("COALESCE(primary_role.name, users.role, 'user') = ?")
        params.append(role)
    account_type = filters.get("account_type")
    if account_type == "google":
        where.append("users.google_sub IS NOT NULL AND TRIM(users.google_sub) != ''")
    elif account_type == "local":
        where.append("(users.google_sub IS NULL OR TRIM(users.google_sub) = '')")
    consent = filters.get("consent")
    if consent == "current":
        where.append("users.terms_version = ? AND users.terms_accepted_at IS NOT NULL")
        params.append(CURRENT_TERMS_VERSION)
    elif consent == "outdated":
        where.append("users.terms_accepted_at IS NOT NULL AND COALESCE(users.terms_version, '') != ?")
        params.append(CURRENT_TERMS_VERSION)
    elif consent == "pending":
        where.append("users.terms_accepted_at IS NULL")
    date_from = str(filters.get("date_from") or "")[:10]
    date_to = str(filters.get("date_to") or "")[:10]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_from):
        where.append("date(users.created_at) >= date(?)")
        params.append(date_from)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_to):
        where.append("date(users.created_at) <= date(?)")
        params.append(date_to)
    last_login_from = str(filters.get("last_login_from") or "")[:10]
    last_login_to = str(filters.get("last_login_to") or "")[:10]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", last_login_from):
        where.append("date(users.last_login_at) >= date(?)")
        params.append(last_login_from)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", last_login_to):
        where.append("date(users.last_login_at) <= date(?)")
        params.append(last_login_to)

    where_sql = " WHERE " + " AND ".join(where) if where else ""
    join_sql = """
        LEFT JOIN admin_user_roles AS primary_mapping
          ON primary_mapping.user_id = users.id AND primary_mapping.is_primary = 1
        LEFT JOIN admin_roles AS primary_role ON primary_role.id = primary_mapping.role_id
    """
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        total = conn.execute(
            f"SELECT COUNT(DISTINCT users.id) FROM users {join_sql} {where_sql}",
            params,
        ).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT DISTINCT users.id, users.username, users.email,
                   COALESCE(primary_role.name, users.role, 'user') AS effective_role,
                   users.status, users.created_at, users.last_login_at,
                   CASE WHEN users.google_sub IS NULL OR TRIM(users.google_sub) = ''
                        THEN 'local' ELSE 'google' END AS account_type,
                   users.terms_version, users.terms_accepted_at
            FROM users {join_sql} {where_sql}
            ORDER BY {sort_column} {direction}, users.id DESC
            LIMIT ? OFFSET ?
            """,
            params + [page_size, (page - 1) * page_size],
        ).fetchall()
        return [dict(row) for row in rows], total, page, page_size
    finally:
        conn.close()


def get_admin_user_detail(user_id):
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            """
            SELECT users.id, users.username, users.email, users.role, users.status,
                   users.created_at, users.last_login_at, users.google_sub,
                   users.terms_version, users.terms_accepted_at, users.deleted_at,
                   (SELECT COUNT(*) FROM conversations WHERE user_id = users.id) AS conversation_count,
                   (SELECT COUNT(*) FROM chats JOIN conversations
                    ON conversations.id = chats.conversation_id
                    WHERE conversations.user_id = users.id) AS message_count,
                   (SELECT COUNT(*) FROM message_attachments JOIN chats
                    ON chats.id = message_attachments.message_id JOIN conversations
                    ON conversations.id = chats.conversation_id
                    WHERE conversations.user_id = users.id) AS attachment_count
                   ,(SELECT MAX(chats.created_at) FROM chats JOIN conversations
                     ON conversations.id = chats.conversation_id
                     WHERE conversations.user_id = users.id) AS last_message_at
                   ,(SELECT MAX(feedback.updated_at) FROM assistant_message_feedback AS feedback
                     WHERE feedback.user_id = users.id) AS last_feedback_at
            FROM users WHERE users.id = ?
            """,
            (user_id,),
        ).fetchone()
        if not row:
            return None
        result = dict(row)
        result["account_type"] = "google" if result.pop("google_sub") else "local"
        result["roles"] = get_user_roles(user_id)
        result["effective_role"] = get_primary_role(user_id) or result["role"] or "user"
        notes = conn.execute(
            """
            SELECT notes.id, notes.note, notes.created_at, authors.username AS author
            FROM admin_user_notes AS notes
            LEFT JOIN users AS authors ON authors.id = notes.author_user_id
            WHERE notes.user_id = ? ORDER BY notes.id DESC LIMIT 20
            """,
            (user_id,),
        ).fetchall()
        result["admin_notes"] = [dict(note) for note in notes]
        return result
    finally:
        conn.close()


def set_user_status(user_id, status):
    if status not in USER_STATUSES:
        raise ValueError("Invalid account status.")
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.execute(
            """
            UPDATE users
            SET status = ?, deleted_at = CASE WHEN ? = 'deleted' THEN CURRENT_TIMESTAMP ELSE NULL END,
                session_version = CASE WHEN ? = 'active' THEN session_version ELSE session_version + 1 END
            WHERE id = ?
            """,
            (status, status, status, user_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def assign_primary_role(user_id, role, actor_user_id):
    if role not in set(ADMIN_ROLES) | {"user"}:
        raise ValueError("Invalid role.")
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        exists = conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone()
        if not exists:
            conn.rollback()
            return False
        conn.execute("DELETE FROM admin_user_roles WHERE user_id = ?", (user_id,))
        if role in ADMIN_ROLES:
            conn.execute(
                """
                INSERT INTO admin_user_roles (user_id, role_id, is_primary, assigned_by)
                SELECT ?, id, 1, ? FROM admin_roles WHERE name = ?
                """,
                (user_id, actor_user_id, role),
            )
        conn.execute(
            "UPDATE users SET role = ?, session_version = session_version + 1 WHERE id = ?",
            (role, user_id),
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def revoke_user_sessions(user_id):
    conn = connect_db()
    try:
        cursor = conn.execute(
            "UPDATE users SET session_version = session_version + 1 WHERE id = ?",
            (user_id,),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def reset_user_rate_limits(user_id):
    prefixes = (
        f"ask_user:{user_id}",
        f"new_chat_user:{user_id}",
        f"rename_user:{user_id}",
        f"delete_chat_user:{user_id}",
        f"pin_chat_user:{user_id}",
        f"tag_chat_user:{user_id}",
        f"feedback_user:{user_id}",
        f"admin_sensitive_user:{user_id}",
    )
    conn = connect_db()
    try:
        cursor = conn.executemany("DELETE FROM rate_limits WHERE bucket = ?", ((item,) for item in prefixes))
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


def add_admin_user_note(user_id, author_user_id, note):
    cleaned = str(note or "").strip()
    if not cleaned or len(cleaned) > 1000:
        raise ValueError("Admin notes must contain 1 to 1000 characters.")
    conn = connect_db()
    try:
        cursor = conn.execute(
            "INSERT INTO admin_user_notes (user_id, author_user_id, note) VALUES (?, ?, ?)",
            (user_id, author_user_id, cleaned),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def create_content_report(user_id, conversation_id, assistant_message_id, category, note):
    if category not in REPORT_CATEGORIES:
        raise ValueError("Select a valid report category.")
    cleaned_note = str(note or "").strip()
    if len(cleaned_note) > 500:
        raise ValueError("Report notes may contain up to 500 characters.")
    conn = connect_db()
    try:
        owned = conn.execute(
            """
            SELECT 1 FROM chats
            JOIN conversations ON conversations.id = chats.conversation_id
            WHERE chats.id = ? AND chats.conversation_id = ?
              AND conversations.user_id = ? AND chats.role = 'assistant'
            """,
            (assistant_message_id, conversation_id, user_id),
        ).fetchone()
        if not owned:
            return None
        cursor = conn.execute(
            """
            INSERT INTO content_reports
            (reporter_user_id, conversation_id, assistant_message_id, category, user_note)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(reporter_user_id, assistant_message_id) DO UPDATE SET
                category = excluded.category,
                user_note = excluded.user_note,
                status = 'open',
                resolution_note = NULL,
                updated_at = CURRENT_TIMESTAMP
            """,
            (user_id, conversation_id, assistant_message_id, category, cleaned_note or None),
        )
        report_id = cursor.lastrowid
        if not report_id:
            report_id = conn.execute(
                "SELECT id FROM content_reports WHERE reporter_user_id = ? AND assistant_message_id = ?",
                (user_id, assistant_message_id),
            ).fetchone()[0]
        conn.commit()
        return report_id
    finally:
        conn.close()


def query_reports(filters):
    page = max(1, int(filters.get("page", 1)))
    page_size = min(100, max(1, int(filters.get("page_size", 25))))
    status = filters.get("status")
    where = []
    params = []
    if status in REPORT_STATUSES:
        where.append("reports.status = ?")
        params.append(status)
    category = filters.get("category")
    if category in REPORT_CATEGORIES:
        where.append("reports.category = ?")
        params.append(category)
    where_sql = " WHERE " + " AND ".join(where) if where else ""
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        total = conn.execute(f"SELECT COUNT(*) FROM content_reports AS reports {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT reports.id, reports.reporter_user_id, reports.conversation_id,
                   reports.assistant_message_id, reports.category, reports.user_note,
                   reports.status, reports.resolution_note, reports.created_at,
                   reports.updated_at, users.username AS reporter_username
            FROM content_reports AS reports
            LEFT JOIN users ON users.id = reports.reporter_user_id
            {where_sql}
            ORDER BY reports.id DESC LIMIT ? OFFSET ?
            """,
            params + [page_size, (page - 1) * page_size],
        ).fetchall()
        return [dict(row) for row in rows], total, page, page_size
    finally:
        conn.close()


def update_report(report_id, status, resolution_note, actor_user_id):
    if status not in REPORT_STATUSES:
        raise ValueError("Invalid report status.")
    note = str(resolution_note or "").strip()
    if len(note) > 1000:
        raise ValueError("Resolution notes may contain up to 1000 characters.")
    conn = connect_db()
    try:
        cursor = conn.execute(
            """
            UPDATE content_reports
            SET status = ?, resolution_note = ?, assigned_admin_id = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (status, note or None, actor_user_id, report_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def get_report_content(report_id):
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            """
            SELECT reports.id, reports.conversation_id, reports.assistant_message_id,
                   assistant.message AS assistant_content,
                   (SELECT prompt.message FROM chats AS prompt
                    WHERE prompt.conversation_id = reports.conversation_id
                      AND prompt.role = 'user' AND prompt.id < reports.assistant_message_id
                    ORDER BY prompt.id DESC LIMIT 1) AS user_content
            FROM content_reports AS reports
            JOIN chats AS assistant ON assistant.id = reports.assistant_message_id
            WHERE reports.id = ?
            """,
            (report_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def query_feedback(filters):
    page = max(1, int(filters.get("page", 1)))
    page_size = min(100, max(1, int(filters.get("page_size", 25))))
    where = []
    params = []
    rating = filters.get("rating")
    if rating in {"good", "bad"}:
        where.append("feedback.rating = ?")
        params.append(rating)
    for key, column in (("user_id", "feedback.user_id"), ("conversation_id", "feedback.conversation_id"), ("message_id", "feedback.assistant_message_id")):
        value = filters.get(key)
        if str(value or "").isdigit():
            where.append(f"{column} = ?")
            params.append(int(value))
    for key, operator in (("date_from", ">="), ("date_to", "<=")):
        value = str(filters.get(key) or "")[:10]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            where.append(f"date(feedback.created_at) {operator} date(?)")
            params.append(value)
    where_sql = " WHERE " + " AND ".join(where) if where else ""
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        aggregate = conn.execute(
            f"""
            SELECT SUM(CASE WHEN feedback.rating = 'good' THEN 1 ELSE 0 END) AS good,
                   SUM(CASE WHEN feedback.rating = 'bad' THEN 1 ELSE 0 END) AS bad,
                   COUNT(*) AS total
            FROM assistant_message_feedback AS feedback {where_sql}
            """,
            params,
        ).fetchone()
        total = int(aggregate["total"] or 0)
        rows = conn.execute(
            f"""
            SELECT feedback.id, feedback.user_id, feedback.conversation_id,
                   feedback.assistant_message_id, feedback.rating,
                   feedback.created_at, feedback.updated_at
            FROM assistant_message_feedback AS feedback {where_sql}
            ORDER BY feedback.id DESC LIMIT ? OFFSET ?
            """,
            params + [page_size, (page - 1) * page_size],
        ).fetchall()
        return {
            "summary": {
                "good": int(aggregate["good"] or 0),
                "bad": int(aggregate["bad"] or 0),
                "total": total,
                "positive_ratio": round((int(aggregate["good"] or 0) / total) * 100, 1) if total else None,
            },
            "items": [dict(row) for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    finally:
        conn.close()


def query_audit_events(filters):
    page = max(1, int(filters.get("page", 1)))
    page_size = min(100, max(1, int(filters.get("page_size", 25))))
    where = []
    params = []
    action = str(filters.get("action") or "").strip()[:80]
    if action:
        where.append("events.action = ?")
        params.append(action)
    actor_id = filters.get("actor_id")
    if str(actor_id or "").isdigit():
        where.append("events.actor_user_id = ?")
        params.append(int(actor_id))
    result = str(filters.get("result") or "")
    if result in {"success", "failure", "denied"}:
        where.append("events.result = ?")
        params.append(result)
    for key, operator in (("date_from", ">="), ("date_to", "<=")):
        value = str(filters.get(key) or "")[:10]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            where.append(f"date(events.created_at) {operator} date(?)")
            params.append(value)
    where_sql = " WHERE " + " AND ".join(where) if where else ""
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        total = conn.execute(f"SELECT COUNT(*) FROM admin_audit_events AS events {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT events.id, events.actor_user_id, actors.username AS actor_username,
                   events.action, events.target_type, events.target_id, events.result,
                   events.request_id, events.metadata_json, events.created_at
            FROM admin_audit_events AS events
            LEFT JOIN users AS actors ON actors.id = events.actor_user_id
            {where_sql}
            ORDER BY events.id DESC LIMIT ? OFFSET ?
            """,
            params + [page_size, (page - 1) * page_size],
        ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            try:
                item["metadata"] = json.loads(item.pop("metadata_json"))
            except (TypeError, ValueError):
                item["metadata"] = {}
            items.append(item)
        return items, int(total), page, page_size
    finally:
        conn.close()


def get_all_settings():
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT setting_key, value_json, value_type, description, updated_at, updated_by
            FROM admin_settings ORDER BY setting_key
            """
        ).fetchall()
        result = {}
        for row in rows:
            item = dict(row)
            try:
                item["value"] = json.loads(item.pop("value_json"))
            except (TypeError, ValueError):
                item["value"] = ADMIN_SETTING_DEFINITIONS[item["setting_key"]]["default"]
            result[item["setting_key"]] = item
        return result
    finally:
        conn.close()


def get_ai_model_readiness(model_key):
    """Return bounded model readiness metadata; never provider credentials."""
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT * FROM ai_model_readiness WHERE model_key = ?",
            (str(model_key)[:100],),
        ).fetchone()
        if not row:
            return None
        result = dict(row)
        for key in ("user_routing_enabled", "live_verified"):
            result[key] = bool(result.get(key))
        return result
    except Exception:
        # Model readiness is fail-closed if an older database has not completed
        # its idempotent admin migration yet.
        return None
    finally:
        conn.close()


def get_ai_model_capability_readiness(model_key, capability):
    """Return one capability's safe readiness metadata, never provider data."""
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT * FROM ai_model_capability_readiness WHERE model_key = ? AND capability = ?",
            (str(model_key)[:100], str(capability)[:40]),
        ).fetchone()
        if not row:
            return None
        result = dict(row)
        for key in ("user_routing_enabled", "live_verified"):
            result[key] = bool(result.get(key))
        return result
    except Exception:
        return None
    finally:
        conn.close()


def update_ai_model_capability_readiness(
    model_key, capability, *, user_routing_enabled=None, live_verified=None,
    health_state=None, last_failure_class=None, checked=False, succeeded=False,
    failed=False, updated_by=None,
):
    """Persist bounded readiness for exactly one model capability."""
    key, cap = str(model_key)[:100], str(capability)[:40]
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "INSERT OR IGNORE INTO ai_model_capability_readiness (model_key, capability) VALUES (?, ?)",
            (key, cap),
        )
        assignments, params = [], []
        for column, value in (("user_routing_enabled", user_routing_enabled), ("live_verified", live_verified)):
            if value is not None:
                assignments.append(f"{column} = ?")
                params.append(int(bool(value)))
        if health_state is not None:
            assignments.append("health_state = ?")
            params.append(str(health_state)[:32])
        if last_failure_class is not None:
            assignments.append("last_failure_class = ?")
            params.append(str(last_failure_class)[:64])
        if checked:
            assignments.append("last_checked_at = CURRENT_TIMESTAMP")
        if succeeded:
            assignments.extend(("last_success_at = CURRENT_TIMESTAMP", "last_failure_class = NULL"))
        if failed:
            assignments.append("last_failure_at = CURRENT_TIMESTAMP")
        assignments.extend(("updated_at = CURRENT_TIMESTAMP", "updated_by = ?"))
        params.extend((updated_by, key, cap))
        conn.execute(
            f"UPDATE ai_model_capability_readiness SET {', '.join(assignments)} WHERE model_key = ? AND capability = ?",
            params,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_ai_model_readiness(
    model_key, *, user_routing_enabled=None, live_verified=None, health_state=None,
    last_failure_class=None, checked=False, succeeded=False, failed=False,
    retryable_failure=False, cooldown_seconds=None, clear_cooldown=False,
    approx_latency_ms=None, updated_by=None,
):
    """Persist safe operational counters and state for one approved model."""
    key = str(model_key)[:100]
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("INSERT OR IGNORE INTO ai_model_readiness (model_key) VALUES (?)", (key,))
        assignments, params = [], []
        if user_routing_enabled is not None:
            assignments.append("user_routing_enabled = ?")
            params.append(int(bool(user_routing_enabled)))
        if live_verified is not None:
            assignments.append("live_verified = ?")
            params.append(int(bool(live_verified)))
        if health_state is not None:
            assignments.append("health_state = ?")
            params.append(str(health_state)[:32])
        if last_failure_class is not None:
            assignments.append("last_failure_class = ?")
            params.append(str(last_failure_class)[:64])
        if checked:
            assignments.append("last_checked_at = CURRENT_TIMESTAMP")
            assignments.append("requests = requests + 1")
        if succeeded:
            assignments.append("last_success_at = CURRENT_TIMESTAMP")
            assignments.append("successes = successes + 1")
            assignments.append("last_failure_class = NULL")
        if failed:
            assignments.append("last_failure_at = CURRENT_TIMESTAMP")
        if retryable_failure:
            assignments.append("retryable_failures = retryable_failures + 1")
        if cooldown_seconds is not None:
            seconds = max(1, min(3600, int(cooldown_seconds)))
            assignments.append("cooldown_until = datetime('now', ?)")
            params.append(f"+{seconds} seconds")
        elif clear_cooldown:
            assignments.append("cooldown_until = NULL")
        if approx_latency_ms is not None:
            assignments.append("approx_latency_ms = ?")
            params.append(max(0, min(300000, int(approx_latency_ms))))
        assignments.extend(("updated_at = CURRENT_TIMESTAMP", "updated_by = ?"))
        params.extend((updated_by, key))
        conn.execute(
            f"UPDATE ai_model_readiness SET {', '.join(assignments)} WHERE model_key = ?",
            params,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_setting(setting_key, value, actor_user_id):
    definition = ADMIN_SETTING_DEFINITIONS.get(setting_key)
    if not definition:
        raise ValueError("Unknown setting.")
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.execute(
            """
            UPDATE admin_settings
            SET value_json = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ?
            WHERE setting_key = ?
            """,
            (_setting_json(value), actor_user_id, setting_key),
        )
        if setting_key == "analytics_retention_days":
            days = min(365, max(7, int(value)))
            conn.execute(
                "DELETE FROM ai_request_events WHERE created_at < datetime('now', ?)",
                (f"-{days} days",),
            )
            conn.execute(
                "DELETE FROM attachment_validation_events WHERE created_at < datetime('now', ?)",
                (f"-{days} days",),
            )
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_schema_version():
    conn = connect_db()
    try:
        row = conn.execute("SELECT schema_version, migrated_at FROM admin_schema_meta WHERE id = 1").fetchone()
        return {"version": row[0], "migrated_at": row[1]} if row else None
    finally:
        conn.close()


def prune_operational_events(retention_days):
    days = min(365, max(7, int(retention_days)))
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        removed_ai = conn.execute(
            "DELETE FROM ai_request_events WHERE created_at < datetime('now', ?)",
            (f"-{days} days",),
        ).rowcount
        removed_attachments = conn.execute(
            "DELETE FROM attachment_validation_events WHERE created_at < datetime('now', ?)",
            (f"-{days} days",),
        ).rowcount
        conn.commit()
        return {"ai_events": removed_ai, "attachment_events": removed_attachments}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def hard_delete_user(user_id):
    """Permanently remove an account; immutable audit records are retained."""
    from database import delete_user
    delete_user(user_id)
