import sqlite3
import uuid
from unittest.mock import Mock

import pytest

import app as app_module
import database
from services.realtime_voice import (
    RealtimeSessionIdentityError,
    create_realtime_session_identity,
    verify_realtime_session_identity,
)


def create_voice_database(path):
    connection = sqlite3.connect(path)
    connection.executescript(
        """
        PRAGMA foreign_keys = ON;
        CREATE TABLE users (id INTEGER PRIMARY KEY);
        CREATE TABLE conversations (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE realtime_voice_turns (
            turn_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            response_id TEXT,
            user_message_id INTEGER REFERENCES chats(id) ON DELETE CASCADE,
            assistant_message_id INTEGER REFERENCES chats(id) ON DELETE CASCADE,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        INSERT INTO users (id) VALUES (7);
        INSERT INTO conversations (id, user_id) VALUES (11, 7);
        """
    )
    connection.commit()
    connection.close()


def sqlite_connector(path):
    def connect():
        connection = sqlite3.connect(path)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection
    return connect


def test_sqlite_realtime_turn_is_atomic_and_idempotent(tmp_path, monkeypatch):
    path = tmp_path / "voice.db"
    create_voice_database(path)
    monkeypatch.setattr(database, "DATABASE_BACKEND", "sqlite")
    monkeypatch.setattr(database, "connect_db", sqlite_connector(path))

    first = database.persist_realtime_voice_turn(7, 11, "turn_sqlite_01", "resp-1", "Hello", "Hi")
    repeated = database.persist_realtime_voice_turn(7, 11, "turn_sqlite_01", "resp-1", "Hello", "Hi")

    assert first["idempotent"] is False
    assert repeated == {**first, "idempotent": True}
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM chats").fetchone()[0] == 2
        assert connection.execute("SELECT COUNT(*) FROM realtime_voice_turns").fetchone()[0] == 1


def test_sqlite_realtime_turn_rolls_back_every_row_on_failure(tmp_path, monkeypatch):
    path = tmp_path / "voice.db"
    create_voice_database(path)
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TRIGGER reject_assistant BEFORE INSERT ON chats "
            "WHEN NEW.role = 'assistant' BEGIN SELECT RAISE(ABORT, 'test failure'); END"
        )
    monkeypatch.setattr(database, "DATABASE_BACKEND", "sqlite")
    monkeypatch.setattr(database, "connect_db", sqlite_connector(path))

    with pytest.raises(sqlite3.IntegrityError):
        database.persist_realtime_voice_turn(7, 11, "turn_sqlite_02", "resp-2", "Hello", "Hi")

    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM chats").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM realtime_voice_turns").fetchone()[0] == 0


def test_sqlite_realtime_turn_can_retry_after_atomic_failure(tmp_path, monkeypatch):
    path = tmp_path / "voice.db"
    create_voice_database(path)
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TRIGGER reject_assistant BEFORE INSERT ON chats "
            "WHEN NEW.role = 'assistant' BEGIN SELECT RAISE(ABORT, 'test failure'); END"
        )
    monkeypatch.setattr(database, "DATABASE_BACKEND", "sqlite")
    monkeypatch.setattr(database, "connect_db", sqlite_connector(path))

    with pytest.raises(sqlite3.IntegrityError):
        database.persist_realtime_voice_turn(7, 11, "turn_retry_01", "resp-retry", "Hello", "Hi")
    with sqlite3.connect(path) as connection:
        connection.execute("DROP TRIGGER reject_assistant")

    result = database.persist_realtime_voice_turn(
        7, 11, "turn_retry_01", "resp-retry", "Hello", "Hi"
    )
    assert result["idempotent"] is False
    with sqlite3.connect(path) as connection:
        rows = connection.execute(
            "SELECT role, message FROM chats ORDER BY id"
        ).fetchall()
        assert rows == [("user", "Hello"), ("assistant", "Hi")]


class FakeCursor:
    def __init__(self, row=None, rowcount=-1):
        self.row = row
        self.rowcount = rowcount

    def fetchone(self):
        row, self.row = self.row, None
        return row


