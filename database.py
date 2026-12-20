import os
import sqlite3
import threading
import time
import json
import uuid
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit
from werkzeug.security import generate_password_hash, check_password_hash
from services.subscription_catalog import PLAN_CODES, get_plan, get_plan_limits, get_feature_limit, is_numeric_limit
from services.database_backend import configured_database_url, detect_database_backend
from services.database_compat import (
    DatabaseCompatibilityError,
    PostgreSQLConnectionPool,
    inserted_id_from_returning,
    inserted_id_from_sqlite,
    is_integrity_error,
    open_database_connection,
    write_transaction,
)
from services.postgresql_schema import initialize_postgresql_schema

DATABASE_URL = configured_database_url()
DATABASE_BACKEND = detect_database_backend(DATABASE_URL)
DATABASE = os.getenv("DATABASE_PATH", "chat_history.db").strip() or "chat_history.db"
# Bounded wait for volume + Gunicorn writers. Stays under the 30s worker timeout.
SQLITE_BUSY_TIMEOUT_SECONDS = 15
CURRENT_TERMS_VERSION = "2026-08-21"
_POSTGRESQL_POOL = None
_POSTGRESQL_POOL_LOCK = threading.Lock()

print("=" * 50)
print("DATABASE: ready")
print("=" * 50)


class PostgreSQLApplicationNotReady(DatabaseCompatibilityError):
    """Raised before SQLite-specific schema/query code can run on PostgreSQL."""


def connect_db():
    """Open the explicitly selected backend without falling back between them."""
    pool_size = _postgresql_pool_size()
    if DATABASE_BACKEND == "postgresql" and pool_size:
        return _get_postgresql_pool(pool_size).acquire()
    return open_database_connection(
        DATABASE_BACKEND,
        database_path=DATABASE,
        database_url=DATABASE_URL,
        sqlite_busy_timeout_seconds=SQLITE_BUSY_TIMEOUT_SECONDS,
    )


def _postgresql_pool_size():
    """Enable the opt-in process-local PostgreSQL pool with a bounded size."""
    raw = os.getenv("VEYRO_POSTGRESQL_POOL_SIZE", "").strip()
    if not raw:
        return 0
    try:
        return min(64, max(1, int(raw)))
    except ValueError:
        return 0


def _get_postgresql_pool(pool_size):
    global _POSTGRESQL_POOL
    with _POSTGRESQL_POOL_LOCK:
        if (
            _POSTGRESQL_POOL is None
            or _POSTGRESQL_POOL.database_url != DATABASE_URL
            or _POSTGRESQL_POOL.max_size != pool_size
        ):
            _POSTGRESQL_POOL = PostgreSQLConnectionPool(
                DATABASE_URL,
                max_size=pool_size,
                acquire_timeout_seconds=SQLITE_BUSY_TIMEOUT_SECONDS,
            )
        return _POSTGRESQL_POOL


def database_backend_readiness():
    """Return a non-secret readiness boundary for backend selection."""
    return {
        "backend": DATABASE_BACKEND,
        "connection_layer_configured": True,
        "application_ready": DATABASE_BACKEND in {"sqlite", "postgresql"},
        "reason": (
            None
            if DATABASE_BACKEND == "sqlite"
            else "PostgreSQL schema initialization is required before serving requests."
        ),
    }


def ensure_database_directory():
    directory = os.path.dirname(os.path.abspath(DATABASE))
    if directory:
        os.makedirs(directory, exist_ok=True)


def _table_has_column(cursor, table_name, column_name):
    cursor.execute(f"PRAGMA table_info({table_name})")
    return any(row[1] == column_name for row in cursor.fetchall())


def _migrate_conversations_user_id(cursor, conn):
    """Phase 1: link conversations to users (existing DBs only)."""
    if _table_has_column(cursor, "conversations", "user_id"):
        return 0

    print("MIGRATION: adding conversations.user_id column")

    cursor.execute("""
        ALTER TABLE conversations
        ADD COLUMN user_id INTEGER REFERENCES users(id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_conversations_user_id
        ON conversations(user_id)
    """)

    cursor.execute("""
        UPDATE conversations
        SET user_id = (
            SELECT id FROM users
            WHERE role IN ('superadmin', 'admin')
            ORDER BY id
            LIMIT 1
        )
        WHERE user_id IS NULL
          AND EXISTS (
            SELECT 1 FROM users WHERE role IN ('superadmin', 'admin')
          )
    """)

    migrated = cursor.rowcount
    conn.commit()

    if migrated:
        print(f"MIGRATION: backfilled user_id on {migrated} conversation(s)")

    remaining = cursor.execute(
        "SELECT COUNT(*) FROM conversations WHERE user_id IS NULL"
    ).fetchone()[0]

    if remaining:
        print(
            f"MIGRATION WARNING: {remaining} conversation(s) "
            "still have no user_id (no admin user found yet)"
        )

    return migrated


def _migrate_users_google_sub(cursor, conn):
    """Day 2: store verified Google subject ID on users."""
    if _table_has_column(cursor, "users", "google_sub"):
        return

    print("MIGRATION: adding users.google_sub column")

    cursor.execute(
        "ALTER TABLE users ADD COLUMN google_sub TEXT"
    )

    cursor.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_users_google_sub
        ON users(google_sub)
        """
    )


def _migrate_conversations_pin_tag(cursor, conn):
    """Pin/tag columns for existing conversation rows. No data wipe."""
    if not _table_has_column(cursor, "conversations", "pinned"):
        cursor.execute(
            """
            ALTER TABLE conversations
            ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0
            """
        )
    if not _table_has_column(cursor, "conversations", "tag"):
        cursor.execute(
            "ALTER TABLE conversations ADD COLUMN tag TEXT"
        )
    conn.commit()


def _migrate_conversation_title_state(cursor, conn):
    """Add isolated smart-title metadata without rewriting historical titles."""
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS conversation_title_state (
            conversation_id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            source TEXT NOT NULL DEFAULT 'automatic'
                CHECK (source IN ('automatic', 'manual')),
            generation_count INTEGER NOT NULL DEFAULT 0,
            last_context_message_id INTEGER,
            claim_token TEXT,
            claim_started_at TEXT,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    cursor.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_conversation_title_state_owner
        ON conversation_title_state(user_id, conversation_id)
        """
    )
    conn.commit()


def _migrate_users_consent(cursor, conn):
    """Add nullable consent audit fields without changing existing rows."""
    if not _table_has_column(cursor, "users", "terms_accepted_at"):
        cursor.execute(
            "ALTER TABLE users ADD COLUMN terms_accepted_at TIMESTAMP"
        )
    if not _table_has_column(cursor, "users", "terms_version"):
        cursor.execute(
            "ALTER TABLE users ADD COLUMN terms_version TEXT"
        )
    conn.commit()


def _migrate_assistant_message_feedback(cursor, conn):
    """Create per-user assistant feedback and short-lived regen locks safely."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assistant_message_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            conversation_id INTEGER NOT NULL,
            assistant_message_id INTEGER NOT NULL,
            rating TEXT NOT NULL CHECK (rating IN ('good', 'bad')),
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, assistant_message_id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (conversation_id) REFERENCES conversations(id),
            FOREIGN KEY (assistant_message_id) REFERENCES chats(id)
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_assistant_feedback_conversation_user
        ON assistant_message_feedback(conversation_id, user_id)
    """)
    # A database-backed lock prevents two workers from regenerating one row.
    # Locks are removed in request cleanup and stale locks expire defensively.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assistant_regeneration_locks (
            assistant_message_id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (assistant_message_id) REFERENCES chats(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()


def _migrate_message_attachments(cursor, conn):
    """Persist metadata plus private keys for normalized user images."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS message_attachments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id INTEGER NOT NULL,
            position INTEGER NOT NULL CHECK (position >= 0 AND position < 4),
            kind TEXT NOT NULL CHECK (kind IN ('image', 'document')),
            display_name TEXT NOT NULL,
            mime_type TEXT NOT NULL,
            byte_size INTEGER NOT NULL CHECK (byte_size >= 0),
            attachment_id TEXT,
            storage_key TEXT,
            UNIQUE(message_id, position),
            FOREIGN KEY (message_id) REFERENCES chats(id) ON DELETE CASCADE
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_message_attachments_message_position
        ON message_attachments(message_id, position)
    """)
    if not _table_has_column(cursor, "message_attachments", "attachment_id"):
        cursor.execute("ALTER TABLE message_attachments ADD COLUMN attachment_id TEXT")
    if not _table_has_column(cursor, "message_attachments", "storage_key"):
        cursor.execute("ALTER TABLE message_attachments ADD COLUMN storage_key TEXT")
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_message_attachments_attachment_id
        ON message_attachments(attachment_id)
        WHERE attachment_id IS NOT NULL
    """)
    conn.commit()


DISPLAY_NAME_MAX_LENGTH = 80
HISTORY_PAGE_SIZE_DEFAULT = 40
HISTORY_PAGE_SIZE_MAX = 50
BULK_CONVERSATION_DELETE_MAX = 100


def _migrate_users_display_name(cursor, conn):
    """Add the optional, user-owned profile name without touching old accounts."""
    if _table_has_column(cursor, "users", "display_name"):
        return

    cursor.execute("ALTER TABLE users ADD COLUMN display_name TEXT")
    conn.commit()


def _migrate_conversation_history_index(cursor, conn):
    """Keep owner-scoped history paging bounded as an account grows."""
    cursor.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_conversations_user_id_id_desc
        ON conversations(user_id, id DESC)
        """
    )
    conn.commit()


def _migrate_assistant_message_sources(cursor, conn):
    """Persist safe, normalized web-search source metadata per assistant row."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assistant_message_sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assistant_message_id INTEGER NOT NULL,
            position INTEGER NOT NULL CHECK (position >= 0),
            title TEXT NOT NULL,
            url TEXT NOT NULL,
            domain TEXT NOT NULL,
            snippet TEXT NOT NULL DEFAULT '',
            source_type TEXT NOT NULL DEFAULT 'web_search',
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(assistant_message_id, position),
            FOREIGN KEY (assistant_message_id) REFERENCES chats(id) ON DELETE CASCADE
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_assistant_message_sources_message_position
        ON assistant_message_sources(assistant_message_id, position)
    """)
    conn.commit()


def _migrate_assistant_generated_files(cursor, conn):
    """Persist only safe metadata for assistant-created downloadable files."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assistant_generated_files (
            file_id TEXT PRIMARY KEY,
            assistant_message_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            display_name TEXT NOT NULL,
            mime_type TEXT NOT NULL CHECK (mime_type = 'application/pdf'),
            storage_key TEXT NOT NULL UNIQUE,
            byte_size INTEGER NOT NULL CHECK (byte_size >= 0),
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (assistant_message_id) REFERENCES chats(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_assistant_generated_files_message
        ON assistant_generated_files(assistant_message_id)
    """)
    conn.commit()


