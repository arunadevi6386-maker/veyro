import json
import shutil
import subprocess
import threading
import time
import uuid
from pathlib import Path
from unittest.mock import patch

import pytest

from app import app
from database import (
    connect_db,
    create_conversation,
    create_user,
    delete_conversation,
    delete_user,
    get_conversation_title,
    get_owned_conversation_title_state,
    get_user_by_email,
    rename_conversation,
    save_message,
    search_owned_conversations,
)
from services.postgresql_schema import (
    POSTGRESQL_SCHEMA_VERSION,
    _VERSION_11_STATEMENTS,
)
from services.smart_titles import (
    build_title_prompt,
    fallback_title_from_context,
    run_smart_title_generation,
    sanitize_generated_title,
    title_generation_eligibility,
)


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def smart_title_owner():
    email = f"smart-title-{uuid.uuid4().hex}@example.test"
    create_user("Smart Title Owner", email, "Title-test-123!")
    user = get_user_by_email(email)
    yield user
    delete_user(user["id"])


def add_exchange(conversation_id, user_text, assistant_text):
    save_message(conversation_id, "user", user_text)
    save_message(conversation_id, "assistant", assistant_text)


def eligible_conversation(user_id, first="Build Flask authentication", second="Add secure refresh tokens"):
    conversation_id = create_conversation(user_id)
    add_exchange(conversation_id, first, "Here is a focused answer for that topic.")
    add_exchange(conversation_id, second, "Here are the implementation details.")
    return conversation_id


def test_generic_openers_wait_for_two_meaningful_exchanges(smart_title_owner):
    conversation_id = create_conversation(smart_title_owner["id"])
    add_exchange(conversation_id, "Hello", "Hello. How can I help?")
    add_exchange(
        conversation_id,
        "Help me",
        "Tell me what you would like help with.",
    )
    calls = []

    result = run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda *args, **kwargs: calls.append(args) or "Generic Help Request",
    )

    assert result["status"] == "waiting"
    assert calls == []
    assert get_conversation_title(conversation_id) == "New Chat"


def test_generic_opener_then_one_substantial_topic_exchange_generates(smart_title_owner):
    conversation_id = create_conversation(smart_title_owner["id"])
    add_exchange(conversation_id, "Hello", "Hello. How can I help?")
    add_exchange(
        conversation_id,
        "Python install karte waqt ModuleNotFoundError aa raha hai",
        "Check the active interpreter and install the package with that interpreter's pip.",
    )

    result = run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda *args, **kwargs: "Python Installation Error",
    )

    assert result == {"status": "updated", "title": "Python Installation Error"}
    assert get_conversation_title(conversation_id) == "Python Installation Error"


def test_normal_chat_keeps_initial_title_and_returns_background_contract(smart_title_owner):
    conversation_id = create_conversation(smart_title_owner["id"])
    client = app.test_client()
    with client.session_transaction() as session_data:
        session_data["user_id"] = smart_title_owner["id"]
        session_data["role"] = "user"
        session_data["conversation_id"] = conversation_id
    with patch("app.enforce_limit", return_value=None), patch(
        "app.complete_text", return_value="A useful assistant response."
    ), patch("app.schedule_conversation_title", return_value=True) as scheduled:
        response = client.post("/ask", data={"message": "Explain secure Flask sessions"})

    assert response.status_code == 200
    assert response.get_json()["title_generation_pending"] is True
    scheduled.assert_called_once_with(smart_title_owner["id"], conversation_id)
    assert get_conversation_title(conversation_id) == "New Chat"