class FakePostgreSQLConnection:
    def __init__(self, fail_assistant=False, duplicate=False):
        self.fail_assistant = fail_assistant
        self.duplicate = duplicate
        self.statements = []
        self.next_chat_id = 40
        self.commits = 0
        self.rollbacks = 0
        self.closed = False

    def execute(self, sql, params=None):
        normalized = " ".join(sql.split())
        self.statements.append((normalized, params))
        upper = normalized.upper()
        if upper == "BEGIN":
            return FakeCursor()
        if upper.startswith("SELECT ID FROM CONVERSATIONS"):
            return FakeCursor((11,))
        if upper.startswith("INSERT INTO REALTIME_VOICE_TURNS"):
            return FakeCursor(None if self.duplicate else (params[0],), 0 if self.duplicate else 1)
        if upper.startswith("SELECT USER_MESSAGE_ID, ASSISTANT_MESSAGE_ID"):
            return FakeCursor((31, 32))
        if upper.startswith("INSERT INTO CHATS"):
            if self.fail_assistant and params[1] == "assistant":
                raise RuntimeError("simulated assistant write failure")
            self.next_chat_id += 1
            return FakeCursor((self.next_chat_id,), 1)
        if upper.startswith("UPDATE REALTIME_VOICE_TURNS"):
            return FakeCursor(rowcount=1)
        raise AssertionError(f"unexpected SQL: {normalized}")

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        self.closed = True


def test_postgresql_realtime_turn_uses_native_binds_and_returning(monkeypatch):
    connection = FakePostgreSQLConnection()
    monkeypatch.setattr(database, "DATABASE_BACKEND", "postgresql")
    monkeypatch.setattr(database, "connect_db", lambda: connection)

    result = database.persist_realtime_voice_turn(7, 11, "turn_postgres_01", "resp-3", "Hello", "Hi")

    sql = "\n".join(statement for statement, _params in connection.statements)
    assert "%s" in sql and "?" not in sql
    assert sql.upper().count("RETURNING ID") == 2
    assert "RETURNING turn_id" in sql
    assert result == {"user_message_id": 41, "assistant_message_id": 42, "idempotent": False}
    assert connection.commits == 1 and connection.rollbacks == 0 and connection.closed is True


def test_postgresql_realtime_turn_rolls_back_and_closes(monkeypatch):
    connection = FakePostgreSQLConnection(fail_assistant=True)
    monkeypatch.setattr(database, "DATABASE_BACKEND", "postgresql")
    monkeypatch.setattr(database, "connect_db", lambda: connection)

    with pytest.raises(RuntimeError, match="simulated assistant"):
        database.persist_realtime_voice_turn(7, 11, "turn_postgres_02", "resp-4", "Hello", "Hi")

    assert connection.commits == 0 and connection.rollbacks == 1 and connection.closed is True


def test_postgresql_duplicate_turn_returns_existing_ids_without_new_chat_rows(monkeypatch):
    connection = FakePostgreSQLConnection(duplicate=True)
    monkeypatch.setattr(database, "DATABASE_BACKEND", "postgresql")
    monkeypatch.setattr(database, "connect_db", lambda: connection)

    result = database.persist_realtime_voice_turn(7, 11, "turn_postgres_03", "resp-5", "Hello", "Hi")

    assert result == {"user_message_id": 31, "assistant_message_id": 32, "idempotent": True}
    assert not any("INSERT INTO chats" in sql for sql, _params in connection.statements)
    assert connection.commits == 1 and connection.rollbacks == 0