def _migrate_selected_message_contexts(cursor, conn):
    """Persist one user-selected assistant excerpt per user message."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS selected_message_contexts (
            user_message_id INTEGER PRIMARY KEY,
            source_assistant_message_id INTEGER NOT NULL,
            selected_text TEXT NOT NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_message_id) REFERENCES chats(id) ON DELETE CASCADE,
            FOREIGN KEY (source_assistant_message_id) REFERENCES chats(id)
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_selected_message_contexts_source
        ON selected_message_contexts(source_assistant_message_id)
    """)
    if not _table_has_column(cursor, "selected_message_contexts", "choice_ids_json"):
        cursor.execute("ALTER TABLE selected_message_contexts ADD COLUMN choice_ids_json TEXT")
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_selected_contexts_once_per_choice_group
        ON selected_message_contexts(source_assistant_message_id) WHERE choice_ids_json IS NOT NULL
    """)
    conn.commit()


def _migrate_user_preferences(cursor, conn):
    """Create one safe, server-owned preference row for every user on demand."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_preferences (
            user_id INTEGER PRIMARY KEY,
            send_with_enter INTEGER NOT NULL DEFAULT 1
                CHECK (send_with_enter IN (0, 1)),
            confirm_chat_delete INTEGER NOT NULL DEFAULT 1
                CHECK (confirm_chat_delete IN (0, 1)),
            auto_scroll_latest INTEGER NOT NULL DEFAULT 1
                CHECK (auto_scroll_latest IN (0, 1)),
            think_enabled INTEGER NOT NULL DEFAULT 0
                CHECK (think_enabled IN (0, 1)),
            deep_research_enabled INTEGER NOT NULL DEFAULT 0
                CHECK (deep_research_enabled IN (0, 1)),
            text_size TEXT NOT NULL DEFAULT 'default'
                CHECK (text_size IN ('small', 'default', 'large')),
            icon_size TEXT NOT NULL DEFAULT 'default'
                CHECK (icon_size IN ('small', 'default', 'large')),
            response_style TEXT NOT NULL DEFAULT 'default'
                CHECK (response_style IN ('default', 'concise', 'professional', 'friendly', 'technical')),
            desktop_topbar_mode TEXT NOT NULL DEFAULT 'normal'
                CHECK (desktop_topbar_mode IN ('normal', 'compact', 'hidden')),
            mobile_topbar_visible INTEGER NOT NULL DEFAULT 1
                CHECK (mobile_topbar_visible IN (0, 1)),
            desktop_topbar_height INTEGER NOT NULL DEFAULT 48
                CHECK (desktop_topbar_height BETWEEN 32 AND 96),
            desktop_sidebar_mode TEXT NOT NULL DEFAULT 'normal'
                CHECK (desktop_sidebar_mode IN ('normal', 'hidden')),
            desktop_sidebar_width INTEGER NOT NULL DEFAULT 300
                CHECK (desktop_sidebar_width BETWEEN 72 AND 440),
            composer_mode TEXT NOT NULL DEFAULT 'normal'
                CHECK (composer_mode IN ('normal', 'compact')),
            voice_profile TEXT NOT NULL DEFAULT 'female'
                CHECK (voice_profile IN ('female', 'male')),
            voice_fallback_mode TEXT NOT NULL DEFAULT 'browser'
                CHECK (voice_fallback_mode IN ('browser', 'text_only')),
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    if not _table_has_column(cursor, "user_preferences", "think_enabled"):
        cursor.execute(
            "ALTER TABLE user_preferences ADD COLUMN think_enabled INTEGER NOT NULL DEFAULT 0"
        )
    if not _table_has_column(cursor, "user_preferences", "deep_research_enabled"):
        cursor.execute(
            "ALTER TABLE user_preferences ADD COLUMN deep_research_enabled INTEGER NOT NULL DEFAULT 0"
        )
    if not _table_has_column(cursor, "user_preferences", "text_size"):
        cursor.execute(
            "ALTER TABLE user_preferences ADD COLUMN text_size TEXT NOT NULL DEFAULT 'default'"
        )
    if not _table_has_column(cursor, "user_preferences", "icon_size"):
        cursor.execute(
            "ALTER TABLE user_preferences ADD COLUMN icon_size TEXT NOT NULL DEFAULT 'default'"
        )
    if not _table_has_column(cursor, "user_preferences", "response_style"):
        cursor.execute(
            "ALTER TABLE user_preferences ADD COLUMN response_style TEXT NOT NULL DEFAULT 'default'"
        )
    if not _table_has_column(cursor, "user_preferences", "desktop_topbar_mode"):
        cursor.execute(
            "ALTER TABLE user_preferences ADD COLUMN desktop_topbar_mode TEXT NOT NULL DEFAULT 'normal' "
            "CHECK (desktop_topbar_mode IN ('normal', 'compact', 'hidden'))"
        )
    if not _table_has_column(cursor, "user_preferences", "mobile_topbar_visible"):
        cursor.execute(
            "ALTER TABLE user_preferences ADD COLUMN mobile_topbar_visible INTEGER NOT NULL DEFAULT 1 "
            "CHECK (mobile_topbar_visible IN (0, 1))"
        )
    if not _table_has_column(cursor, "user_preferences", "desktop_topbar_height"):
        cursor.execute(
            "ALTER TABLE user_preferences ADD COLUMN desktop_topbar_height INTEGER NOT NULL DEFAULT 48 "
            "CHECK (desktop_topbar_height BETWEEN 32 AND 96)"
        )
    if not _table_has_column(cursor, "user_preferences", "desktop_sidebar_mode"):
        cursor.execute(
            "ALTER TABLE user_preferences ADD COLUMN desktop_sidebar_mode TEXT NOT NULL DEFAULT 'normal' "
            "CHECK (desktop_sidebar_mode IN ('normal', 'hidden'))"
        )
    if not _table_has_column(cursor, "user_preferences", "desktop_sidebar_width"):
        cursor.execute(
            "ALTER TABLE user_preferences ADD COLUMN desktop_sidebar_width INTEGER NOT NULL DEFAULT 300 "
            "CHECK (desktop_sidebar_width BETWEEN 72 AND 440)"
        )
    if not _table_has_column(cursor, "user_preferences", "composer_mode"):
        cursor.execute(
            "ALTER TABLE user_preferences ADD COLUMN composer_mode TEXT NOT NULL DEFAULT 'normal' "
            "CHECK (composer_mode IN ('normal', 'compact'))"
        )
    if not _table_has_column(cursor, "user_preferences", "voice_profile"):
        cursor.execute(
            "ALTER TABLE user_preferences ADD COLUMN voice_profile TEXT NOT NULL DEFAULT 'female' "
            "CHECK (voice_profile IN ('female', 'male'))"
        )
    if not _table_has_column(cursor, "user_preferences", "voice_fallback_mode"):
        cursor.execute(
            "ALTER TABLE user_preferences ADD COLUMN voice_fallback_mode TEXT NOT NULL DEFAULT 'browser' "
            "CHECK (voice_fallback_mode IN ('browser', 'text_only'))"
        )
    conn.commit()


def _migrate_user_subscriptions(cursor, conn):
    """Create one payment-neutral current subscription state per user."""
    plan_codes = ", ".join(repr(code) for code in PLAN_CODES)
    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS user_subscriptions (
            user_id INTEGER PRIMARY KEY,
            plan_code TEXT NOT NULL DEFAULT 'free'
                CHECK (plan_code IN ({plan_codes})),
            status TEXT NOT NULL DEFAULT 'active'
                CHECK (status IN ('active')),
            payment_verified INTEGER NOT NULL DEFAULT 0
                CHECK (payment_verified IN (0, 1)),
            selection_source TEXT NOT NULL DEFAULT 'default'
                CHECK (selection_source IN ('default', 'manual_test')),
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_user_subscriptions_plan_code
        ON user_subscriptions(plan_code)
    """)
    conn.commit()


def _migrate_media_generation(cursor, conn):
    """Create durable, metadata-only media job records; never store media bytes."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS media_generation_jobs (
            job_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            conversation_id INTEGER,
            generation_type TEXT NOT NULL CHECK (generation_type IN ('image', 'video', 'video_with_voice', 'voice')),
            request_config_json TEXT NOT NULL,
            provider TEXT NOT NULL,
            model_id TEXT,
            execution_mode TEXT NOT NULL,
            provider_job_id TEXT,
            status TEXT NOT NULL CHECK (status IN ('queued', 'submitted', 'processing', 'completed', 'failed', 'cancelled')),
            progress INTEGER CHECK (progress IS NULL OR (progress >= 0 AND progress <= 100)),
            error_code TEXT,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE SET NULL
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_media_generation_jobs_user_created
        ON media_generation_jobs(user_id, created_at DESC)
    """)
    if not _table_has_column(cursor, "media_generation_jobs", "model_id"):
        cursor.execute("ALTER TABLE media_generation_jobs ADD COLUMN model_id TEXT")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS media_artifacts (
            artifact_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            job_id TEXT NOT NULL,
            artifact_type TEXT NOT NULL CHECK (artifact_type IN ('image', 'video', 'audio')),
            mime_type TEXT NOT NULL,
            storage_key TEXT NOT NULL,
            byte_size INTEGER CHECK (byte_size IS NULL OR byte_size >= 0),
            width INTEGER CHECK (width IS NULL OR width > 0),
            height INTEGER CHECK (height IS NULL OR height > 0),
            duration_seconds REAL CHECK (duration_seconds IS NULL OR duration_seconds >= 0),
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (job_id) REFERENCES media_generation_jobs(job_id) ON DELETE CASCADE
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_media_artifacts_job_id
        ON media_artifacts(job_id)
    """)
    conn.commit()


def _migrate_reminders(cursor, conn):
    """Create owner-scoped scheduled reminder records for the SQLite backend.

    Open clients atomically claim due rows. No process-local Flask scheduler is
    started, which keeps multi-worker deployments from double-firing timers.
    """
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL CHECK (length(title) >= 1 AND length(title) <= 160),
            scheduled_for TEXT NOT NULL,
            timezone TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'scheduled'
                CHECK (status IN ('scheduled', 'cancelled')),
            enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
            triggered_at TEXT,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    if not _table_has_column(cursor, "reminders", "enabled"):
        cursor.execute("ALTER TABLE reminders ADD COLUMN enabled INTEGER NOT NULL DEFAULT 1")
    if not _table_has_column(cursor, "reminders", "triggered_at"):
        cursor.execute("ALTER TABLE reminders ADD COLUMN triggered_at TEXT")
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_reminders_user_status_scheduled
        ON reminders(user_id, status, scheduled_for, id)
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_reminders_due
        ON reminders(status, scheduled_for, id)
    """)
    conn.commit()


def _migrate_assistant_message_widgets(cursor, conn):
    """Attach one validated structured utility widget to an assistant row."""
    cursor.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'assistant_message_widgets'")
    existing = cursor.fetchone()
    if existing and "calendar" not in (existing[0] or "").lower():
        cursor.execute("ALTER TABLE assistant_message_widgets RENAME TO assistant_message_widgets_legacy")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assistant_message_widgets (
            assistant_message_id INTEGER PRIMARY KEY,
            widget_type TEXT NOT NULL CHECK (widget_type IN ('clock', 'timer', 'reminder', 'calendar')),
            data_json TEXT NOT NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (assistant_message_id) REFERENCES chats(id) ON DELETE CASCADE
        )
    """)
    if existing and "calendar" not in (existing[0] or "").lower():
        cursor.execute("""
            INSERT INTO assistant_message_widgets (assistant_message_id, widget_type, data_json, created_at)
            SELECT assistant_message_id, widget_type, data_json, created_at
            FROM assistant_message_widgets_legacy
        """)
        cursor.execute("DROP TABLE assistant_message_widgets_legacy")
    conn.commit()


def _migrate_tasks(cursor, conn):
    """Create local owner-scoped task tracking; notifications remain external."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL CHECK (length(title) >= 1 AND length(title) <= 160),
            due_at TEXT,
            timezone TEXT,
            status TEXT NOT NULL DEFAULT 'open'
                CHECK (status IN ('open', 'completed', 'cancelled')),
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_tasks_user_status_due
        ON tasks(user_id, status, due_at, id)
    """)
    conn.commit()


def _migrate_realtime_voice_turns(cursor, conn):
    """Track completed Realtime turns so browser retries cannot duplicate chat rows."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS realtime_voice_turns (
            turn_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            conversation_id INTEGER NOT NULL,
            response_id TEXT,
            user_message_id INTEGER,
            assistant_message_id INTEGER,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
            FOREIGN KEY (user_message_id) REFERENCES chats(id) ON DELETE CASCADE,
            FOREIGN KEY (assistant_message_id) REFERENCES chats(id) ON DELETE CASCADE
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_realtime_voice_turns_user_conversation
        ON realtime_voice_turns(user_id, conversation_id, created_at)
    """)
    conn.commit()