def test_context_title_generation_ignores_generic_first_message(smart_title_owner):
    conversation_id = create_conversation(smart_title_owner["id"])
    add_exchange(conversation_id, "Ek baat batao", "Bilkul, poochhiye.")
    add_exchange(conversation_id, "Flask login ko secure kaise karun?", "Use secure sessions and CSRF protection.")
    add_exchange(conversation_id, "Refresh token rotation bhi samjhao", "Rotate and revoke reused tokens.")
    captured = {}

    def completion(messages, **options):
        captured["messages"] = messages
        captured["options"] = options
        return "Secure Flask Login Tokens"

    result = run_smart_title_generation(
        smart_title_owner["id"], conversation_id, completion,
    )

    assert result == {"status": "updated", "title": "Secure Flask Login Tokens"}
    assert get_conversation_title(conversation_id) == "Secure Flask Login Tokens"
    assert captured["options"]["max_tokens"] == 32
    assert captured["options"]["temperature"] == 0.1
    assert "Ek baat batao" in captured["messages"][1]["content"]
    assert "dominant language" in captured["messages"][0]["content"]


def test_mock_provider_phrase_is_rejected_and_local_fallback_uses_real_context(smart_title_owner):
    conversation_id = create_conversation(smart_title_owner["id"])
    add_exchange(conversation_id, "Hello", "Hello. How can I help?")
    add_exchange(
        conversation_id,
        "I am installing Python and get ModuleNotFoundError after pip install",
        "Let's check which Python interpreter and pip executable are active.",
    )

    result = run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda *args, **kwargs: "Load-test provider response",
    )

    assert result == {"status": "updated", "title": "Python Installation Error"}
    assert get_conversation_title(conversation_id) == "Python Installation Error"


def test_provider_cannot_copy_one_user_message_verbatim(smart_title_owner):
    first_message = "Build Flask authentication"
    conversation_id = eligible_conversation(
        smart_title_owner["id"], first_message, "Add secure refresh tokens",
    )

    result = run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda *args, **kwargs: first_message,
    )

    assert result["status"] == "updated"
    assert result["title"] != first_message
    assert get_conversation_title(conversation_id) == result["title"]


@pytest.mark.parametrize("generated", [
    "फ्लास्क लॉगिन सुरक्षा सुधार",
    "Flask Login Security Kaise Karein",
])
def test_hindi_and_hinglish_titles_are_preserved(smart_title_owner, generated):
    conversation_id = eligible_conversation(
        smart_title_owner["id"],
        "Flask login secure kaise karun",
        "Session fixation ka solution batao",
    )
    result = run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda *args, **kwargs: generated,
    )
    assert result["status"] == "updated"
    assert get_conversation_title(conversation_id) == generated


def test_manual_rename_blocks_generation_and_wins_inflight_race(smart_title_owner):
    conversation_id = eligible_conversation(smart_title_owner["id"])

    def completion(*args, **kwargs):
        assert rename_conversation(
            conversation_id, "My Auth Notes", smart_title_owner["id"],
        )
        return "Automatic Flask Authentication"

    result = run_smart_title_generation(
        smart_title_owner["id"], conversation_id, completion,
    )
    assert result["status"] == "stale"
    assert get_conversation_title(conversation_id) == "My Auth Notes"
    assert get_owned_conversation_title_state(
        smart_title_owner["id"], conversation_id,
    )["source"] == "manual"

    calls = []
    second = run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda *args, **kwargs: calls.append(True) or "Should Never Apply",
    )
    assert second["status"] == "waiting"
    assert calls == []


def test_substantial_topic_change_can_rename_once_context_advances(smart_title_owner):
    conversation_id = eligible_conversation(smart_title_owner["id"])
    first = run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda *args, **kwargs: "Secure Flask Authentication",
    )
    assert first["status"] == "updated"

    add_exchange(conversation_id, "Now plan vegetarian meals", "Let's build a weekly meal plan.")
    add_exchange(conversation_id, "Include high protein recipes", "I'll include lentils, tofu, and beans.")
    prompts = []
    second = run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda messages, **kwargs: prompts.append(messages) or "High Protein Vegetarian Meals",
    )

    assert second["status"] == "updated"
    assert get_conversation_title(conversation_id) == "High Protein Vegetarian Meals"
    assert "Return KEEP" in prompts[0][1]["content"]


