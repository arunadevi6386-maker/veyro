import uuid

import pytest

from services.shortcuts.engine import (
    WorkflowCancelled,
    WorkflowExecutionError,
    WorkflowValidationError,
    execute_workflow,
    validate_workflow,
)
from services.shortcuts.registry import ACTION_REGISTRY, CATEGORIES, TEMPLATES, validate_registry


@pytest.fixture
def shortcut_users():
    from database import create_user, delete_user, get_user_by_email

    users = []
    for label in ("owner", "other"):
        email = f"shortcuts-{label}-{uuid.uuid4().hex}@example.com"
        create_user(label.title(), email, "shortcut-test-password")
        users.append(get_user_by_email(email)["id"])
    yield users
    for user_id in users:
        delete_user(user_id)


@pytest.fixture
def shortcut_client(shortcut_users, monkeypatch):
    from app import app

    client = app.test_client()
    with client.session_transaction() as browser_session:
        browser_session["user_id"] = shortcut_users[0]
        browser_session["role"] = "user"
    monkeypatch.setitem(
        app.extensions,
        "shortcuts_ai_executor",
        lambda prompt, system="": f"AI RESULT: {prompt}",
    )
    return client


def personal_payload(name="My flow"):
    return {
        "name": name,
        "description": "A focused test workflow",
        "icon": "sparkles",
        "actions": [
            {"id": "input", "type": "accept_text", "config": {}},
            {"id": "trim", "type": "transform_text", "config": {"operation": "uppercase"}, "input": {"source": "previous"}},
            {"id": "result", "type": "display_result", "config": {"title": "Done"}, "input": {"source": "previous"}},
        ],
    }


def test_template_registry_has_72_unique_valid_templates_in_12_categories():
    assert len(TEMPLATES) == 72
    assert len({item["id"] for item in TEMPLATES}) == 72
    assert {item["category"] for item in TEMPLATES} == set(CATEGORIES)
    assert validate_registry() == []


def test_registry_never_exposes_actions_for_missing_integrations():
    unavailable = [item for item in TEMPLATES if item["availability"] == "setup_required"]
    assert len(unavailable) == 20
    assert all(not item["actions"] for item in unavailable)
    assert all(item["availability_note"] for item in unavailable)


def test_action_registry_is_declarative_and_bounded():
    assert set(ACTION_REGISTRY) == {
        "accept_text", "compose_prompt", "ask_ai", "transform_text",
        "confirm", "open_feature", "display_result",
    }
    assert "javascript" not in ACTION_REGISTRY
    assert "python" not in ACTION_REGISTRY


def test_workflow_validation_rejects_forward_or_unknown_output_references():
    with pytest.raises(WorkflowValidationError, match="references unavailable output"):
        validate_workflow([
            {"id": "first", "type": "display_result", "config": {}, "input": {"source": "action:later"}},
            {"id": "later", "type": "accept_text", "config": {}},
        ])


def test_workflow_validation_rejects_more_than_12_actions():
    with pytest.raises(WorkflowValidationError, match="up to 12"):
        validate_workflow([
            {"id": f"step_{index}", "type": "accept_text", "config": {}}
            for index in range(13)
        ])


def test_execution_preserves_action_order_and_propagates_output():
    calls = []
    actions = [
        {"id": "input", "type": "accept_text", "config": {}},
        {"id": "prompt", "type": "compose_prompt", "config": {"instruction": "Improve:"}},
        {"id": "ai", "type": "ask_ai", "config": {}},
        {"id": "result", "type": "display_result", "config": {"title": "Polished"}},
    ]
    result = execute_workflow(
        actions,
        "draft",
        ai_executor=lambda prompt, system="": calls.append(prompt) or "finished",
    )
    assert calls == ["Improve:\n\ndraft"]
    assert result["output"] == "finished"
    assert result["title"] == "Polished"
    assert [step["id"] for step in result["steps"]] == ["input", "prompt", "ai", "result"]


def test_execution_honors_cancellation_between_actions():
    with pytest.raises(WorkflowCancelled):
        execute_workflow(
            [{"id": "input", "type": "accept_text", "config": {}}],
            "text",
            ai_executor=lambda prompt, system="": prompt,
            cancel_check=lambda: True,
        )


def test_confirmation_action_stops_until_explicitly_confirmed():
    actions = [
        {"id": "input", "type": "accept_text", "config": {}},
        {"id": "confirm", "type": "confirm", "config": {"message": "Continue?"}},
        {"id": "result", "type": "display_result", "config": {}},
    ]
    with pytest.raises(WorkflowExecutionError) as caught:
        execute_workflow(actions, "text", ai_executor=lambda prompt, system="": prompt)
    assert caught.value.code == "confirmation_required"
    assert execute_workflow(actions, "text", ai_executor=lambda prompt, system="": prompt, confirmed=True)["output"] == "text"


def test_shortcuts_page_requires_login():
    from app import app

    response = app.test_client().get("/shortcuts")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_bootstrap_requires_login():
    from app import app

    response = app.test_client().get("/api/shortcuts/bootstrap")
    assert response.status_code == 401
    assert response.get_json()["error_code"] == "unauthorized"


def test_shortcuts_page_renders_workspace_assets(shortcut_client):
    response = shortcut_client.get("/shortcuts")
    assert response.status_code == 200
    assert b"Explore shortcuts" in response.data
    assert b"shortcuts.css" in response.data
    assert b"shortcuts.js" in response.data