def init_db():
    if DATABASE_BACKEND == "postgresql":
        conn = connect_db()
        try:
            initialize_postgresql_schema(conn)
        finally:
            conn.close()
        # PostgreSQL DDL is complete above; this seeds the same bounded admin
        # roles/settings metadata as SQLite without running SQLite DDL.
        from services.admin_repository import migrate_admin_schema
        migrate_admin_schema()
        return

    print("INIT DB CALLED")
    ensure_database_directory()

    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")

    # Conversations Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            user_id INTEGER REFERENCES users(id)
        )
    """)
        # Users Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            username TEXT NOT NULL,

            email TEXT UNIQUE NOT NULL,

            password TEXT NOT NULL,

            display_name TEXT,

            role TEXT DEFAULT 'user',

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        )
    """)

    # Messages Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
        )
    """)

    _migrate_conversations_user_id(cursor, conn)
    _migrate_users_google_sub(cursor, conn)
    _migrate_users_consent(cursor, conn)
    _migrate_users_display_name(cursor, conn)
    _migrate_conversation_history_index(cursor, conn)
    _migrate_conversations_pin_tag(cursor, conn)
    _migrate_conversation_title_state(cursor, conn)
    _migrate_assistant_message_feedback(cursor, conn)
    _migrate_message_attachments(cursor, conn)
    _migrate_assistant_message_sources(cursor, conn)
    _migrate_assistant_generated_files(cursor, conn)
    _migrate_selected_message_contexts(cursor, conn)
    _migrate_user_preferences(cursor, conn)
    _migrate_user_subscriptions(cursor, conn)
    _migrate_media_generation(cursor, conn)
    _migrate_reminders(cursor, conn)
    _migrate_assistant_message_widgets(cursor, conn)
    _migrate_tasks(cursor, conn)
    _migrate_realtime_voice_turns(cursor, conn)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rate_limits (
            bucket TEXT PRIMARY KEY,
            window_start INTEGER NOT NULL,
            hit_count INTEGER NOT NULL
        )
    """)

    conn.commit()
    conn.close()

    # Keep dashboard-specific schema work outside the core chat repository.
    # The lazy import avoids a module cycle while retaining init_db as the
    # single idempotent migration entry point used by tests and deployments.
    from services.admin_repository import migrate_admin_schema
    migrate_admin_schema()


# ==========================================================
# LOCAL REMINDERS (open-app polling; no server background scheduler)
# ==========================================================