def test_topic_review_keep_does_not_flicker_title(smart_title_owner):
    conversation_id = eligible_conversation(smart_title_owner["id"])
    run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda *args, **kwargs: "Secure Flask Authentication",
    )
    add_exchange(conversation_id, "Explain CSRF tokens", "Use per-session unpredictable tokens.")
    add_exchange(conversation_id, "What about SameSite cookies", "Use Lax or Strict where appropriate.")

    kept = run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda *args, **kwargs: "KEEP",
    )
    assert kept == {"status": "kept", "title": None}
    assert get_conversation_title(conversation_id) == "Secure Flask Authentication"


def test_duplicate_concurrent_jobs_make_one_provider_call(smart_title_owner):
    conversation_id = eligible_conversation(smart_title_owner["id"])
    entered = threading.Event()
    release = threading.Event()
    results = []

    def slow_completion(*args, **kwargs):
        entered.set()
        assert release.wait(5)
        return "Secure Flask Authentication"

    worker = threading.Thread(target=lambda: results.append(
        run_smart_title_generation(smart_title_owner["id"], conversation_id, slow_completion)
    ))
    worker.start()
    assert entered.wait(5)
    duplicate = run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda *args, **kwargs: pytest.fail("duplicate provider call"),
    )
    release.set()
    worker.join(5)

    assert duplicate["status"] == "duplicate"
    assert results[0]["status"] == "updated"


def test_provider_failure_uses_local_fallback_without_repeated_ai_call(smart_title_owner):
    conversation_id = eligible_conversation(smart_title_owner["id"])
    calls = []

    def unavailable(*args, **kwargs):
        calls.append(True)
        raise RuntimeError("mock provider unavailable")

    failed = run_smart_title_generation(
        smart_title_owner["id"], conversation_id, unavailable,
    )
    assert failed["status"] == "updated"
    assert failed["title"] == fallback_title_from_context(
        {
            "messages": [
                {"role": "user", "message": "Build Flask authentication"},
                {"role": "user", "message": "Add secure refresh tokens"},
            ],
        }
    )
    assert get_conversation_title(conversation_id) == failed["title"]
    assert get_owned_conversation_title_state(
        smart_title_owner["id"], conversation_id,
    )["pending"] is False

    repeated = run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda *args, **kwargs: pytest.fail("unchanged context must not call provider again"),
    )
    assert repeated["status"] == "waiting"
    assert calls == [True]


def test_cross_user_title_access_and_generation_are_isolated(smart_title_owner):
    other_email = f"smart-title-other-{uuid.uuid4().hex}@example.test"
    create_user("Other", other_email, "Title-test-123!")
    other = get_user_by_email(other_email)
    try:
        conversation_id = eligible_conversation(smart_title_owner["id"])
        calls = []
        result = run_smart_title_generation(
            other["id"], conversation_id,
            lambda *args, **kwargs: calls.append(True) or "Leaked Title",
        )
        assert result["status"] == "waiting"
        assert calls == []

        client = app.test_client()
        with client.session_transaction() as session_data:
            session_data["user_id"] = other["id"]
            session_data["role"] = "user"
        assert client.get(f"/api/conversations/{conversation_id}/title").status_code == 404
    finally:
        delete_user(other["id"])


def test_multiple_conversations_never_apply_title_to_switched_chat(smart_title_owner):
    first = eligible_conversation(
        smart_title_owner["id"], "Install Python packages", "Fix ModuleNotFoundError",
    )
    second = eligible_conversation(
        smart_title_owner["id"], "Plan a vegetarian menu", "Add high protein meals",
    )

    first_result = run_smart_title_generation(
        smart_title_owner["id"], first,
        lambda *args, **kwargs: "Python Installation Error",
    )
    assert first_result["status"] == "updated"
    assert get_conversation_title(first) == "Python Installation Error"
    assert get_conversation_title(second) == "New Chat"

    second_result = run_smart_title_generation(
        smart_title_owner["id"], second,
        lambda *args, **kwargs: "High Protein Vegetarian Meals",
    )
    assert second_result["status"] == "updated"
    assert get_conversation_title(first) == "Python Installation Error"
    assert get_conversation_title(second) == "High Protein Vegetarian Meals"


