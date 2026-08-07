import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

DATABASE = "chat_history.db"
import os

print("=" * 50)
print("DATABASE :", DATABASE)
print("FULL PATH:", os.path.abspath(DATABASE))
print("=" * 50)


def init_db():
    print("INIT DB CALLED")

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    # Conversations Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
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

    conn.commit()
    conn.close()


def create_conversation(title="New Chat"):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO conversations (title) VALUES (?)",
        (title,)
    )

    conversation_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return conversation_id


def get_latest_conversation():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM conversations ORDER BY id DESC LIMIT 1"
    )

    row = cursor.fetchone()

    conn.close()

    if row:
        return row[0]

    return create_conversation()


def save_message(conversation_id, role, message):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO chats (conversation_id, role, message)
        VALUES (?, ?, ?)
        """,
        (conversation_id, role, message)
    )

    conn.commit()
    conn.close()


def load_messages(conversation_id):
    conn = sqlite3.connect(DATABASE)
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


def clear_chat(conversation_id):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM chats WHERE conversation_id = ?",
        (conversation_id,)
    )

    conn.commit()
    conn.close()


def get_all_conversations():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id, title
    FROM conversations
    WHERE title != 'New Chat'
    ORDER BY id DESC
""")

    data = cursor.fetchall()

    conn.close()

    return data


def update_conversation_title(conversation_id, title):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE conversations
        SET title = ?
        WHERE id = ?
    """, (title, conversation_id))

    conn.commit()
    conn.close()


def get_conversation_title(conversation_id):

    conn = sqlite3.connect(DATABASE)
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


# ==========================================================
# USERS
# ==========================================================

def user_exists(email):

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM users WHERE email=?",
        (email,)
    )

    row = cursor.fetchone()

    conn.close()

    return row is not None


def create_user(username, email, password):

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    password_hash = generate_password_hash(password)

    cursor.execute(
        """
        INSERT INTO users
        (username, email, password)
        VALUES (?, ?, ?)
        """,
        (username, email, password_hash)
    )

    conn.commit()
    conn.close()


def login_user(email, password):

    conn = sqlite3.connect(DATABASE)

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

    conn = sqlite3.connect(DATABASE)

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


def rename_conversation(conversation_id, new_title):

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE conversations
        SET title = ?
        WHERE id = ?
        """,
        (new_title, conversation_id)
    )

    conn.commit()
    conn.close()

# ==========================================================
# ADMIN
# ==========================================================

def get_all_users():

    conn = sqlite3.connect(DATABASE)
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


def delete_user(user_id):

    conn = sqlite3.connect(DATABASE)

    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM users WHERE id = ?",
        (user_id,)
    )

    conn.commit()

    conn.close()


def get_dashboard_stats():

    conn = sqlite3.connect(DATABASE)

    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM conversations")
    total_chats = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM chats")
    total_requests = cursor.fetchone()[0]

    online_users = 1

    conn.close()

    return {

        "total_users": total_users,
        "total_chats": total_chats,
        "total_requests": total_requests,
        "online_users": online_users

    }
# ==========================================================
# CREATE DEFAULT ADMIN
# ==========================================================

def create_default_admin():

    conn = sqlite3.connect(DATABASE)

    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM users WHERE role=?",
        ("admin",)
    )

    if cursor.fetchone():

        conn.close()

        return

    password_hash = generate_password_hash("admin123")

    cursor.execute(
        """
        INSERT INTO users
        (username, email, password, role)
        VALUES (?, ?, ?, ?)
        """,
        (
            "Administrator",
            "admin@ai.com",
            password_hash,
            "admin"
        )
    )

    conn.commit()

    conn.close()