def _reminder_payload(row):
    if row is None:
        return None
    return {
        "id": int(row["id"]),
        "title": row["title"],
        "scheduled_for": row["scheduled_for"],
        "timezone": row["timezone"],
        "status": row["status"],
        "enabled": bool(row["enabled"]),
        "triggered_at": row["triggered_at"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_reminder(user_id, title, scheduled_for, timezone_name):
    """Persist one already-validated reminder for its authenticated owner."""
    if user_id is None:
        raise ValueError("user_id is required")
    scheduled_utc = scheduled_for.astimezone(timezone.utc)
    serialized_schedule = scheduled_utc.isoformat().replace("+00:00", "Z")
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(
            """
            INSERT INTO reminders (user_id, title, scheduled_for, timezone)
            VALUES (?, ?, ?, ?)
            """,
            (int(user_id), title, serialized_schedule, timezone_name),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM reminders WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return _reminder_payload(row)
    finally:
        conn.close()


def list_owned_reminders(user_id, include_cancelled=False):
    if user_id is None:
        raise ValueError("user_id is required")
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        if include_cancelled:
            rows = conn.execute(
                "SELECT * FROM reminders WHERE user_id = ? ORDER BY scheduled_for, id",
                (int(user_id),),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM reminders WHERE user_id = ? AND status = 'scheduled' ORDER BY scheduled_for, id",
                (int(user_id),),
            ).fetchall()
        return [_reminder_payload(row) for row in rows]
    finally:
        conn.close()


def get_owned_reminder(user_id, reminder_id):
    if user_id is None:
        raise ValueError("user_id is required")
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT * FROM reminders WHERE id = ? AND user_id = ?",
            (int(reminder_id), int(user_id)),
        ).fetchone()
        return _reminder_payload(row)
    finally:
        conn.close()


def update_owned_reminder(user_id, reminder_id, *, title=None, scheduled_for=None, timezone_name=None, enabled=None):
    """Update only an owned scheduled reminder and reset delivery after rescheduling."""
    if user_id is None:
        raise ValueError("user_id is required")
    changes = []
    values = []
    if title is not None:
        changes.append("title = ?")
        values.append(title)
    if scheduled_for is not None:
        serialized_schedule = scheduled_for.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        changes.extend(("scheduled_for = ?", "triggered_at = NULL"))
        values.append(serialized_schedule)
    if timezone_name is not None:
        changes.append("timezone = ?")
        values.append(timezone_name)
    if enabled is not None:
        changes.append("enabled = ?")
        values.append(1 if enabled else 0)
    if not changes:
        raise ValueError("no reminder updates")
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(
            f"UPDATE reminders SET {', '.join(changes)}, updated_at = CURRENT_TIMESTAMP "
            "WHERE id = ? AND user_id = ? AND status = 'scheduled'",
            (*values, int(reminder_id), int(user_id)),
        )
        conn.commit()
        if cursor.rowcount != 1:
            return None
        row = conn.execute(
            "SELECT * FROM reminders WHERE id = ? AND user_id = ?",
            (int(reminder_id), int(user_id)),
        ).fetchone()
        return _reminder_payload(row)
    finally:
        conn.close()


def cancel_owned_reminder(user_id, reminder_id):
    if user_id is None:
        raise ValueError("user_id is required")
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(
            """
            UPDATE reminders
            SET status = 'cancelled', updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ? AND status = 'scheduled'
            """,
            (int(reminder_id), int(user_id)),
        )
        conn.commit()
        if cursor.rowcount != 1:
            return None
        row = conn.execute("SELECT * FROM reminders WHERE id = ? AND user_id = ?", (int(reminder_id), int(user_id))).fetchone()
        return _reminder_payload(row)
    finally:
        conn.close()


def get_due_owned_reminders(user_id, now_utc=None):
    """Atomically claim due reminders for one owner so each triggers once."""
    if user_id is None:
        raise ValueError("user_id is required")
    reference = now_utc or datetime.now(timezone.utc)
    serialized_reference = reference.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("BEGIN IMMEDIATE")
        rows = conn.execute(
            """
            SELECT * FROM reminders
            WHERE user_id = ? AND status = 'scheduled' AND enabled = 1
              AND triggered_at IS NULL AND scheduled_for <= ?
            ORDER BY scheduled_for, id
            LIMIT 50
            """,
            (int(user_id), serialized_reference),
        ).fetchall()
        candidate_ids = [int(row["id"]) for row in rows]
        if not candidate_ids:
            conn.commit()
            return []
        reminder_ids = []
        for reminder_id in candidate_ids:
            claimed = conn.execute(
                "UPDATE reminders SET triggered_at = ?, updated_at = CURRENT_TIMESTAMP "
                "WHERE user_id = ? AND id = ? AND status = 'scheduled' "
                "AND enabled = 1 AND triggered_at IS NULL",
                (serialized_reference, int(user_id), reminder_id),
            )
            if claimed.rowcount == 1:
                reminder_ids.append(reminder_id)
        if not reminder_ids:
            conn.commit()
            return []
        placeholders = ", ".join("?" for _ in reminder_ids)
        claimed = conn.execute(
            f"SELECT * FROM reminders WHERE user_id = ? AND id IN ({placeholders}) ORDER BY scheduled_for, id",
            (int(user_id), *reminder_ids),
        ).fetchall()
        conn.commit()
        return [_reminder_payload(row) for row in claimed]
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ==========================================================
# LOCAL TASKS (tracking only; proactive notification external)
# ==========================================================

def _task_payload(row):
    return None if row is None else {
        "id": int(row["id"]), "title": row["title"], "due_at": row["due_at"],
        "timezone": row["timezone"], "status": row["status"],
        "created_at": row["created_at"], "updated_at": row["updated_at"],
    }


def create_task(user_id, title, due_at=None, timezone_name=None):
    conn = connect_db(); conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(
            "INSERT INTO tasks (user_id, title, due_at, timezone) VALUES (?, ?, ?, ?)",
            (int(user_id), title, due_at, timezone_name),
        ); conn.commit()
        return _task_payload(conn.execute("SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)).fetchone())
    finally: conn.close()


def list_owned_tasks(user_id, include_closed=False):
    conn = connect_db(); conn.row_factory = sqlite3.Row
    try:
        query = "SELECT * FROM tasks WHERE user_id = ?"
        if not include_closed: query += " AND status = 'open'"
        rows = conn.execute(query + " ORDER BY due_at IS NULL, due_at, id", (int(user_id),)).fetchall()
        return [_task_payload(row) for row in rows]
    finally: conn.close()


def get_owned_task(user_id, task_id):
    conn = connect_db(); conn.row_factory = sqlite3.Row
    try: return _task_payload(conn.execute("SELECT * FROM tasks WHERE id = ? AND user_id = ?", (int(task_id), int(user_id))).fetchone())
    finally: conn.close()


def update_owned_task(user_id, task_id, updates):
    allowed = {"title", "due_at", "timezone", "status"}
    if not updates or set(updates) - allowed: raise ValueError("unsupported task update")
    assignments = ", ".join(f"{key} = ?" for key in updates)
    conn = connect_db(); conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(f"UPDATE tasks SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND user_id = ?", (*updates.values(), int(task_id), int(user_id)))
        conn.commit()
        if cursor.rowcount != 1: return None
        return get_owned_task(user_id, task_id)
    finally: conn.close()


def delete_owned_task(user_id, task_id):
    conn = connect_db()
    try:
        cursor = conn.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (int(task_id), int(user_id)))
        conn.commit(); return cursor.rowcount == 1
    finally: conn.close()


# ==========================================================
# MEDIA GENERATION JOBS
# ==========================================================

def _media_job_row(row):
    if row is None:
        return None
    result = dict(row)
    try:
        result["request"] = json.loads(result.pop("request_config_json"))
    except (TypeError, ValueError):
        result["request"] = {}
    result["progress"] = result.get("progress")
    return result


def create_media_generation_job(user_id, conversation_id, generation_type, request_config, provider, model_id, execution_mode):
    job_id = uuid.uuid4().hex
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(
            """
            INSERT INTO media_generation_jobs
            (job_id, user_id, conversation_id, generation_type, request_config_json, provider, model_id, execution_mode, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'queued')
            """,
            (job_id, int(user_id), conversation_id, generation_type,
             json.dumps(request_config, separators=(",", ":")), provider,
             str(model_id or "")[:160] or None, execution_mode),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM media_generation_jobs WHERE job_id = ?", (job_id,)).fetchone()
        return _media_job_row(row)
    finally:
        conn.close()


def get_media_generation_job(job_id):
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute("SELECT * FROM media_generation_jobs WHERE job_id = ?", (str(job_id),)).fetchone()
        return _media_job_row(row)
    finally:
        conn.close()


def update_media_generation_job(job_id, *, status=None, provider_job_id=None, progress=None, error_code=None):
    changes = []
    values = []
    if status is not None:
        changes.append("status = ?")
        values.append(status)
        if status == "completed":
            changes.append("completed_at = CURRENT_TIMESTAMP")
    if provider_job_id is not None:
        changes.append("provider_job_id = ?")
        values.append(str(provider_job_id)[:200])
    if progress is not None:
        changes.append("progress = ?")
        values.append(max(0, min(int(progress), 100)))
    if error_code is not None:
        changes.append("error_code = ?")
        values.append(str(error_code)[:64])
    if not changes:
        return get_media_generation_job(job_id)
    changes.append("updated_at = CURRENT_TIMESTAMP")
    conn = connect_db()
    try:
        conn.execute(
            f"UPDATE media_generation_jobs SET {', '.join(changes)} WHERE job_id = ?",
            (*values, str(job_id)),
        )
        conn.commit()
    finally:
        conn.close()
    return get_media_generation_job(job_id)


def add_media_artifact(job_id, artifact):
    job = get_media_generation_job(job_id)
    if job is None:
        raise ValueError("Unknown media generation job")
    artifact_id = uuid.uuid4().hex
    conn = connect_db()
    try:
        conn.execute(
            """
            INSERT INTO media_artifacts
            (artifact_id, user_id, job_id, artifact_type, mime_type, storage_key, byte_size, width, height, duration_seconds)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (artifact_id, job["user_id"], str(job_id), artifact.artifact_type,
             artifact.mime_type, artifact.storage_key, artifact.byte_size,
             artifact.width, artifact.height, artifact.duration_seconds),
        )
        conn.commit()
    finally:
        conn.close()
    return artifact_id


def list_media_artifacts(job_id):
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """SELECT artifact_id, artifact_type, mime_type, storage_key, byte_size,
                      width, height, duration_seconds, created_at
               FROM media_artifacts WHERE job_id = ? ORDER BY created_at, artifact_id""",
            (str(job_id),),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def media_artifact_belongs_to_user(artifact_id, user_id):
    conn = connect_db()
    try:
        row = conn.execute(
            "SELECT 1 FROM media_artifacts WHERE artifact_id = ? AND user_id = ?",
            (str(artifact_id), int(user_id)),
        ).fetchone()
        return row is not None
    finally:
        conn.close()


def get_first_admin_user_id():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM users WHERE role IN ('superadmin', 'admin') ORDER BY id LIMIT 1"
    )

    row = cursor.fetchone()
    conn.close()

    if row:
        return row[0]

    return None


def create_conversation(user_id, title="New Chat"):
    if user_id is None:
        raise ValueError("user_id is required")

    conn = connect_db()
    cursor = conn.cursor()

    insert_sql = "INSERT INTO conversations (title, user_id) VALUES (?, ?)"
    if DATABASE_BACKEND == "postgresql":
        insert_sql += " RETURNING id"
    cursor.execute(insert_sql, (title, user_id))

    conversation_id = (
        inserted_id_from_returning(cursor)
        if DATABASE_BACKEND == "postgresql"
        else inserted_id_from_sqlite(cursor)
    )

    cursor.execute(
        """
        INSERT INTO conversation_title_state (conversation_id, user_id, source)
        VALUES (?, ?, 'automatic')
        """,
        (conversation_id, user_id),
    )

    conn.commit()
    conn.close()

    return conversation_id


def get_latest_conversation(user_id):
    if user_id is None:
        raise ValueError("user_id is required")

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id FROM conversations
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (user_id,)
    )

    row = cursor.fetchone()

    conn.close()

    if row:
        return row[0]

    return create_conversation(user_id)


def save_message(conversation_id, role, message):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO chats (conversation_id, role, message, created_at)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        """,
        (conversation_id, role, message)
    )

    message_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return message_id


def owned_assistant_text(user_id, conversation_id, message_id):
    conn = connect_db()
    try:
        row = conn.execute(
            """SELECT chats.message FROM chats JOIN conversations ON conversations.id = chats.conversation_id
               WHERE chats.id = ? AND chats.role = 'assistant' AND conversations.id = ? AND conversations.user_id = ?""",
            (message_id, conversation_id, user_id),
        ).fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def save_option_continuation(user_id, conversation_id, message, selection, source_text):
    """Save the user turn and its choice IDs together, once per group."""
    conn = connect_db()
    backend = DATABASE_BACKEND
    placeholder = "%s" if backend == "postgresql" else "?"
    try:
        with write_transaction(conn, backend):
            source = conn.execute(
                f"""SELECT chats.message FROM chats JOIN conversations ON conversations.id = chats.conversation_id
                    WHERE chats.id = {placeholder} AND chats.role = 'assistant'
                      AND conversations.id = {placeholder} AND conversations.user_id = {placeholder}"""
                + (" FOR UPDATE OF chats" if backend == "postgresql" else ""),
                (selection["message_id"], conversation_id, user_id),
            ).fetchone()
            if not source or source[0] != source_text:
                raise PermissionError("The options have changed. Reopen this conversation.")
            duplicate = conn.execute(
                f"""SELECT 1 FROM selected_message_contexts
                    WHERE source_assistant_message_id = {placeholder} AND choice_ids_json IS NOT NULL""",
                (selection["message_id"],),
            ).fetchone()
            if duplicate:
                return None
            cursor = conn.execute(
                f"""INSERT INTO chats (conversation_id, role, message, created_at)
                    VALUES ({placeholder}, 'user', {placeholder}, CURRENT_TIMESTAMP)"""
                + (" RETURNING id" if backend == "postgresql" else ""),
                (conversation_id, message),
            )
            message_id = inserted_id_from_returning(cursor) if backend == "postgresql" else inserted_id_from_sqlite(cursor)
            conn.execute(
                f"""INSERT INTO selected_message_contexts
                    (user_message_id, source_assistant_message_id, selected_text, choice_ids_json)
                    VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder})""",
                (message_id, selection["message_id"], selection["text"], json.dumps(
                    {key: selection[key] for key in ('choice_ids', 'values', 'custom_text') if key in selection}
                    if 'values' in selection or 'custom_text' in selection else selection['choice_ids']
                )),
            )
            return message_id
    finally:
        conn.close()


def persist_realtime_voice_turn(
    user_id, conversation_id, turn_id, response_id, user_message, assistant_message
):
    """Persist one completed audio turn atomically and idempotently."""
    conn = connect_db()
    try:
        backend = DATABASE_BACKEND
        placeholder = "%s" if backend == "postgresql" else "?"
        with write_transaction(conn, backend):
            ownership = conn.execute(
                f"SELECT id FROM conversations WHERE id = {placeholder} AND user_id = {placeholder}",
                (int(conversation_id), int(user_id)),
            ).fetchone()
            if ownership is None:
                raise ValueError("conversation does not belong to user")

            marker_sql = f"""
                INSERT INTO realtime_voice_turns
                    (turn_id, user_id, conversation_id, response_id)
                VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder})
                ON CONFLICT(turn_id) DO NOTHING
            """
            if backend == "postgresql":
                marker_sql += " RETURNING turn_id"
            marker_cursor = conn.execute(
                marker_sql,
                (turn_id, int(user_id), int(conversation_id), response_id),
            )
            inserted = (
                marker_cursor.fetchone() is not None
                if backend == "postgresql"
                else marker_cursor.rowcount == 1
            )
            if not inserted:
                row = conn.execute(
                    f"""
                    SELECT user_message_id, assistant_message_id
                    FROM realtime_voice_turns
                    WHERE turn_id = {placeholder} AND user_id = {placeholder}
                        AND conversation_id = {placeholder}
                    """,
                    (turn_id, int(user_id), int(conversation_id)),
                ).fetchone()
                if row is None or row[0] is None or row[1] is None:
                    raise ValueError("realtime turn is not available")
                return {
                    "user_message_id": int(row[0]),
                    "assistant_message_id": int(row[1]),
                    "idempotent": True,
                }

            chat_sql = f"""
                INSERT INTO chats (conversation_id, role, message, created_at)
                VALUES ({placeholder}, {placeholder}, {placeholder}, CURRENT_TIMESTAMP)
            """
            if backend == "postgresql":
                chat_sql += " RETURNING id"
            user_cursor = conn.execute(
                chat_sql,
                (int(conversation_id), "user", user_message),
            )
            user_message_id = (
                inserted_id_from_returning(user_cursor)
                if backend == "postgresql"
                else inserted_id_from_sqlite(user_cursor)
            )
            assistant_cursor = conn.execute(
                chat_sql,
                (int(conversation_id), "assistant", assistant_message),
            )
            assistant_message_id = (
                inserted_id_from_returning(assistant_cursor)
                if backend == "postgresql"
                else inserted_id_from_sqlite(assistant_cursor)
            )
            updated = conn.execute(
                f"""
                UPDATE realtime_voice_turns
                SET user_message_id = {placeholder}, assistant_message_id = {placeholder}
                WHERE turn_id = {placeholder} AND user_id = {placeholder}
                    AND conversation_id = {placeholder}
                """,
                (
                    user_message_id,
                    assistant_message_id,
                    turn_id,
                    int(user_id),
                    int(conversation_id),
                ),
            )
            if updated.rowcount != 1:
                raise RuntimeError("realtime turn marker update failed")
            return {
                "user_message_id": int(user_message_id),
                "assistant_message_id": int(assistant_message_id),
                "idempotent": False,
            }
    finally:
        conn.close()


def save_assistant_message_widget(assistant_message_id, widget):
    """Persist one small, typed widget contract for an assistant message."""
    if not isinstance(widget, dict) or set(widget) != {"type", "data"}:
        raise ValueError("invalid widget contract")
    widget_type = widget.get("type")
    if widget_type not in {"clock", "timer", "reminder", "calendar"} or not isinstance(widget.get("data"), dict):
        raise ValueError("invalid widget contract")
    encoded = json.dumps(widget["data"], ensure_ascii=False, separators=(",", ":"))
    if len(encoded) > 8192:
        raise ValueError("widget data is too large")
    conn = connect_db()
    try:
        conn.execute(
            """
            INSERT INTO assistant_message_widgets (assistant_message_id, widget_type, data_json)
            VALUES (?, ?, ?)
            ON CONFLICT(assistant_message_id) DO UPDATE SET
                widget_type = excluded.widget_type,
                data_json = excluded.data_json
            """,
            (int(assistant_message_id), widget_type, encoded),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def assistant_message_belongs_to_user(user_id, conversation_id, message_id):
    """Return whether a source assistant row belongs to this user and chat."""
    conn = connect_db()
    try:
        row = conn.execute(
            """
            SELECT chats.id
            FROM chats
            JOIN conversations ON conversations.id = chats.conversation_id
            WHERE chats.id = ?
              AND chats.conversation_id = ?
              AND chats.role = 'assistant'
              AND conversations.user_id = ?
            """,
            (int(message_id), int(conversation_id), int(user_id)),
        ).fetchone()
        return row is not None
    finally:
        conn.close()


def save_selected_message_context(user_message_id, source_assistant_message_id, selected_text):
    """Attach immutable plain-text selection metadata to one user message."""
    conn = connect_db()
    try:
        conn.execute(
            """
            INSERT OR IGNORE INTO selected_message_contexts
                (user_message_id, source_assistant_message_id, selected_text)
            VALUES (?, ?, ?)
            """,
            (int(user_message_id), int(source_assistant_message_id), selected_text),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def save_message_attachments(message_id, attachments, stored_images=None):
    """Insert attachment metadata and private image storage references."""
    if not attachments:
        return

    conn = connect_db()
    try:
        cursor = conn.cursor()
        for attachment in attachments:
            if hasattr(attachment, "metadata"):
                attachment = attachment.metadata()
            else:
                attachment = dict(attachment)
            image_storage = (stored_images or {}).get(int(attachment["position"]))
            cursor.execute(
                """
                INSERT OR IGNORE INTO message_attachments
                    (message_id, position, kind, display_name, mime_type, byte_size, attachment_id, storage_key)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(message_id),
                    int(attachment["position"]),
                    attachment["kind"],
                    attachment["display_name"],
                    (image_storage or {}).get("mime_type", attachment["mime_type"]),
                    int(attachment["size"]),
                    (image_storage or {}).get("id"),
                    (image_storage or {}).get("storage_key"),
                ),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def save_assistant_generated_file(assistant_message_id, user_id, generated_file):
    """Attach one generated PDF's safe metadata to its assistant message."""
    conn = connect_db()
    try:
        conn.execute(
            """
            INSERT INTO assistant_generated_files
                (file_id, assistant_message_id, user_id, display_name, mime_type, storage_key, byte_size)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(generated_file["file_id"]), int(assistant_message_id), int(user_id),
                str(generated_file["display_name"])[:120], str(generated_file["mime_type"]),
                str(generated_file["storage_key"]), int(generated_file["size"]),
            ),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_generated_file_for_user(file_id, user_id):
    """Return a generated file only when the authenticated user owns it."""
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            """
            SELECT generated.file_id, generated.display_name, generated.mime_type,
                   generated.storage_key, generated.byte_size
            FROM assistant_generated_files AS generated
            JOIN chats ON chats.id = generated.assistant_message_id
            JOIN conversations ON conversations.id = chats.conversation_id
            WHERE generated.file_id = ? AND generated.user_id = ?
              AND conversations.user_id = ? AND chats.role = 'assistant'
            """,
            (str(file_id), int(user_id), int(user_id)),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_message_image_for_user(attachment_id, user_id):
    """Return a user image only when its conversation belongs to that user."""
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            """
            SELECT attachment.attachment_id, attachment.display_name,
                   attachment.mime_type, attachment.storage_key
            FROM message_attachments AS attachment
            JOIN chats ON chats.id = attachment.message_id
            JOIN conversations ON conversations.id = chats.conversation_id
            WHERE attachment.attachment_id = ?
              AND attachment.kind = 'image'
              AND conversations.user_id = ?
            """,
            (str(attachment_id), int(user_id)),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_document_context_for_user(attachment_id, user_id):
    """Owner-only normalized document text storage; never returned in chat JSON."""
    conn = connect_db()
    try:
        row = conn.execute('''SELECT attachment.storage_key FROM message_attachments AS attachment
            JOIN chats ON chats.id = attachment.message_id
            JOIN conversations ON conversations.id = chats.conversation_id
            WHERE attachment.attachment_id = ? AND attachment.kind = 'document'
            AND conversations.user_id = ?''', (str(attachment_id), int(user_id))).fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def get_latest_assistant_message(user_id, conversation_id):
    """Return the last user-owned assistant text, never provider/system data."""
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            """
            SELECT chats.id, chats.message
            FROM chats
            JOIN conversations ON conversations.id = chats.conversation_id
            WHERE chats.conversation_id = ? AND chats.role = 'assistant'
              AND conversations.user_id = ?
            ORDER BY chats.id DESC LIMIT 1
            """,
            (int(conversation_id), int(user_id)),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def replace_assistant_message_sources(assistant_message_id, sources):
    """Replace source metadata after the corresponding assistant message is saved."""
    safe_sources = []
    seen_urls = set()
    for source in sources:
        if not isinstance(source, dict):
            continue
        try:
            parsed = urlsplit(str(source.get("url") or "").strip())
        except ValueError:
            continue
        if (
            parsed.scheme.lower() not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            continue
        try:
            port = parsed.port
        except ValueError:
            continue
        host = parsed.hostname.lower()
        if ":" in host:
            host = f"[{host}]"
        if port is not None and port != {"http": 80, "https": 443}[parsed.scheme.lower()]:
            host = f"{host}:{port}"
        canonical_url = urlunsplit((
            parsed.scheme.lower(), host, parsed.path or "/",
            parsed.query, "",
        ))
        if canonical_url in seen_urls:
            continue
        seen_urls.add(canonical_url)
        safe_sources.append({
            "title": str(source.get("title") or parsed.hostname).strip()[:240] or parsed.hostname,
            "url": canonical_url[:2048],
            "domain": parsed.hostname.lower()[:253],
            "snippet": str(source.get("snippet") or "").strip()[:600],
            "source_type": str(source.get("source_type") or "web_search").strip()[:40] or "web_search",
        })

    conn = connect_db()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM assistant_message_sources WHERE assistant_message_id = ?",
            (int(assistant_message_id),),
        )
        for position, source in enumerate(safe_sources):
            cursor.execute(
                """
                INSERT INTO assistant_message_sources
                    (assistant_message_id, position, title, url, domain, snippet, source_type)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(assistant_message_id),
                    position,
                    source["title"],
                    source["url"],
                    source["domain"],
                    source.get("snippet", ""),
                    source.get("source_type", "web_search"),
                ),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_assistant_message_sources(user_id, assistant_message_id):
    """Return sources only when this assistant message belongs to the user.

    ``None`` represents an inaccessible or non-assistant message; an empty list
    is a valid older response that had no persisted search context.
    """
    conn = connect_db()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT chats.id
            FROM chats
            JOIN conversations ON conversations.id = chats.conversation_id
            WHERE chats.id = ?
              AND chats.role = 'assistant'
              AND conversations.user_id = ?
            """,
            (int(assistant_message_id), int(user_id)),
        )
        if cursor.fetchone() is None:
            return None
        cursor.execute(
            """
            SELECT title, url, domain, snippet, source_type
            FROM assistant_message_sources
            WHERE assistant_message_id = ?
            ORDER BY position, id
            """,
            (int(assistant_message_id),),
        )
        return [
            {
                "title": row[0],
                "url": row[1],
                "domain": row[2],
                "snippet": row[3],
                "type": row[4],
            }
            for row in cursor.fetchall()
        ]
    finally:
        conn.close()


def load_messages(conversation_id):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT role, message
        FROM chats
        WHERE conversation_id = ?
        ORDER BY id
        """,
        (conversation_id,)
    )

    rows = cursor.fetchall()

    conn.close()

    return rows


def load_message_records(conversation_id, user_id=None):
    """Return stable message IDs and only the requesting user's feedback."""
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if user_id is None:
        cursor.execute(
            """
            SELECT chats.id, chats.role, chats.message,
                   selected_context.source_assistant_message_id AS selected_context_message_id,
                   selected_context.selected_text AS selected_context_text,
                   selected_context.choice_ids_json AS choice_ids_json
            FROM chats
            LEFT JOIN selected_message_contexts AS selected_context
              ON selected_context.user_message_id = chats.id
            WHERE conversation_id = ?
            ORDER BY id
            """,
            (conversation_id,),
        )
    else:
        cursor.execute(
            """
            SELECT chats.id, chats.role, chats.message, feedback.rating,
                   selected_context.source_assistant_message_id AS selected_context_message_id,
                   selected_context.selected_text AS selected_context_text,
                   selected_context.choice_ids_json AS choice_ids_json
            FROM chats
            LEFT JOIN assistant_message_feedback AS feedback
              ON feedback.assistant_message_id = chats.id
             AND feedback.user_id = ?
            LEFT JOIN selected_message_contexts AS selected_context
              ON selected_context.user_message_id = chats.id
            WHERE chats.conversation_id = ?
            ORDER BY chats.id
            """,
            (user_id, conversation_id),
        )

    records = [dict(row) for row in cursor.fetchall()]
    message_ids = [record["id"] for record in records]
    attachments_by_message = {message_id: [] for message_id in message_ids}
    generated_files_by_message = {message_id: [] for message_id in message_ids}
    widgets_by_message = {}
    if message_ids:
        placeholders = ", ".join("?" for _ in message_ids)
        cursor.execute(
            f"""
            SELECT message_id, position, kind, display_name, mime_type, byte_size,
                   attachment_id
            FROM message_attachments
            WHERE message_id IN ({placeholders})
            ORDER BY message_id, position
            """,
            message_ids,
        )
        for attachment in cursor.fetchall():
            # PostgreSQL compatibility rows are mappings; iterating them yields
            # column names. Indexed access works for both SQLite and PostgreSQL.
            message_id, position, kind, display_name, mime_type, byte_size, attachment_id = (
                attachment[index] for index in range(7)
            )
            attachment_record = {
                "position": position,
                "kind": kind,
                "display_name": display_name,
                "mime_type": mime_type,
                "size": byte_size,
            }
            if attachment_id:
                attachment_record["id"] = attachment_id
            attachments_by_message[message_id].append(attachment_record)
        cursor.execute(
            f"""
            SELECT assistant_message_id, file_id, display_name, mime_type, byte_size
            FROM assistant_generated_files
            WHERE assistant_message_id IN ({placeholders})
            ORDER BY created_at, file_id
            """,
            message_ids,
        )
        for generated_file in cursor.fetchall():
            message_id, file_id, display_name, mime_type, byte_size = (
                generated_file[index] for index in range(5)
            )
            generated_files_by_message[message_id].append({
                "id": file_id,
                "display_name": display_name,
                "mime_type": mime_type,
                "size": byte_size,
            })
        cursor.execute(
            f"""
            SELECT assistant_message_id, widget_type, data_json
            FROM assistant_message_widgets
            WHERE assistant_message_id IN ({placeholders})
            """,
            message_ids,
        )
        for widget_row in cursor.fetchall():
            message_id, widget_type, data_json = (widget_row[index] for index in range(3))
            try:
                widget_data = json.loads(data_json)
            except (TypeError, ValueError):
                continue
            if widget_type in {"clock", "timer", "reminder", "calendar"} and isinstance(widget_data, dict):
                widgets_by_message[message_id] = {"type": widget_type, "data": widget_data}
    for record in records:
        choice_ids_json = record.pop("choice_ids_json")
        record["attachments"] = attachments_by_message[record["id"]]
        if generated_files_by_message[record["id"]]:
            record["generated_files"] = generated_files_by_message[record["id"]]
        if record["id"] in widgets_by_message:
            record["widget"] = widgets_by_message[record["id"]]
        if record.get("selected_context_text") is not None:
            record["selected_context"] = {
                "message_id": record.pop("selected_context_message_id"),
                "text": record.pop("selected_context_text"),
            }
            if choice_ids_json is not None:
                interaction = json.loads(choice_ids_json)
                if isinstance(interaction, dict):
                    record['selected_context'].update({key: interaction[key] for key in ('choice_ids', 'values', 'custom_text') if key in interaction})
                else:
                    record["selected_context"]["choice_ids"] = interaction
        else:
            record.pop("selected_context_message_id", None)
            record.pop("selected_context_text", None)
    conn.close()
    return records


def load_messages_before(conversation_id, before_message_id):
    """Load history before a response, excluding the response being replaced."""
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT role, message
        FROM chats
        WHERE conversation_id = ? AND id < ?
        ORDER BY id
        """,
        (conversation_id, before_message_id),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_regeneration_context(user_id, conversation_id, assistant_message_id):
    """Validate ownership and return the immediately preceding user prompt."""
    try:
        user_id = int(user_id)
        conversation_id = int(conversation_id)
        assistant_message_id = int(assistant_message_id)
    except (TypeError, ValueError):
        return None

    conn = connect_db()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT chats.id, chats.conversation_id, chats.message
        FROM chats
        JOIN conversations ON conversations.id = chats.conversation_id
        WHERE chats.id = ?
          AND chats.conversation_id = ?
          AND chats.role = 'assistant'
          AND conversations.user_id = ?
        """,
        (assistant_message_id, conversation_id, user_id),
    )
    assistant = cursor.fetchone()
    if assistant is None:
        conn.close()
        return None

    cursor.execute(
        """
        SELECT id, role, message
        FROM chats
        WHERE conversation_id = ? AND id < ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (conversation_id, assistant_message_id),
    )
    prompt = cursor.fetchone()
    conn.close()

    if prompt is None or prompt["role"] != "user":
        return None

    return {
        "assistant_message_id": assistant["id"],
        "conversation_id": assistant["conversation_id"],
        "prompt_message_id": prompt["id"],
        "prompt": prompt["message"],
    }


def replace_assistant_message(user_id, conversation_id, assistant_message_id, message):
    """Replace one owned assistant row; no history rows are inserted."""
    conn = connect_db()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE chats
            SET message = ?
            WHERE id = ?
              AND conversation_id = ?
              AND role = 'assistant'
              AND EXISTS (
                  SELECT 1 FROM conversations
                  WHERE conversations.id = chats.conversation_id
                    AND conversations.user_id = ?
              )
            """,
            (message, assistant_message_id, conversation_id, user_id),
        )
        replaced = cursor.rowcount > 0
        conn.commit()
        return replaced
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def acquire_assistant_regeneration_lock(user_id, assistant_message_id):
    """Atomically acquire a temporary regeneration lock across workers."""
    conn = connect_db()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            DELETE FROM assistant_regeneration_locks
            WHERE created_at < datetime('now', '-10 minutes')
            """
        )
        conn.commit()
        try:
            cursor.execute(
                """
                INSERT INTO assistant_regeneration_locks
                (assistant_message_id, user_id)
                VALUES (?, ?)
                """,
                (assistant_message_id, user_id),
            )
        except Exception as error:
            conn.rollback()
            if is_integrity_error(error):
                return False
            raise
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def release_assistant_regeneration_lock(assistant_message_id):
    conn = connect_db()
    try:
        conn.execute(
            """
            DELETE FROM assistant_regeneration_locks
            WHERE assistant_message_id = ?
            """,
            (assistant_message_id,),
        )
        conn.commit()
    finally:
        conn.close()


def set_assistant_message_feedback(
    user_id,
    conversation_id,
    assistant_message_id,
    rating,
):
    """Toggle/upsert a single owned rating and return the active value."""
    if rating not in {"good", "bad"}:
        raise ValueError("rating must be good or bad")
    try:
        user_id = int(user_id)
        conversation_id = int(conversation_id)
        assistant_message_id = int(assistant_message_id)
    except (TypeError, ValueError):
        return False, None

    conn = connect_db()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT chats.id
            FROM chats
            JOIN conversations ON conversations.id = chats.conversation_id
            WHERE chats.id = ?
              AND chats.conversation_id = ?
              AND chats.role = 'assistant'
              AND conversations.user_id = ?
            """,
            (assistant_message_id, conversation_id, user_id),
        )
        if cursor.fetchone() is None:
            conn.rollback()
            return False, None

        cursor.execute(
            """
            SELECT rating
            FROM assistant_message_feedback
            WHERE user_id = ? AND assistant_message_id = ?
            """,
            (user_id, assistant_message_id),
        )
        current = cursor.fetchone()
        if current and current[0] == rating:
            cursor.execute(
                """
                DELETE FROM assistant_message_feedback
                WHERE user_id = ? AND assistant_message_id = ?
                """,
                (user_id, assistant_message_id),
            )
            conn.commit()
            return True, None

        cursor.execute(
            """
            INSERT INTO assistant_message_feedback
            (user_id, conversation_id, assistant_message_id, rating)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, assistant_message_id) DO UPDATE SET
                conversation_id = excluded.conversation_id,
                rating = excluded.rating,
                updated_at = CURRENT_TIMESTAMP
            """,
            (user_id, conversation_id, assistant_message_id, rating),
        )
        conn.commit()
        return True, rating
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def clear_chat(conversation_id):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM assistant_message_feedback WHERE conversation_id = ?",
        (conversation_id,)
    )
    cursor.execute(
        """
        DELETE FROM assistant_regeneration_locks
        WHERE assistant_message_id IN (
            SELECT id FROM chats WHERE conversation_id = ?
        )
        """,
        (conversation_id,)
    )
    cursor.execute(
        "DELETE FROM assistant_message_widgets WHERE assistant_message_id IN (SELECT id FROM chats WHERE conversation_id = ?)",
        (conversation_id,),
    )
    cursor.execute(
        "DELETE FROM chats WHERE conversation_id = ?",
        (conversation_id,)
    )

    conn.commit()
    conn.close()


def delete_conversation(conversation_id, user_id):
    """Remove one conversation and its messages. Ownership is required."""
    if user_id is None:
        raise ValueError("user_id is required")

    try:
        conversation_id = int(conversation_id)
        user_id = int(user_id)
    except (TypeError, ValueError):
        return False

    return bool(delete_conversations_bulk(user_id, [conversation_id]))


def _delete_conversation_rows(cursor, conversation_ids):
    """Delete all data owned by a known set of conversations in one transaction."""
    placeholders = ", ".join("?" for _ in conversation_ids)
    message_ids_query = f"SELECT id FROM chats WHERE conversation_id IN ({placeholders})"

    cursor.execute(
        f"DELETE FROM assistant_message_feedback WHERE conversation_id IN ({placeholders})",
        conversation_ids,
    )
    cursor.execute(
        f"DELETE FROM assistant_regeneration_locks WHERE assistant_message_id IN ({message_ids_query})",
        conversation_ids,
    )
    # These tables were introduced after chats. Explicit cleanup keeps old and
    # new database migrations equally safe, including source references.
    cursor.execute(
        f"DELETE FROM selected_message_contexts WHERE user_message_id IN ({message_ids_query}) "
        f"OR source_assistant_message_id IN ({message_ids_query})",
        (*conversation_ids, *conversation_ids),
    )
    cursor.execute(
        f"DELETE FROM assistant_message_sources WHERE assistant_message_id IN ({message_ids_query})",
        conversation_ids,
    )
    cursor.execute(
        f"DELETE FROM assistant_message_widgets WHERE assistant_message_id IN ({message_ids_query})",
        conversation_ids,
    )
    cursor.execute(
        f"DELETE FROM message_attachments WHERE message_id IN ({message_ids_query})",
        conversation_ids,
    )
    cursor.execute(
        f"DELETE FROM chats WHERE conversation_id IN ({placeholders})",
        conversation_ids,
    )
    cursor.execute(
        f"DELETE FROM conversation_title_state WHERE conversation_id IN ({placeholders})",
        conversation_ids,
    )
    cursor.execute(
        f"DELETE FROM conversations WHERE id IN ({placeholders})",
        conversation_ids,
    )


def delete_conversations_bulk(user_id, conversation_ids):
    """Transactionally delete explicitly supplied, entirely owned chats only."""
    if user_id is None:
        raise ValueError("user_id is required")
    try:
        user_id = int(user_id)
        normalized_ids = list(dict.fromkeys(int(value) for value in conversation_ids))
    except (TypeError, ValueError):
        return []
    if not normalized_ids:
        return []

    conn = connect_db()
    try:
        cursor = conn.cursor()
        placeholders = ", ".join("?" for _ in normalized_ids)
        cursor.execute(
            f"SELECT id FROM conversations WHERE user_id = ? AND id IN ({placeholders})",
            (user_id, *normalized_ids),
        )
        owned_ids = {row[0] for row in cursor.fetchall()}
        if owned_ids != set(normalized_ids):
            conn.rollback()
            return []

        _delete_conversation_rows(cursor, normalized_ids)
        conn.commit()
        return normalized_ids
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_all_conversations(user_id):
    if user_id is None:
        raise ValueError("user_id is required")

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id, title, COALESCE(pinned, 0), tag
    FROM conversations
    WHERE user_id = ?
      AND (
        title != 'New Chat'
        OR EXISTS (
            SELECT 1 FROM chats WHERE chats.conversation_id = conversations.id
        )
      )
    ORDER BY COALESCE(pinned, 0) DESC, id DESC
""", (user_id,))

    data = cursor.fetchall()

    conn.close()

    return data


CONVERSATION_SEARCH_RESULT_LIMIT_DEFAULT = 12
CONVERSATION_SEARCH_RESULT_LIMIT_MAX = 20


def search_owned_conversations(user_id, query, limit=CONVERSATION_SEARCH_RESULT_LIMIT_DEFAULT):
    """Find a bounded, owner-scoped set of conversation titles.

    This deliberately does not inspect messages.  ``LOWER`` and the
    compatibility connection's parameter translation work on both supported
    database backends, while the literal LIKE escaping keeps wildcard input
    from widening the result set.
    """
    if user_id is None:
        raise ValueError("user_id is required")
    normalized_query = str(query or "").strip()
    if not normalized_query:
        return []
    bounded_limit = max(1, min(int(limit), CONVERSATION_SEARCH_RESULT_LIMIT_MAX))
    escaped_query = (
        normalized_query.replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )
    pattern = f"%{escaped_query}%"

    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT id, title
            FROM conversations
            WHERE user_id = ?
              AND title != 'New Chat'
              AND LOWER(title) LIKE LOWER(?) ESCAPE '\\'
            ORDER BY id DESC
            LIMIT ?
            """,
            (int(user_id), pattern, bounded_limit),
        ).fetchall()
        return [
            {"conversation_id": row[0], "title": row[1] or "New Chat"}
            for row in rows
        ]
    finally:
        conn.close()


def get_conversation_history(user_id, before_id=None, limit=HISTORY_PAGE_SIZE_DEFAULT):
    """Return a bounded, owner-scoped metadata page without loading messages."""
    if user_id is None:
        raise ValueError("user_id is required")
    limit = max(1, min(int(limit), HISTORY_PAGE_SIZE_MAX))
    if before_id is not None:
        before_id = int(before_id)

    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        query = """
            SELECT id, title, created_at, COALESCE(pinned, 0) AS pinned
            FROM conversations
            WHERE user_id = ?
        """
        values = [int(user_id)]
        if before_id is not None:
            query += " AND id < ?"
            values.append(before_id)
        query += " ORDER BY id DESC LIMIT ?"
        values.append(limit + 1)
        rows = [dict(row) for row in conn.execute(query, values).fetchall()]
        has_more = len(rows) > limit
        rows = rows[:limit]
        return rows, (rows[-1]["id"] if has_more and rows else None)
    finally:
        conn.close()


def update_conversation_title(conversation_id, title, user_id):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE conversations
        SET title = ?
        WHERE id = ? AND user_id = ?
    """, (title, conversation_id, user_id))

    conn.commit()
    conn.close()


SQLITE_CONVERSATION_TITLE_QUERY = "SELECT title FROM conversations WHERE id = ?"
POSTGRESQL_CONVERSATION_TITLE_QUERY = "SELECT title FROM conversations WHERE id = %s"


def _conversation_title_query(backend=None):
    """Return the explicitly reviewed dialect for this Stage 3 read path only."""
    return (
        POSTGRESQL_CONVERSATION_TITLE_QUERY
        if (DATABASE_BACKEND if backend is None else backend) == "postgresql"
        else SQLITE_CONVERSATION_TITLE_QUERY
    )


def get_conversation_title(conversation_id):

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(_conversation_title_query(), (conversation_id,))

    row = cursor.fetchone()

    conn.close()

    if row:
        return row[0]

    return None


def get_smart_title_context(user_id, conversation_id, message_limit=12):
    """Return bounded, owner-scoped title metadata and recent conversation text."""
    try:
        user_id = int(user_id)
        conversation_id = int(conversation_id)
        message_limit = max(1, min(int(message_limit), 16))
    except (TypeError, ValueError):
        return None
    conn = connect_db()
    try:
        state = conn.execute(
            """
            SELECT conversations.title, title_state.source,
                   title_state.generation_count,
                   title_state.last_context_message_id,
                   title_state.claim_token
            FROM conversation_title_state AS title_state
            JOIN conversations ON conversations.id = title_state.conversation_id
            WHERE title_state.conversation_id = ?
              AND title_state.user_id = ?
              AND conversations.user_id = ?
            """,
            (conversation_id, user_id, user_id),
        ).fetchone()
        if state is None:
            return None
        rows = conn.execute(
            """
            SELECT id, role, message
            FROM chats
            WHERE conversation_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (conversation_id, message_limit),
        ).fetchall()
        messages = [
            {"id": int(row[0]), "role": row[1], "message": row[2] or ""}
            for row in reversed(rows)
        ]
        return {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "title": state[0] or "New Chat",
            "source": state[1],
            "generation_count": int(state[2] or 0),
            "last_context_message_id": (
                int(state[3]) if state[3] is not None else None
            ),
            "claim_token": state[4],
            "last_message_id": messages[-1]["id"] if messages else None,
            "messages": messages,
        }
    finally:
        conn.close()


def claim_smart_title_generation(
    user_id, conversation_id, expected_last_message_id, claim_token,
    claim_started_at, stale_before,
):
    """Claim one current context snapshot across workers and processes."""
    conn = connect_db()
    try:
        with write_transaction(conn, DATABASE_BACKEND):
            cursor = conn.execute(
                """
                UPDATE conversation_title_state
                SET claim_token = ?, claim_started_at = ?, updated_at = CURRENT_TIMESTAMP
                WHERE conversation_id = ? AND user_id = ? AND source = 'automatic'
                  AND (claim_token IS NULL OR claim_started_at < ?)
                  AND ? = (
                      SELECT MAX(chats.id) FROM chats
                      WHERE chats.conversation_id = conversation_title_state.conversation_id
                  )
                  AND EXISTS (
                      SELECT 1 FROM conversations
                      WHERE conversations.id = conversation_title_state.conversation_id
                        AND conversations.user_id = conversation_title_state.user_id
                  )
                """,
                (
                    claim_token, claim_started_at, int(conversation_id), int(user_id),
                    stale_before, int(expected_last_message_id),
                ),
            )
            return cursor.rowcount == 1
    finally:
        conn.close()


def complete_smart_title_generation(
    user_id, conversation_id, expected_last_message_id, claim_token, title=None,
):
    """Apply a non-stale title result, or checkpoint a KEEP decision, atomically."""
    conn = connect_db()
    try:
        with write_transaction(conn, DATABASE_BACKEND):
            state = conn.execute(
                """
                SELECT source FROM conversation_title_state
                WHERE conversation_id = ? AND user_id = ? AND claim_token = ?
                """,
                (int(conversation_id), int(user_id), claim_token),
            ).fetchone()
            current = conn.execute(
                "SELECT MAX(id) FROM chats WHERE conversation_id = ?",
                (int(conversation_id),),
            ).fetchone()
            if (
                state is None or state[0] != "automatic" or current is None
                or current[0] is None or int(current[0]) != int(expected_last_message_id)
            ):
                return False
            if title is not None:
                updated = conn.execute(
                    """
                    UPDATE conversations SET title = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (title, int(conversation_id), int(user_id)),
                )
                if updated.rowcount != 1:
                    return False
            checkpoint = conn.execute(
                """
                UPDATE conversation_title_state
                SET generation_count = generation_count + 1,
                    last_context_message_id = ?, claim_token = NULL,
                    claim_started_at = NULL, updated_at = CURRENT_TIMESTAMP
                WHERE conversation_id = ? AND user_id = ?
                  AND source = 'automatic' AND claim_token = ?
                """,
                (
                    int(expected_last_message_id), int(conversation_id),
                    int(user_id), claim_token,
                ),
            )
            return checkpoint.rowcount == 1
    finally:
        conn.close()


def release_smart_title_claim(user_id, conversation_id, claim_token):
    """Release only the caller's failed/stale generation claim."""
    conn = connect_db()
    try:
        cursor = conn.execute(
            """
            UPDATE conversation_title_state
            SET claim_token = NULL, claim_started_at = NULL,
                updated_at = CURRENT_TIMESTAMP
            WHERE conversation_id = ? AND user_id = ? AND claim_token = ?
            """,
            (int(conversation_id), int(user_id), claim_token),
        )
        conn.commit()
        return cursor.rowcount == 1
    finally:
        conn.close()


def get_owned_conversation_title_state(user_id, conversation_id):
    """Return safe polling state for one authenticated owner."""
    conn = connect_db()
    try:
        row = conn.execute(
            """
            SELECT conversations.title, title_state.source,
                   title_state.claim_token, title_state.generation_count
            FROM conversations
            LEFT JOIN conversation_title_state AS title_state
              ON title_state.conversation_id = conversations.id
            WHERE conversations.id = ? AND conversations.user_id = ?
            """,
            (int(conversation_id), int(user_id)),
        ).fetchone()
        if row is None:
            return None
        return {
            "title": row[0] or "New Chat",
            "source": row[1] or "historical",
            "pending": bool(row[2]),
            "generation_count": int(row[3] or 0),
        }
    finally:
        conn.close()


def get_conversation_user_id(conversation_id):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT user_id FROM conversations WHERE id = ?",
        (conversation_id,)
    )

    row = cursor.fetchone()
    conn.close()

    if row:
        return row[0]

    return None


def conversation_belongs_to_user(conversation_id, user_id):
    try:
        conversation_id = int(conversation_id)
        user_id = int(user_id)
    except (TypeError, ValueError):
        return False

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT 1 FROM conversations
        WHERE id = ? AND user_id = ?
        LIMIT 1
        """,
        (conversation_id, user_id)
    )

    row = cursor.fetchone()
    conn.close()

    return row is not None


# ==========================================================
# USERS
# ==========================================================

def user_exists(email):

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM users WHERE email=?",
        (email,)
    )

    row = cursor.fetchone()

    conn.close()

    return row is not None


def _consent_values(terms_accepted_at=None, terms_version=None):
    if terms_accepted_at is None or terms_version is None:
        return None, None
    return terms_accepted_at, terms_version


def create_user(
    username,
    email,
    password,
    terms_accepted_at=None,
    terms_version=None,
):

    conn = connect_db()
    cursor = conn.cursor()

    password_hash = generate_password_hash(password)

    accepted_at, version = _consent_values(
        terms_accepted_at,
        terms_version,
    )
    cursor.execute(
        """
        INSERT INTO users
        (username, email, password, display_name, terms_accepted_at, terms_version)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (username, email, password_hash, username, accepted_at, version)
    )

    conn.commit()
    conn.close()