def test_deleted_conversation_rejects_stale_provider_result(smart_title_owner):
    conversation_id = eligible_conversation(smart_title_owner["id"])

    def delete_during_generation(*args, **kwargs):
        assert delete_conversation(conversation_id, smart_title_owner["id"])
        return "Deleted Conversation Title"

    result = run_smart_title_generation(
        smart_title_owner["id"], conversation_id, delete_during_generation,
    )
    assert result["status"] == "stale"
    assert get_conversation_title(conversation_id) is None


def test_new_messages_make_inflight_title_response_stale(smart_title_owner):
    conversation_id = eligible_conversation(smart_title_owner["id"])

    def conversation_advances(*args, **kwargs):
        add_exchange(
            conversation_id,
            "A newer user turn arrived",
            "This newer assistant reply changes the context snapshot.",
        )
        return "Outdated Flask Authentication"

    result = run_smart_title_generation(
        smart_title_owner["id"], conversation_id, conversation_advances,
    )
    assert result["status"] == "stale"
    assert get_conversation_title(conversation_id) == "New Chat"


def test_generated_title_persists_and_is_command_searchable(smart_title_owner):
    conversation_id = eligible_conversation(smart_title_owner["id"])
    run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda *args, **kwargs: "Secure Flask Authentication",
    )
    assert search_owned_conversations(smart_title_owner["id"], "Flask") == [{
        "conversation_id": conversation_id,
        "title": "Secure Flask Authentication",
    }]


def test_complete_offline_background_flow_separates_chat_and_title_mocks(smart_title_owner):
    conversation_id = create_conversation(smart_title_owner["id"])
    client = app.test_client()
    with client.session_transaction() as session_data:
        session_data["user_id"] = smart_title_owner["id"]
        session_data["role"] = "user"
        session_data["conversation_id"] = conversation_id

    controlled_calls = []

    def controlled_title(messages, **options):
        controlled_calls.append((messages, options))
        return "Python Installation Error"

    with patch.dict("os.environ", {"VEYRO_DISABLE_SMART_TITLE_BACKGROUND": "0"}), patch(
        "app.enforce_limit", return_value=None,
    ), patch(
        "app.complete_text", return_value="Load-test provider response."
    ) as chat_completion, patch(
        "app._smart_title_completion", side_effect=controlled_title,
    ):
        greeting = client.post("/ask", data={"message": "Hello"})
        topic = client.post("/ask", data={
            "message": "I am installing Python and get ModuleNotFoundError after pip install",
        })

        assert greeting.get_json()["title_generation_pending"] is False
        assert topic.get_json()["title_generation_pending"] is True
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if get_conversation_title(conversation_id) == "Python Installation Error":
                break
            time.sleep(0.02)

    assert chat_completion.call_count == 2
    assert len(controlled_calls) == 1
    assert get_conversation_title(conversation_id) == "Python Installation Error"
    conversations = client.get("/conversations")
    assert conversations.headers["Cache-Control"] == "no-store"
    assert any(
        item["id"] == conversation_id and item["title"] == "Python Installation Error"
        for item in conversations.get_json()
    )

    client.get("/logout")
    with patch("app.enforce_limit", return_value=None):
        login_response = client.post("/login", data={
            "email": smart_title_owner["email"],
            "password": "Title-test-123!",
        })
    assert login_response.get_json()["success"] is True
    assert any(
        item["id"] == conversation_id and item["title"] == "Python Installation Error"
        for item in client.get("/conversations").get_json()
    )


def test_historical_titles_are_not_enrolled_or_overwritten(smart_title_owner):
    conn = connect_db()
    cursor = conn.execute(
        "INSERT INTO conversations (title, user_id) VALUES (?, ?)",
        ("Preserved Historical Title", smart_title_owner["id"]),
    )
    conversation_id = cursor.lastrowid
    conn.commit()
    conn.close()
    add_exchange(conversation_id, "Discuss Flask sessions", "Use secure cookies.")
    add_exchange(conversation_id, "Discuss CSRF", "Use CSRF tokens.")

    result = run_smart_title_generation(
        smart_title_owner["id"], conversation_id,
        lambda *args, **kwargs: "Replacement Title",
    )
    assert result["status"] == "waiting"
    assert get_conversation_title(conversation_id) == "Preserved Historical Title"