@pytest.fixture
def identity_clients(monkeypatch):
    suffix = uuid.uuid4().hex[:12]
    email_a = f"voice-identity-a-{suffix}@example.com"
    email_b = f"voice-identity-b-{suffix}@example.com"
    database.create_user("Voice identity A", email_a, "test-pass-123")
    database.create_user("Voice identity B", email_b, "test-pass-123")
    user_a = database.get_user_by_email(email_a)
    user_b = database.get_user_by_email(email_b)
    conversation_a = database.create_conversation(user_a["id"], "Voice A")
    conversation_b = database.create_conversation(user_a["id"], "Voice B")
    foreign_conversation = database.create_conversation(user_b["id"], "Private B")
    provider = Mock(return_value={
        "client_secret": "test-ephemeral",
        "expires_at": 9999999999,
        "session_id": "provider-test",
        "model": "test-realtime",
        "voice": "test-voice",
        "transport": "webrtc",
    })
    monkeypatch.setattr(app_module, "create_realtime_client_secret", provider)
    monkeypatch.setattr(app_module, "enforce_limit", lambda *_args, **_kwargs: None)

    def client_for(user_id, conversation_id=None):
        client = app_module.app.test_client()
        with client.session_transaction() as session_data:
            session_data["user_id"] = user_id
            session_data["role"] = "user"
            if conversation_id is not None:
                session_data["conversation_id"] = conversation_id
        return client

    yield {
        "user_a": user_a["id"],
        "user_b": user_b["id"],
        "conversation_a": conversation_a,
        "conversation_b": conversation_b,
        "foreign_conversation": foreign_conversation,
        "client_for": client_for,
        "provider": provider,
    }
    database.delete_user(user_a["id"])
    database.delete_user(user_b["id"])


def start_voice_identity(client, conversation_id, client_session_id):
    response = client.post("/api/voice/realtime/session", json={
        "client_session_id": client_session_id,
        "conversation_id": conversation_id,
    })
    assert response.status_code == 200
    return response.get_json()["session_identity"]


def completed_turn(identity, turn_id, user_text="Hello", assistant_text="Hi"):
    return {
        "turn_id": turn_id,
        "response_id": f"response-{turn_id}",
        "session_token": identity["token"],
        "client_session_id": identity["client_session_id"],
        "conversation_id": identity["conversation_id"],
        "user_transcript": user_text,
        "assistant_transcript": assistant_text,
        "interrupted": False,
    }


def stored_pairs(conversation_id):
    return [
        (row["role"], row["message"])
        for row in database.load_message_records(conversation_id)
    ]


def test_existing_conversation_is_pinned_and_persisted_in_order(identity_clients):
    context = identity_clients
    client = context["client_for"](context["user_a"], context["conversation_a"])
    identity = start_voice_identity(client, context["conversation_a"], "voice-existing-01")

    response = client.post(
        "/api/voice/realtime/turn",
        json=completed_turn(identity, "turn-existing-01"),
    )

    assert response.status_code == 200
    assert response.get_json()["conversation_id"] == context["conversation_a"]
    assert stored_pairs(context["conversation_a"]) == [("user", "Hello"), ("assistant", "Hi")]


def test_realtime_session_context_is_built_from_server_owned_history_and_settings(identity_clients):
    context = identity_clients
    database.save_message(context["conversation_a"], "user", "Authorized prior question")
    database.save_message(context["conversation_a"], "assistant", "Authorized prior answer")
    database.update_user_preferences(context["user_a"], {"think_enabled": True})
    client = context["client_for"](context["user_a"], context["conversation_a"])

    response = client.post("/api/voice/realtime/session", json={
        "client_session_id": "voice-context-01",
        "conversation_id": context["conversation_a"],
        "response_mode": "smart",
        "think_enabled": False,
        "deep_research_enabled": False,
        "owner_user_id": context["user_b"],
        "provider_tools_enabled": True,
    })

    assert response.status_code == 200
    provider_context = context["provider"].call_args.kwargs["realtime_context"]
    assert provider_context.owner_user_id == context["user_a"]
    assert provider_context.conversation_id == context["conversation_a"]
    assert provider_context.response_mode == "smart"
    assert provider_context.request_class == "text_reasoning"
    assert provider_context.provider_tools_enabled is False
    assert [item["content"] for item in provider_context.history] == [
        "Authorized prior question", "Authorized prior answer",
    ]
    identity = response.get_json()["session_identity"]
    assert "Authorized prior question" not in str(response.get_json())
    assert "Authorized prior answer" not in str(response.get_json())
    verified = verify_realtime_session_identity(
        identity["token"], app_module.app.config["SECRET_KEY"]
    )
    assert verified["realtime_context"] == provider_context.claim()