def get_user_by_email(email):

    if not email:
        return None

    conn = connect_db()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE email = ?",
        (email,)
    )

    row = cursor.fetchone()
    conn.close()

    if row:
        return dict(row)

    return None


def get_user_by_google_sub(google_sub):

    if not google_sub:
        return None

    conn = connect_db()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE google_sub = ?",
        (google_sub,)
    )

    row = cursor.fetchone()
    conn.close()

    if row:
        return dict(row)

    return None


def create_google_user(
    username,
    email,
    google_sub,
    terms_accepted_at=None,
    terms_version=None,
):

    if not username or not email or not google_sub:
        raise ValueError("username, email, and google_sub are required")

    conn = connect_db()
    cursor = conn.cursor()

    password_hash = generate_password_hash(os.urandom(32).hex())
    accepted_at, version = _consent_values(
        terms_accepted_at,
        terms_version,
    )

    cursor.execute(
        """
        INSERT INTO users
        (username, email, password, display_name, google_sub, terms_accepted_at, terms_version)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (username, email, password_hash, username, google_sub, accepted_at, version)
    )

    user_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return get_user(user_id)


def link_google_sub(user_id, google_sub):

    if user_id is None or not google_sub:
        raise ValueError("user_id and google_sub are required")

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE users
        SET google_sub = ?
        WHERE id = ?
          AND google_sub IS NULL
        """,
        (google_sub, user_id)
    )

    conn.commit()
    conn.close()

    return get_user(user_id)