def test_bootstrap_returns_gallery_actions_and_categories(shortcut_client):
    payload = shortcut_client.get("/api/shortcuts/bootstrap").get_json()
    assert len(payload["templates"]) == 72
    assert len(payload["categories"]) == 12
    assert "ask_ai" in payload["actions"]
    assert payload["limits"]["max_actions"] == 12


def test_favorite_persists_and_is_scoped_to_current_user(shortcut_client, shortcut_users):
    assert shortcut_client.put("/api/shortcuts/favorites/ai.ask", json={"favorite": True}).status_code == 200
    owner = shortcut_client.get("/api/shortcuts/bootstrap").get_json()
    assert next(item for item in owner["templates"] if item["id"] == "ai.ask")["favorite"] is True

    with shortcut_client.session_transaction() as browser_session:
        browser_session["user_id"] = shortcut_users[1]
    other = shortcut_client.get("/api/shortcuts/bootstrap").get_json()
    assert next(item for item in other["templates"] if item["id"] == "ai.ask")["favorite"] is False


def test_create_edit_duplicate_and_delete_personal_shortcut(shortcut_client):
    created_response = shortcut_client.post("/api/shortcuts", json=personal_payload())
    assert created_response.status_code == 201
    created = created_response.get_json()["shortcut"]
    assert created["name"] == "My flow"

    edited = personal_payload("Edited flow")
    update_response = shortcut_client.patch(f"/api/shortcuts/{created['id']}", json=edited)
    assert update_response.status_code == 200
    assert update_response.get_json()["shortcut"]["name"] == "Edited flow"

    duplicate_response = shortcut_client.post(f"/api/shortcuts/{created['id']}/duplicate", json={})
    assert duplicate_response.status_code == 201
    assert duplicate_response.get_json()["shortcut"]["name"] == "Edited flow Copy"

    assert shortcut_client.delete(f"/api/shortcuts/{created['id']}").status_code == 200
    assert shortcut_client.get(f"/api/shortcuts/{created['id']}").status_code == 404


def test_cross_user_cannot_read_modify_or_delete_private_shortcut(shortcut_client, shortcut_users):
    shortcut = shortcut_client.post("/api/shortcuts", json=personal_payload()).get_json()["shortcut"]
    with shortcut_client.session_transaction() as browser_session:
        browser_session["user_id"] = shortcut_users[1]
    assert shortcut_client.get(f"/api/shortcuts/{shortcut['id']}").status_code == 404
    assert shortcut_client.patch(f"/api/shortcuts/{shortcut['id']}", json=personal_payload("stolen")).status_code == 404
    assert shortcut_client.delete(f"/api/shortcuts/{shortcut['id']}").status_code == 404


def test_runnable_template_executes_through_injected_veyro_ai(shortcut_client):
    response = shortcut_client.post("/api/shortcuts/run", json={
        "target_type": "template",
        "target_id": "ai.summarize",
        "input": "A long source",
        "run_token": f"run_{uuid.uuid4().hex}",
    })
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "completed"
    assert payload["result"]["output"].startswith("AI RESULT:")
    assert payload["result"]["action_count"] == 4


def test_missing_integration_is_never_executed(shortcut_client, monkeypatch):
    from app import app

    calls = []
    monkeypatch.setitem(app.extensions, "shortcuts_ai_executor", lambda prompt, system="": calls.append(prompt))
    response = shortcut_client.post("/api/shortcuts/run", json={
        "target_type": "template",
        "target_id": "documents.summarize-pdf",
        "input": "anything",
        "run_token": f"run_{uuid.uuid4().hex}",
    })
    assert response.status_code == 409
    assert response.get_json()["error_code"] == "integration_required"
    assert calls == []


def test_duplicate_run_token_is_rejected_without_second_execution(shortcut_client, monkeypatch):
    from app import app

    calls = []
    monkeypatch.setitem(app.extensions, "shortcuts_ai_executor", lambda prompt, system="": calls.append(prompt) or "ok")
    token = f"run_{uuid.uuid4().hex}"
    data = {"target_type": "template", "target_id": "ai.ask", "input": "hello", "run_token": token}
    assert shortcut_client.post("/api/shortcuts/run", json=data).status_code == 200
    duplicate = shortcut_client.post("/api/shortcuts/run", json=data)
    assert duplicate.status_code == 409
    assert duplicate.get_json()["error_code"] == "duplicate_run"
    assert len(calls) == 1


def test_personal_shortcut_runs_without_ai_when_it_uses_local_actions(shortcut_client):
    shortcut = shortcut_client.post("/api/shortcuts", json=personal_payload()).get_json()["shortcut"]
    response = shortcut_client.post("/api/shortcuts/run", json={
        "target_type": "shortcut", "target_id": shortcut["id"], "input": "hello world",
        "run_token": f"run_{uuid.uuid4().hex}",
    })
    assert response.status_code == 200
    assert response.get_json()["result"]["output"] == "HELLO WORLD"


def test_index_navigation_links_to_shortcuts(shortcut_client):
    response = shortcut_client.get("/")
    assert response.status_code == 200
    assert b'id="shortcutsNav"' in response.data
    assert b'href="/shortcuts"' in response.data