@pytest.mark.parametrize("field,value", [
    ("response_mode", "untrusted-mode"),
    ("think_enabled", "true"),
    ("deep_research_enabled", 1),
])
def test_realtime_session_rejects_invalid_mode_contract_before_provider(identity_clients, field, value):
    context = identity_clients
    client = context["client_for"](context["user_a"], context["conversation_a"])
    before = context["provider"].call_count
    response = client.post("/api/voice/realtime/session", json={
        "client_session_id": "voice-mode-invalid",
        "conversation_id": context["conversation_a"],
        field: value,
    })
    assert response.status_code == 400
    assert context["provider"].call_count == before


def test_new_chat_created_before_voice_is_the_pinned_target(identity_clients):
    context = identity_clients
    client = context["client_for"](context["user_a"], context["conversation_a"])
    assert client.post("/new_chat").status_code == 200
    with client.session_transaction() as session_data:
        new_conversation = session_data["conversation_id"]
    identity = start_voice_identity(client, new_conversation, "voice-new-chat-01")

    response = client.post(
        "/api/voice/realtime/turn",
        json=completed_turn(identity, "turn-new-chat-01", "New question", "New answer"),
    )

    assert response.status_code == 200
    assert stored_pairs(new_conversation) == [("user", "New question"), ("assistant", "New answer")]
    assert stored_pairs(context["conversation_a"]) == []


@pytest.mark.parametrize("switch_stage", ["model-generation", "audio-playback"])
def test_chat_switch_cannot_redirect_a_pinned_turn(identity_clients, switch_stage):
    context = identity_clients
    client = context["client_for"](context["user_a"], context["conversation_a"])
    identity = start_voice_identity(client, context["conversation_a"], f"voice-switch-{switch_stage}")
    assert client.get(f"/conversation/{context['conversation_b']}").status_code == 200

    response = client.post(
        "/api/voice/realtime/turn",
        json=completed_turn(identity, f"turn-switch-{switch_stage}"),
    )

    assert response.status_code == 200
    assert response.get_json()["conversation_id"] == context["conversation_a"]
    assert stored_pairs(context["conversation_a"]) == [("user", "Hello"), ("assistant", "Hi")]
    assert stored_pairs(context["conversation_b"]) == []


def test_two_tabs_for_one_account_keep_independent_conversation_pins(identity_clients):
    context = identity_clients
    tab_a = context["client_for"](context["user_a"], context["conversation_a"])
    tab_b = context["client_for"](context["user_a"], context["conversation_b"])
    identity_a = start_voice_identity(tab_a, context["conversation_a"], "voice-tab-a-01")
    identity_b = start_voice_identity(tab_b, context["conversation_b"], "voice-tab-b-01")

    assert tab_b.post(
        "/api/voice/realtime/turn",
        json=completed_turn(identity_b, "turn-tab-b-01", "B user", "B assistant"),
    ).status_code == 200
    assert tab_a.post(
        "/api/voice/realtime/turn",
        json=completed_turn(identity_a, "turn-tab-a-01", "A user", "A assistant"),
    ).status_code == 200

    assert stored_pairs(context["conversation_a"]) == [("user", "A user"), ("assistant", "A assistant")]
    assert stored_pairs(context["conversation_b"]) == [("user", "B user"), ("assistant", "B assistant")]


def test_unauthorized_conversation_is_rejected_before_provider_call(identity_clients):
    context = identity_clients
    client = context["client_for"](context["user_a"], context["conversation_a"])
    before = context["provider"].call_count

    response = client.post("/api/voice/realtime/session", json={
        "client_session_id": "voice-forged-01",
        "conversation_id": context["foreign_conversation"],
    })

    assert response.status_code == 403
    assert context["provider"].call_count == before


def test_login_expiry_rejects_persistence_even_with_valid_identity(identity_clients):
    context = identity_clients
    client = context["client_for"](context["user_a"], context["conversation_a"])
    identity = start_voice_identity(client, context["conversation_a"], "voice-login-expiry")
    with client.session_transaction() as session_data:
        session_data.clear()

    response = client.post(
        "/api/voice/realtime/turn",
        json=completed_turn(identity, "turn-login-expiry"),
    )

    assert response.status_code == 401
    assert stored_pairs(context["conversation_a"]) == []