def record_terms_consent(user_id, terms_accepted_at, terms_version):
    if user_id is None or not terms_accepted_at or not terms_version:
        raise ValueError("user_id and consent values are required")

    conn = connect_db()
    try:
        conn.execute(
            """
            UPDATE users
            SET terms_accepted_at = ?, terms_version = ?
            WHERE id = ?
            """,
            (terms_accepted_at, terms_version, user_id),
        )
        conn.commit()
    finally:
        conn.close()


def login_user(email, password):

    conn = connect_db()

    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE email=?",
        (email,)
    )

    user = cursor.fetchone()

    conn.close()

    if user and check_password_hash(
        user["password"],
        password
    ):

        return dict(user)

    return None


def get_user(user_id):

    conn = connect_db()

    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE id=?",
        (user_id,)
    )

    user = cursor.fetchone()

    conn.close()

    if user:

        return dict(user)

    return None


def get_user_display_name(user):
    """Return a stable, safe display name for new and legacy accounts."""
    user = user or {}
    for value in (user.get("display_name"), user.get("username")):
        candidate = str(value or "").strip()
        if candidate:
            return candidate[:DISPLAY_NAME_MAX_LENGTH]

    email = str(user.get("email") or "").strip()
    email_prefix = email.split("@", 1)[0].strip() if "@" in email else ""
    return (email_prefix or "Veyro User")[:DISPLAY_NAME_MAX_LENGTH]


