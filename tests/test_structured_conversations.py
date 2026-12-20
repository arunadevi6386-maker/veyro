"""Security and persistence checks for structured replies through Flask."""

import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from app import app
from database import create_conversation, load_message_records, save_message
from services.ai import ProviderTextStream
from services.structured_responses import find_option_group, validate_response_components


def fenced(value, language="veyro"):
    return f"```{language}\n{json.dumps(value, ensure_ascii=False)}\n```"


def choices(mode="single"):
    return {"version": 1, "type": "options", "mode": mode, "title": "Choose a direction", "options": [
        {"id": "clear", "label": "Clear", "description": "Minimal and direct", "icon": "tip"},
        {"id": "warm", "label": "Warm", "description": "Approachable", "icon": "info"},
        {"id": "bold", "label": "Bold"},
        {"id": "quiet", "label": "Quiet"},
    ]}


def client_for(user, conversation):
    client = app.test_client()
    with client.session_transaction() as session:
        session.update(user_id=user, role="user", conversation_id=conversation)
    return client


@pytest.mark.parametrize("kind", ["bar", "line", "pie", "doughnut"])
def test_chart_grounding_accepts_real_data_and_rejects_non_numeric_or_unproven_values(kind):
    chart = {"type": kind, "title": "Actual figures", "labels": ["A", "B"], "values": [12, 15], "unit": "USD"}
    assert f'"chart_type":"{kind}"' in validate_response_components(
        fenced(chart, "chart"), evidence_text="A $12, B $15.",
    )
    for invalid in ([True, 15], ["12", 15], [12, 99], [12, float("inf")]):
        assert "could not be displayed" in validate_response_components(
            fenced(dict(chart, values=invalid), "chart"), evidence_text="A $12, B $15.",
        )


def test_unsafe_visuals_and_incomplete_actions_are_not_activated():
    image = {"version": 1, "type": "visual", "kind": "image", "image": 1, "alt": "Chart screenshot"}
    fixed = validate_response_components(fenced(image), images=["user-attachment-verified"])
    assert '"attachment_id":"user-attachment-verified"' in fixed
    assert "could not be displayed" in validate_response_components(fenced({
        **image, "image": "javascript:void(0)",
    }), images=["user-attachment-verified"])
    assert "could not be displayed" in validate_response_components(fenced(choices())[:-3])
    assert find_option_group(fenced(choices())[:-3]) is None
    assert validate_response_components("Plain **Markdown** with नमस्ते") == "Plain **Markdown** with नमस्ते"
    group = dict(choices(), action="external")
    assert '"action"' not in validate_response_components(fenced(group))


@pytest.mark.parametrize("mode,ids", [("single", ["warm"]), ("multiple", ["warm", "clear"])])
def test_option_continuation_is_authoritative_and_persists(browser_owner, monkeypatch, mode, ids):
    conv = create_conversation(browser_owner, "Options")
    def stream(_messages, **_kwargs):
        reply = fenced(choices(mode)) if len(load_message_records(conv)) == 1 else "Proceed with the saved options."
        return ProviderTextStream("fixture", "fixture", iter([reply]))
    monkeypatch.setattr("app.stream_text", stream)
    client = client_for(browser_owner, conv)
    def ask(data):
        return client.post("/ask", data={"chat_stream": "true", "conversation_id": conv, **data})
    first = ask({"message": "Please let me choose a design"})
    frames = [json.loads(line) for line in first.get_data(as_text=True).splitlines()]
    initial = frames[-1]
    assert initial["type"] == "final" and find_option_group(initial["reply"])["mode"] == mode
    selection = {"message_id": initial["assistant_message_id"], "option_ids": ids}
    other = create_conversation(browser_owner, "Other chat")
    response = ask({"conversation_id": other, "message": "Not authoritative",
                    "option_selection": json.dumps(selection)})
    assert response.status_code == 403
    response = ask({"message": "Not authoritative", "option_selection": json.dumps(
        dict(selection, option_ids=["unknown"])
    )})
    assert response.status_code == 400
    response = ask({"message": "Not authoritative", "option_selection": json.dumps(selection)})
    result = [json.loads(line) for line in response.get_data(as_text=True).splitlines()]
    assert result[0]["type"] == "accepted"
    assert set(result[0]["selected_context"]["choice_ids"]) == set(ids)
    assert result[-1]["type"] == "final"
    records = load_message_records(conv, browser_owner)
    assert records[2]["message"].startswith("My selection: ")
    assert "Warm" in records[2]["selected_context"]["text"]
    assert set(client.get(f"/conversation/{conv}").get_json()[2]["selected_context"]["choice_ids"]) == set(ids)
    response = ask({"message": "Not authoritative", "option_selection": json.dumps(selection)})
    assert response.status_code == 409
    assert len(load_message_records(conv, browser_owner)) == 4


def test_concurrent_option_submission_can_create_only_one_turn(browser_owner, monkeypatch):
    conv = create_conversation(browser_owner, "Concurrent choices")
    source = save_message(conv, "assistant", fenced(choices()))
    monkeypatch.setattr("app.complete_text", lambda *_args, **_kwargs: "Continuing.")

    def submit():
        with client_for(browser_owner, conv) as client:
            return client.post("/ask", data={"conversation_id": conv, "message": "Ignored",
                "option_selection": json.dumps({"message_id": source, "option_ids": ["warm"]})}).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: submit(), range(2))) == [200, 409]
    assert [row["role"] for row in load_message_records(conv)] == ["assistant", "user", "assistant"]