def test_session_identity_rejects_tampering_and_expiration(identity_clients):
    context = identity_clients
    secret = app_module.app.config["SECRET_KEY"]
    identity = create_realtime_session_identity(
        context["user_a"], context["conversation_a"], "voice-expiry-01", secret
    )
    with pytest.raises(RealtimeSessionIdentityError) as tampered:
        verify_realtime_session_identity(f"{identity['token']}x", secret)
    assert tampered.value.code == "invalid_realtime_session"
    with pytest.raises(RealtimeSessionIdentityError) as expired:
        verify_realtime_session_identity(identity["token"], secret, max_age=-1)
    assert expired.value.code == "realtime_session_expired"


def test_expired_session_is_rejected_by_persistence_route(identity_clients, monkeypatch):
    context = identity_clients
    client = context["client_for"](context["user_a"], context["conversation_a"])
    identity = start_voice_identity(client, context["conversation_a"], "voice-expired-route")

    def expired_identity(*_args, **_kwargs):
        raise RealtimeSessionIdentityError(
            "realtime_session_expired",
            "The realtime voice session expired before this turn could be saved.",
            409,
        )

    monkeypatch.setattr(app_module, "verify_realtime_session_identity", expired_identity)
    response = client.post(
        "/api/voice/realtime/turn",
        json=completed_turn(identity, "turn-expired-route"),
    )

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "realtime_session_expired"
    assert stored_pairs(context["conversation_a"]) == []


def test_deleted_pinned_conversation_is_not_silently_replaced(identity_clients):
    context = identity_clients
    client = context["client_for"](context["user_a"], context["conversation_a"])
    identity = start_voice_identity(client, context["conversation_a"], "voice-deleted-chat")
    assert database.delete_conversation(context["conversation_a"], context["user_a"]) is True

    response = client.post(
        "/api/voice/realtime/turn",
        json=completed_turn(identity, "turn-deleted-chat"),
    )

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "realtime_conversation_unavailable"
    assert stored_pairs(context["conversation_b"]) == []


def test_duplicate_completion_and_retry_store_exactly_one_ordered_pair(identity_clients):
    context = identity_clients
    client = context["client_for"](context["user_a"], context["conversation_a"])
    identity = start_voice_identity(client, context["conversation_a"], "voice-duplicate-01")
    payload = completed_turn(identity, "turn-duplicate-01")

    first = client.post("/api/voice/realtime/turn", json=payload)
    repeated = client.post("/api/voice/realtime/turn", json=payload)

    assert first.status_code == repeated.status_code == 200
    assert first.get_json()["idempotent"] is False
    assert repeated.get_json()["idempotent"] is True
    assert first.get_json()["user_message_id"] == repeated.get_json()["user_message_id"]
    assert first.get_json()["assistant_message_id"] == repeated.get_json()["assistant_message_id"]
    assert stored_pairs(context["conversation_a"]) == [("user", "Hello"), ("assistant", "Hi")]


def test_interrupted_turn_is_rejected_without_any_message(identity_clients):
    context = identity_clients
    client = context["client_for"](context["user_a"], context["conversation_a"])
    identity = start_voice_identity(client, context["conversation_a"], "voice-interrupted-01")
    payload = completed_turn(identity, "turn-interrupted-01")
    payload["interrupted"] = True

    response = client.post("/api/voice/realtime/turn", json=payload)

    assert response.status_code == 400
    assert stored_pairs(context["conversation_a"]) == []


def test_identity_mismatch_cannot_cross_conversation_or_browser_session(identity_clients):
    context = identity_clients
    client = context["client_for"](context["user_a"], context["conversation_a"])
    identity = start_voice_identity(client, context["conversation_a"], "voice-mismatch-01")
    payload = completed_turn(identity, "turn-mismatch-01")
    payload["conversation_id"] = context["conversation_b"]

    assert client.post("/api/voice/realtime/turn", json=payload).status_code == 403
    payload = completed_turn(identity, "turn-mismatch-02")
    payload["client_session_id"] = "voice-different-session"
    assert client.post("/api/voice/realtime/turn", json=payload).status_code == 403
    other_user = context["client_for"](context["user_b"], context["foreign_conversation"])
    assert other_user.post(
        "/api/voice/realtime/turn",
        json=completed_turn(identity, "turn-mismatch-03"),
    ).status_code == 403
    assert stored_pairs(context["conversation_a"]) == []
    assert stored_pairs(context["conversation_b"]) == []