def get_user_profile(user_id):
    user = get_user(user_id)
    if not user:
        return None
    display_name = get_user_display_name(user)
    initials = "".join(part[0] for part in display_name.split() if part)[:2].upper()
    return {
        "display_name": display_name,
        "email": str(user.get("email") or "")[:254],
        "initials": initials,
    }


def update_user_display_name(user_id, display_name):
    """Persist exactly one validated profile field for the signed-in account."""
    if not isinstance(display_name, str):
        raise ValueError("Display name must be text.")
    normalized = " ".join(display_name.strip().split())
    if not normalized:
        raise ValueError("Display name cannot be blank.")
    if len(normalized) > DISPLAY_NAME_MAX_LENGTH:
        raise ValueError(f"Display name must be {DISPLAY_NAME_MAX_LENGTH} characters or fewer.")

    conn = connect_db()
    try:
        cursor = conn.execute(
            "UPDATE users SET display_name = ? WHERE id = ?",
            (normalized, user_id),
        )
        conn.commit()
        if cursor.rowcount != 1:
            return None
    finally:
        conn.close()
    return get_user_profile(user_id)


USER_PREFERENCE_DEFAULTS = {
    "send_with_enter": True,
    "confirm_chat_delete": True,
    "auto_scroll_latest": True,
    "think_enabled": False,
    "deep_research_enabled": False,
    "text_size": "default",
    "icon_size": "default",
    "response_style": "default",
    "desktop_topbar_mode": "normal",
    "mobile_topbar_visible": True,
    "desktop_topbar_height": 48,
    "desktop_sidebar_mode": "normal",
    "desktop_sidebar_width": 300,
    "composer_mode": "normal",
    "voice_profile": "female",
    "voice_fallback_mode": "browser",
}

USER_PREFERENCE_SIZE_VALUES = frozenset({"small", "default", "large"})
USER_PREFERENCE_TOPBAR_MODES = frozenset({"normal", "compact", "hidden"})
USER_PREFERENCE_SIDEBAR_MODES = frozenset({"normal", "hidden"})
USER_PREFERENCE_COMPOSER_MODES = frozenset({"normal", "compact"})
USER_PREFERENCE_VOICE_PROFILES = frozenset({"female", "male"})
USER_PREFERENCE_VOICE_FALLBACK_MODES = frozenset({"browser", "text_only"})
USER_PREFERENCE_RESPONSE_STYLES = frozenset({"default", "concise", "professional", "friendly", "technical"})


def get_user_preferences(user_id):
    """Return a user's supported preferences, creating the default row safely."""
    if user_id is None:
        raise ValueError("user_id is required")
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(
            "INSERT OR IGNORE INTO user_preferences (user_id) VALUES (?)",
            (int(user_id),),
        )
        conn.commit()
        row = conn.execute(
            """
            SELECT send_with_enter, confirm_chat_delete, auto_scroll_latest, think_enabled,
                   deep_research_enabled, text_size, icon_size, response_style,
                   desktop_topbar_mode, mobile_topbar_visible
                   , desktop_topbar_height, desktop_sidebar_mode, desktop_sidebar_width,
                   composer_mode, voice_profile, voice_fallback_mode
            FROM user_preferences
            WHERE user_id = ?
            """,
            (int(user_id),),
        ).fetchone()
        if row is None:
            return USER_PREFERENCE_DEFAULTS.copy()
        return {
            "send_with_enter": bool(row["send_with_enter"]),
            "confirm_chat_delete": bool(row["confirm_chat_delete"]),
            "auto_scroll_latest": bool(row["auto_scroll_latest"]),
            "think_enabled": bool(row["think_enabled"]),
            "deep_research_enabled": bool(row["deep_research_enabled"]),
            "text_size": row["text_size"] if row["text_size"] in USER_PREFERENCE_SIZE_VALUES else "default",
            "icon_size": row["icon_size"] if row["icon_size"] in USER_PREFERENCE_SIZE_VALUES else "default",
            "response_style": row["response_style"] if row["response_style"] in USER_PREFERENCE_RESPONSE_STYLES else "default",
            "desktop_topbar_mode": row["desktop_topbar_mode"] if row["desktop_topbar_mode"] in USER_PREFERENCE_TOPBAR_MODES else "normal",
            "mobile_topbar_visible": bool(row["mobile_topbar_visible"]),
            "desktop_topbar_height": (
                int(row["desktop_topbar_height"])
                if 32 <= int(row["desktop_topbar_height"]) <= 96
                else 48
            ),
            "desktop_sidebar_mode": (
                row["desktop_sidebar_mode"]
                if row["desktop_sidebar_mode"] in USER_PREFERENCE_SIDEBAR_MODES
                else "normal"
            ),
            "desktop_sidebar_width": (
                int(row["desktop_sidebar_width"])
                if 72 <= int(row["desktop_sidebar_width"]) <= 440
                else 300
            ),
            "composer_mode": (
                row["composer_mode"]
                if row["composer_mode"] in USER_PREFERENCE_COMPOSER_MODES
                else "normal"
            ),
            "voice_profile": (
                row["voice_profile"]
                if row["voice_profile"] in USER_PREFERENCE_VOICE_PROFILES
                else "female"
            ),
            "voice_fallback_mode": (
                row["voice_fallback_mode"]
                if row["voice_fallback_mode"] in USER_PREFERENCE_VOICE_FALLBACK_MODES
                else "browser"
            ),
        }
    finally:
        conn.close()