def test_title_output_and_context_are_bounded_and_xss_safe():
    assert sanitize_generated_title('<script>alert(1)</script>') is None
    assert sanitize_generated_title("Title: Useful Flask Session Security") == (
        "Useful Flask Session Security"
    )
    assert sanitize_generated_title("Quick Question") is None
    context = {
        "title": "New Chat",
        "messages": [
            {"role": "user", "message": "x" * 1000},
            {"role": "assistant", "message": "y" * 1000},
        ] * 10,
    }
    prompt = build_title_prompt(context, "initial")[1]["content"]
    assert len(prompt) <= 2600


def test_sqlite_and_postgresql_smart_title_schema_contracts():
    conn = connect_db()
    columns = {
        row[1] for row in conn.execute("PRAGMA table_info(conversation_title_state)").fetchall()
    }
    conn.close()
    assert {"conversation_id", "source", "generation_count", "claim_token"} <= columns
    assert POSTGRESQL_SCHEMA_VERSION >= 11
    postgresql_sql = " ".join(_VERSION_11_STATEMENTS)
    assert "conversation_title_state" in postgresql_sql
    assert "ON DELETE CASCADE" in postgresql_sql


def test_frontend_updates_plain_text_without_refresh_or_animation():
    source = (ROOT / "static" / "smart_titles.js").read_text(encoding="utf-8")
    application = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
    command_menu = (ROOT / "static" / "keyboard_shortcuts.js").read_text(encoding="utf-8")
    template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
    assert "titleNode.textContent = safeTitle" in source
    assert "innerHTML" not in source
    assert "/api/conversations/${id}/title" in source
    assert "classList.add" not in source
    assert "await window.loadConversations()" in source
    assert "12000" in source
    assert 'fetch("/conversations", {cache: "no-store"})' in application
    assert "/api/conversations/search" in command_menu
    assert "veyro:conversation-title-updated" in command_menu
    assert "smart_titles.js" in template


def test_frontend_apply_title_targets_only_the_requested_sidebar_row():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is unavailable")
    source_path = ROOT / "static" / "smart_titles.js"
    harness = r"""
const fs = require("fs");
const titleNode = {textContent: "New Chat"};
const row = {
  _veyroChatItem: {title: "New Chat"},
  querySelector(selector) { return selector === ".recent-chat-title" ? titleNode : null; }
};
let selectorSeen = null;
let eventSeen = null;
global.window = global;
global.CSS = {escape(value) { return String(value); }};
global.CustomEvent = class { constructor(type, options) { this.type = type; this.detail = options.detail; } };
global.document = {
  querySelector(selector) {
    selectorSeen = selector;
    return selector.includes('data-chat-id="42"') ? row : null;
  },
  dispatchEvent(event) { eventSeen = event; }
};
eval(fs.readFileSync(process.argv[1], "utf8"));
const applied = global.VeyroSmartTitles.applyTitle(42, "Python Installation Error");
console.log(JSON.stringify({
  applied,
  selectorSeen,
  text: titleNode.textContent,
  cachedTitle: row._veyroChatItem.title,
  eventType: eventSeen && eventSeen.type,
  eventId: eventSeen && eventSeen.detail.conversationId
}));
"""
    completed = subprocess.run(
        [node, "-e", harness, str(source_path)],
        capture_output=True, text=True, timeout=15, check=True,
    )
    result = json.loads(completed.stdout)
    assert result == {
        "applied": True,
        "selectorSeen": '.recent-chat[data-chat-id="42"]',
        "text": "Python Installation Error",
        "cachedTitle": "Python Installation Error",
        "eventType": "veyro:conversation-title-updated",
        "eventId": 42,
    }

