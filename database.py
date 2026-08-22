import os
import sqlite3
import time
from werkzeug.security import generate_password_hash, check_password_hash

DATABASE = os.getenv("DATABASE_PATH", "chat_history.db").strip() or "chat_history.db"
# Bounded wait for volume + Gunicorn writers. Stays under the 30s worker timeout.
SQLITE_BUSY_TIMEOUT_SECONDS = 15
CURRENT_TERMS_VERSION = "2026-08-21"

print("=" * 50)
print("DATABASE: ready")
print("=" * 50)


def connect_db():
    """Shared SQLite connection: timeout for workers, FK enforcement."""
    conn = sqlite3.connect(DATABASE, timeout=SQLITE_BUSY_TIMEOUT_SECONDS)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = %d" % (SQLITE_BUSY_TIMEOUT_SECONDS * 1000))
    return conn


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
    """Persist safe attachment metadata only; uploaded bytes and extracted text stay transient."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS message_attachments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id INTEGER NOT NULL,
            position INTEGER NOT NULL CHECK (position >= 0 AND position < 4),
            kind TEXT NOT NULL CHECK (kind IN ('image', 'document')),
            display_name TEXT NOT NULL,
            mime_type TEXT NOT NULL,
            byte_size INTEGER NOT NULL CHECK (byte_size >= 0),
            UNIQUE(message_id, position),
            FOREIGN KEY (message_id) REFERENCES chats(id) ON DELETE CASCADE
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_message_attachments_message_position
        ON message_attachments(message_id, position)
    """)
    conn.commit()


def init_db():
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
    _migrate_conversations_pin_tag(cursor, conn)
    _migrate_assistant_message_feedback(cursor, conn)
    _migrate_message_attachments(cursor, conn)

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

    cursor.execute(
        "INSERT INTO conversations (title, user_id) VALUES (?, ?)",
        (title, user_id)
    )

    conversation_id = cursor.lastrowid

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


def save_message_attachments(message_id, attachments):
    """Insert safe metadata idempotently for one already-owned user message."""
    if not attachments:
        return

    conn = connect_db()
    try:
        cursor = conn.cursor()
        for attachment in attachments:
            if hasattr(attachment, "metadata"):
                attachment = attachment.metadata()
            cursor.execute(
                """
                INSERT OR IGNORE INTO message_attachments
                    (message_id, position, kind, display_name, mime_type, byte_size)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    int(message_id),
                    int(attachment["position"]),
                    attachment["kind"],
                    attachment["display_name"],
                    attachment["mime_type"],
                    int(attachment["size"]),
                ),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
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
            SELECT id, role, message
            FROM chats
            WHERE conversation_id = ?
            ORDER BY id
            """,
            (conversation_id,),
        )
    else:
        cursor.execute(
            """
            SELECT chats.id, chats.role, chats.message, feedback.rating
            FROM chats
            LEFT JOIN assistant_message_feedback AS feedback
              ON feedback.assistant_message_id = chats.id
             AND feedback.user_id = ?
            WHERE chats.conversation_id = ?
            ORDER BY chats.id
            """,
            (user_id, conversation_id),
        )

    records = [dict(row) for row in cursor.fetchall()]
    message_ids = [record["id"] for record in records]
    attachments_by_message = {message_id: [] for message_id in message_ids}
    if message_ids:
        placeholders = ", ".join("?" for _ in message_ids)
        cursor.execute(
            f"""
            SELECT message_id, position, kind, display_name, mime_type, byte_size
            FROM message_attachments
            WHERE message_id IN ({placeholders})
            ORDER BY message_id, position
            """,
            message_ids,
        )
        for attachment in cursor.fetchall():
            message_id, position, kind, display_name, mime_type, byte_size = attachment
            attachments_by_message[message_id].append({
                "position": position,
                "kind": kind,
                "display_name": display_name,
                "mime_type": mime_type,
                "size": byte_size,
            })
    for record in records:
        record["attachments"] = attachments_by_message[record["id"]]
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
        except sqlite3.IntegrityError:
            conn.rollback()
            return False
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

    conn = connect_db()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id FROM conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id),
        )
        if cursor.fetchone() is None:
            return False

        cursor.execute(
            "DELETE FROM assistant_message_feedback WHERE conversation_id = ?",
            (conversation_id,),
        )
        cursor.execute(
            """
            DELETE FROM assistant_regeneration_locks
            WHERE assistant_message_id IN (
                SELECT id FROM chats WHERE conversation_id = ?
            )
            """,
            (conversation_id,),
        )
        cursor.execute(
            "DELETE FROM chats WHERE conversation_id = ?",
            (conversation_id,),
        )
        cursor.execute(
            "DELETE FROM conversations WHERE id = ? AND user_id = ?",
            (conversation_id, user_id),
        )
        deleted = cursor.rowcount > 0
        conn.commit()
        return deleted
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
    WHERE user_id = ? AND title != 'New Chat'
    ORDER BY COALESCE(pinned, 0) DESC, id DESC
""", (user_id,))

    data = cursor.fetchall()

    conn.close()

    return data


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


def get_conversation_title(conversation_id):

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT title FROM conversations WHERE id = ?",
        (conversation_id,)
    )

    row = cursor.fetchone()

    conn.close()

    if row:
        return row[0]

    return None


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
        (username, email, password, terms_accepted_at, terms_version)
        VALUES (?, ?, ?, ?, ?)
        """,
        (username, email, password_hash, accepted_at, version)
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
        (username, email, password, google_sub, terms_accepted_at, terms_version)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (username, email, password_hash, google_sub, accepted_at, version)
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


def rename_conversation(conversation_id, new_title, user_id):

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE conversations
        SET title = ?
        WHERE id = ? AND user_id = ?
        """,
        (new_title, conversation_id, user_id)
    )

    conn.commit()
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