def update_user_preferences(user_id, updates):
    """Persist only caller-validated values for the authenticated user."""
    if user_id is None:
        raise ValueError("user_id is required")
    allowed = set(USER_PREFERENCE_DEFAULTS)
    if not updates or set(updates) - allowed:
        raise ValueError("unsupported preference")

    get_user_preferences(user_id)
    assignments = ", ".join(f"{key} = ?" for key in updates)
    values = [
        (1 if updates[key] else 0)
        if isinstance(USER_PREFERENCE_DEFAULTS[key], bool)
        else updates[key]
        for key in updates
    ]
    conn = connect_db()
    try:
        conn.execute(
            f"""
            UPDATE user_preferences
            SET {assignments}, updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ?
            """,
            (*values, int(user_id)),
        )
        conn.commit()
    finally:
        conn.close()
    return get_user_preferences(user_id)


# ==========================================================
# SUBSCRIPTIONS (payment-provider neutral)
# ==========================================================

def get_user_subscription(user_id):
    """Return the current safe subscription state, defaulting accounts to Free."""
    if user_id is None:
        raise ValueError("user_id is required")
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(
            "INSERT OR IGNORE INTO user_subscriptions (user_id) VALUES (?)",
            (int(user_id),),
        )
        conn.commit()
        row = conn.execute(
            """
            SELECT plan_code, status, payment_verified, selection_source
            FROM user_subscriptions
            WHERE user_id = ?
            """,
            (int(user_id),),
        ).fetchone()
        if row is None:
            raise ValueError("user does not exist")
        return {
            "plan_code": row["plan_code"],
            "status": row["status"],
            "payment_verified": bool(row["payment_verified"]),
            "selection_source": row["selection_source"],
        }
    finally:
        conn.close()


def get_user_plan(user_id):
    """Return the current authoritative catalog plan for future entitlement checks."""
    return get_plan(get_user_subscription(user_id)["plan_code"])


def set_user_subscription_plan(user_id, plan_code):
    """Persist only a server-validated local-testing selection for this user."""
    if user_id is None:
        raise ValueError("user_id is required")
    plan = get_plan(plan_code)
    conn = connect_db()
    try:
        conn.execute(
            """
            INSERT INTO user_subscriptions
                (user_id, plan_code, status, payment_verified, selection_source)
            VALUES (?, ?, 'active', 0, 'manual_test')
            ON CONFLICT(user_id) DO UPDATE SET
                plan_code = excluded.plan_code,
                status = 'active',
                payment_verified = 0,
                selection_source = 'manual_test',
                updated_at = CURRENT_TIMESTAMP
            """,
            (int(user_id), plan["code"]),
        )
        conn.commit()
    finally:
        conn.close()
    return get_user_subscription(user_id)


def rename_conversation(conversation_id, new_title, user_id):
    conn = connect_db()
    try:
        with write_transaction(conn, DATABASE_BACKEND):
            cursor = conn.execute(
                """
                UPDATE conversations
                SET title = ?
                WHERE id = ? AND user_id = ?
                """,
                (new_title, int(conversation_id), int(user_id)),
            )
            if cursor.rowcount != 1:
                return False
            conn.execute(
                """
                INSERT INTO conversation_title_state
                    (conversation_id, user_id, source, claim_token, claim_started_at)
                VALUES (?, ?, 'manual', NULL, NULL)
                ON CONFLICT(conversation_id) DO UPDATE SET
                    user_id = excluded.user_id,
                    source = 'manual',
                    claim_token = NULL,
                    claim_started_at = NULL,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (int(conversation_id), int(user_id)),
            )
            return True
    finally:
        conn.close()


def set_conversation_pinned(conversation_id, user_id, pinned):
    if user_id is None:
        raise ValueError("user_id is required")
    try:
        conversation_id = int(conversation_id)
        user_id = int(user_id)
        pinned_flag = 1 if pinned else 0
    except (TypeError, ValueError):
        return False

    conn = connect_db()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE conversations
            SET pinned = ?
            WHERE id = ? AND user_id = ?
            """,
            (pinned_flag, conversation_id, user_id),
        )
        updated = cursor.rowcount > 0
        conn.commit()
        return updated
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def set_conversation_tag(conversation_id, user_id, tag):
    if user_id is None:
        raise ValueError("user_id is required")
    try:
        conversation_id = int(conversation_id)
        user_id = int(user_id)
    except (TypeError, ValueError):
        return False

    conn = connect_db()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE conversations
            SET tag = ?
            WHERE id = ? AND user_id = ?
            """,
            (tag or None, conversation_id, user_id),
        )
        updated = cursor.rowcount > 0
        conn.commit()
        return updated
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

# ==========================================================
# ADMIN
# ==========================================================

def get_all_users():

    conn = connect_db()
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            username,
            email,
            role
        FROM users
        ORDER BY id DESC
    """)

    rows = cursor.fetchall()

    conn.close()

    return [dict(row) for row in rows]


def count_admins():

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM users WHERE role IN ('superadmin', 'admin')",
    )

    count = cursor.fetchone()[0]
    conn.close()

    return count


def get_user_role(user_id):

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT role FROM users WHERE id = ?",
        (user_id,)
    )

    row = cursor.fetchone()
    conn.close()

    if row:
        return row[0]

    return None


def delete_user_conversations(user_id):

    if user_id is None:
        raise ValueError("user_id is required")

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        DELETE FROM assistant_message_feedback
        WHERE conversation_id IN (
            SELECT id FROM conversations WHERE user_id = ?
        )
        """,
        (user_id,),
    )
    cursor.execute(
        """
        DELETE FROM assistant_regeneration_locks
        WHERE assistant_message_id IN (
            SELECT chats.id
            FROM chats
            JOIN conversations ON conversations.id = chats.conversation_id
            WHERE conversations.user_id = ?
        )
        """,
        (user_id,),
    )
    cursor.execute(
        """
        DELETE FROM chats
        WHERE conversation_id IN (
            SELECT id FROM conversations WHERE user_id = ?
        )
        """,
        (user_id,)
    )

    cursor.execute(
        "DELETE FROM conversations WHERE user_id = ?",
        (user_id,)
    )

    conn.commit()
    conn.close()


def delete_user(user_id):

    if user_id is None:
        raise ValueError("user_id is required")

    conn = connect_db()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            DELETE FROM assistant_message_feedback
            WHERE conversation_id IN (
                SELECT id FROM conversations WHERE user_id = ?
            )
            """,
            (user_id,),
        )
        cursor.execute(
            """
            DELETE FROM assistant_regeneration_locks
            WHERE assistant_message_id IN (
                SELECT chats.id
                FROM chats
                JOIN conversations ON conversations.id = chats.conversation_id
                WHERE conversations.user_id = ?
            )
            """,
            (user_id,),
        )
        cursor.execute(
            """
            DELETE FROM chats
            WHERE conversation_id IN (
                SELECT id FROM conversations WHERE user_id = ?
            )
            """,
            (user_id,),
        )
        cursor.execute(
            "DELETE FROM conversations WHERE user_id = ?",
            (user_id,),
        )
        cursor.execute(
            "DELETE FROM users WHERE id = ?",
            (user_id,),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_dashboard_stats():

    conn = connect_db()

    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM conversations")
    total_chats = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM chats")
    total_requests = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM users WHERE role IN ('superadmin', 'admin')")
    admin_count = cursor.fetchone()[0]

    cursor.execute(
        """
        SELECT COUNT(*) FROM users
        WHERE google_sub IS NOT NULL AND TRIM(google_sub) != ''
        """
    )
    google_users = cursor.fetchone()[0]

    conn.close()

    return {

        "total_users": total_users,
        "total_chats": total_chats,
        "total_requests": total_requests,
        "admin_count": admin_count,
        "google_users": google_users,

    }
# ==========================================================
# CREATE DEFAULT ADMIN
# ==========================================================

def _ensure_configured_superadmin():
    """Promote ADMIN_EMAIL idempotently; create it only with an explicit password."""
    admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    admin_password = os.getenv("ADMIN_PASSWORD", "")
    if not admin_email:
        return False

    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT id FROM users WHERE LOWER(email) = ?",
            (admin_email,),
        ).fetchone()
        if row is None:
            if not admin_password:
                conn.rollback()
                print(
                    "WARNING: configured ADMIN_EMAIL has no account and "
                    "ADMIN_PASSWORD is not set; skipping account creation"
                )
                return True
            cursor = conn.execute(
                """
                INSERT INTO users (username, email, password, role, status)
                VALUES (?, ?, ?, 'superadmin', 'active')
                """,
                (
                    "Administrator",
                    admin_email,
                    generate_password_hash(admin_password),
                ),
            )
            user_id = cursor.lastrowid
        else:
            user_id = row[0]
            conn.execute(
                "UPDATE users SET role = 'superadmin' WHERE id = ?",
                (user_id,),
            )

        conn.execute(
            "UPDATE admin_user_roles SET is_primary = 0 WHERE user_id = ?",
            (user_id,),
        )
        conn.execute(
            """
            INSERT INTO admin_user_roles (user_id, role_id, is_primary)
            SELECT ?, id, 1 FROM admin_roles WHERE name = 'superadmin'
            ON CONFLICT(user_id, role_id) DO UPDATE SET is_primary = 1
            """,
            (user_id,),
        )
        conn.commit()
        print(f"Configured superadmin ready: {admin_email}")
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def create_default_admin():

    if _ensure_configured_superadmin():
        return

    conn = connect_db()

    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM users WHERE role=?",
        ("admin",)
    )

    if cursor.fetchone():

        conn.close()

        return

    conn.close()

    admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    admin_password = os.getenv("ADMIN_PASSWORD", "")

    if not admin_email or not admin_password:

        print(
            "WARNING: ADMIN_EMAIL / ADMIN_PASSWORD not set — "
            "skipping default admin creation"
        )

        return

    if user_exists(admin_email):

        print(
            "WARNING: ADMIN_EMAIL already exists — "
            "skipping default admin creation"
        )

        return

    password_hash = generate_password_hash(admin_password)

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO users
        (username, email, password, role)
        VALUES (?, ?, ?, ?)
        """,
        (
            "Administrator",
            admin_email,
            password_hash,
            "admin"
        )
    )

    conn.commit()

    conn.close()

    print(f"Default admin created: {admin_email}")


def hit_rate_limit(bucket, limit, window_seconds, now=None):
    """Fixed-window counter in SQLite so Gunicorn workers share state.

    Returns True if the hit is allowed, False if the bucket is over the limit.
    """
    if limit <= 0 or window_seconds <= 0:
        return True

    now = int(time.time() if now is None else now)
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT window_start, hit_count
            FROM rate_limits
            WHERE bucket = ?
            """,
            (bucket,),
        )
        row = cursor.fetchone()

        if row is None or (now - row[0]) >= window_seconds:
            cursor.execute(
                """
                INSERT INTO rate_limits (bucket, window_start, hit_count)
                VALUES (?, ?, 1)
                ON CONFLICT(bucket) DO UPDATE SET
                    window_start = excluded.window_start,
                    hit_count = 1
                """,
                (bucket, now),
            )
            conn.commit()
            return True

        if row[1] >= limit:
            conn.commit()
            return False

        cursor.execute(
            """
            UPDATE rate_limits
            SET hit_count = hit_count + 1
            WHERE bucket = ?
            """,
            (bucket,),
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
