import pathlib
import json
import unittest
import uuid
from unittest.mock import patch

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import (
    acquire_assistant_regeneration_lock,
    connect_db,
    create_conversation,
    create_user,
    delete_user,
    load_message_records,
    init_db,
    release_assistant_regeneration_lock,
    save_message,
    get_assistant_message_sources,
)
from services.ai import ProviderRateLimitError
from services.database_compat import CompatibilityRow


ROOT = pathlib.Path(__file__).resolve().parents[1]


class MessageInteractionRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:12]
        self.user_a = self._create_user(f"message-a-{suffix}@example.com")
        self.user_b = self._create_user(f"message-b-{suffix}@example.com")
        self.conversation_a = create_conversation(self.user_a, "Message actions")
        self.conversation_b = create_conversation(self.user_b, "Other user")
        self.prompt_id = save_message(self.conversation_a, "user", "Original prompt")
        self.assistant_id = save_message(
            self.conversation_a,
            "assistant",
            "Original answer",
        )

    def tearDown(self):
        for user_id in (self.user_a, self.user_b):
            try:
                delete_user(user_id)
            except Exception:
                pass

    def _create_user(self, email):
        create_user(email.split("@")[0], email, "test-pass-123")
        from database import get_user_by_email

        return get_user_by_email(email)["id"]

    def _login(self, user_id, conversation_id):
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = user_id
            session_data["role"] = "user"
            session_data["conversation_id"] = conversation_id

    def _feedback(self, rating):
        return self.client.post(
            "/message_feedback",
            json={
                "conversation_id": self.conversation_a,
                "assistant_message_id": self.assistant_id,
                "rating": rating,
            },
        )

    def test_conversation_returns_stable_ids_and_current_users_feedback_only(self):
        self._login(self.user_a, self.conversation_a)
        self.assertEqual(self._feedback("good").status_code, 200)

        response = self.client.get(f"/conversation/{self.conversation_a}")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual([item["id"] for item in payload], [self.prompt_id, self.assistant_id])
        self.assertEqual(payload[0]["feedback"], None)
        self.assertEqual(payload[1]["feedback"], "good")

    def test_home_renders_the_selected_context_chip_in_the_visible_composer(self):
        self._login(self.user_a, self.conversation_a)
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        chip_index = page.index('id="selectedContextChip"')
        input_box_index = page.index('class="input-box"')
        textarea_index = page.index('id="message"')
        media_panel_index = page.index('id="mediaGenerationPanel"')

        self.assertEqual(page.count('id="selectedContextChip"'), 1)
        self.assertLess(input_box_index, chip_index)
        self.assertLess(chip_index, textarea_index)
        self.assertLess(textarea_index, media_panel_index)

        chip_markup = page[chip_index:textarea_index]
        self.assertIn('class="selected-context-chip"', chip_markup)
        self.assertIn("hidden", chip_markup)
        self.assertIn("Asked about", chip_markup)

    def test_feedback_migration_is_idempotent_and_has_required_columns(self):
        init_db()
        init_db()
        conn = connect_db()
        try:
            columns = {
                row[1]
                for row in conn.execute("PRAGMA table_info(assistant_message_feedback)")
            }
            self.assertTrue({
                "user_id",
                "conversation_id",
                "assistant_message_id",
                "rating",
                "created_at",
                "updated_at",
            }.issubset(columns))
        finally:
            conn.close()

    def test_feedback_create_change_remove_and_rejects_foreign_conversation(self):
        self._login(self.user_a, self.conversation_a)
        self.assertEqual(self._feedback("good").get_json()["rating"], "good")
        self.assertEqual(self._feedback("bad").get_json()["rating"], "bad")
        self.assertIsNone(self._feedback("bad").get_json()["rating"])

        self._login(self.user_b, self.conversation_b)
        forbidden = self.client.post(
            "/message_feedback",
            json={
                "conversation_id": self.conversation_a,
                "assistant_message_id": self.assistant_id,
                "rating": "good",
            },
        )
        self.assertEqual(forbidden.status_code, 403)

    @patch("app.complete_text", return_value="Contextual answer")
    @patch("app.enforce_limit", return_value=None)
    def test_ask_persists_owned_selected_context_and_sends_it_as_reference(
        self, _limited, mock_complete
    ):
        self._login(self.user_a, self.conversation_a)
        response = self.client.post(
            "/ask",
            data={
                "message": "What does this mean?",
                "conversation_id": str(self.conversation_a),
                "selected_context": json.dumps({
                    "message_id": self.assistant_id,
                    "text": "Original answer",
                }),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["selected_context"], {
            "message_id": self.assistant_id,
            "text": "Original answer",
        })
        records = load_message_records(self.conversation_a, self.user_a)
        self.assertEqual(records[-2]["message"], "What does this mean?")
        self.assertEqual(records[-2]["selected_context"], {
            "message_id": self.assistant_id,
            "text": "Original answer",
        })
        reloaded = self.client.get(f"/conversation/{self.conversation_a}")
        self.assertEqual(reloaded.status_code, 200)
        reloaded_user_message = next(
            row for row in reloaded.get_json()
            if row["id"] == records[-2]["id"]
        )
        self.assertEqual(reloaded_user_message["selected_context"], {
            "message_id": self.assistant_id,
            "text": "Original answer",
        })
        provider_messages = mock_complete.call_args.args[0]
        self.assertIn("Original answer", provider_messages[-1]["content"])
        self.assertIn("What does this mean?", provider_messages[-1]["content"])
        self.assertIn("quoted user-provided content", provider_messages[-1]["content"])

    @patch("app.enforce_limit", return_value=None)
    def test_ask_rejects_selected_context_from_another_user(self, _limited):
        self._login(self.user_a, self.conversation_a)
        foreign_assistant_id = save_message(
            self.conversation_b, "assistant", "Private answer"
        )
        response = self.client.post(
            "/ask",
            data={
                "message": "Explain this",
                "conversation_id": str(self.conversation_a),
                "selected_context": json.dumps({
                    "message_id": foreign_assistant_id,
                    "text": "Private answer",
                }),
            },
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(load_message_records(self.conversation_a), [
            {"id": self.prompt_id, "role": "user", "message": "Original prompt", "attachments": []},
            {"id": self.assistant_id, "role": "assistant", "message": "Original answer", "attachments": []},
        ])

    def test_pin_state_survives_listing_reload_and_unpin(self):
        newer_conversation = create_conversation(self.user_a, "Newer unpinned chat")
        self._login(self.user_a, self.conversation_a)
        pinned = self.client.post(
            "/pin_chat",
            json={"id": self.conversation_a, "pinned": True},
        )
        self.assertEqual(pinned.status_code, 200)
        self.assertEqual(pinned.get_json(), {"success": True, "pinned": True})

        reloaded = self.client.get("/conversations")
        self.assertEqual(reloaded.status_code, 200)
        conversations = reloaded.get_json()
        pinned_row = next(item for item in conversations if item["id"] == self.conversation_a)
        self.assertTrue(pinned_row["pinned"])
        self.assertEqual(conversations[0]["id"], self.conversation_a)
        self.assertIn(newer_conversation, [item["id"] for item in conversations])

        unpinned = self.client.post(
            "/pin_chat",
            json={"id": self.conversation_a, "pinned": False},
        )
        self.assertEqual(unpinned.status_code, 200)
        refreshed = self.client.get("/conversations").get_json()
        self.assertFalse(next(
            item for item in refreshed if item["id"] == self.conversation_a
        )["pinned"])

    @patch("app.complete_text", side_effect=["First reply", "Edited reply"])
    @patch("app.enforce_limit", return_value=None)
    def test_edit_and_resend_keeps_original_history_without_duplicate_rows(
        self,
        _limited,
        _complete,
    ):
        self._login(self.user_a, self.conversation_a)
        first = self.client.post("/ask", data={"message": "Original draft"})
        edited = self.client.post("/ask", data={"message": "Edited draft"})

        self.assertEqual(first.status_code, 200)
        self.assertEqual(edited.status_code, 200)
        records = load_message_records(self.conversation_a)
        user_messages = [row["message"] for row in records if row["role"] == "user"]
        self.assertEqual(user_messages, ["Original prompt", "Original draft", "Edited draft"])
        self.assertEqual(len(records), 6)

    @patch("app.complete_text", return_value="Regenerated answer")
    @patch("app.enforce_limit", return_value=None)
    def test_regeneration_replaces_only_assistant_message(self, _limited, mock_complete):
        self._login(self.user_a, self.conversation_a)
        response = self.client.post(
            "/regenerate_response",
            json={
                "conversation_id": self.conversation_a,
                "assistant_message_id": self.assistant_id,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["assistant_message_id"], self.assistant_id)
        records = load_message_records(self.conversation_a, self.user_a)
        self.assertEqual([(row["id"], row["role"]) for row in records], [
            (self.prompt_id, "user"),
            (self.assistant_id, "assistant"),
        ])
        self.assertEqual(records[-1]["message"], "Regenerated answer")
        provider_messages = mock_complete.call_args.args[0]
        self.assertEqual(provider_messages[-1], {
            "role": "user",
            "content": "Original prompt",
        })
        self.assertEqual(
            get_assistant_message_sources(self.user_a, self.assistant_id),
            [],
        )

    @patch("app.complete_text", return_value="PostgreSQL-compatible regeneration")
    @patch("app.enforce_limit", return_value=None)
    @patch(
        "app.load_messages_before",
        return_value=[CompatibilityRow({"role": "user", "message": "Original prompt"})],
    )
    def test_regeneration_reads_postgresql_compatibility_rows_by_column_name(
        self, _rows, _limited, mock_complete
    ):
        self._login(self.user_a, self.conversation_a)
        response = self.client.post(
            "/regenerate_response",
            json={
                "conversation_id": self.conversation_a,
                "assistant_message_id": self.assistant_id,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(mock_complete.call_args.args[0][-1], {
            "role": "user",
            "content": "Original prompt",
        })

    @patch(
        "app.complete_text",
        side_effect=["New reply", "First replacement", "Second replacement"],
    )
    @patch("app.enforce_limit", return_value=None)
    def test_ask_contract_regenerates_new_reloaded_and_replacement_reply(
        self, _limited, _complete
    ):
        self._login(self.user_a, self.conversation_a)
        asked = self.client.post("/ask", data={"message": "Contract prompt"})
        self.assertEqual(asked.status_code, 200)
        ask_payload = asked.get_json()
        assistant_id = ask_payload["assistant_message_id"]
        self.assertIsInstance(assistant_id, int)
        self.assertGreater(assistant_id, 0)
        self.assertIsInstance(ask_payload["user_message_id"], int)

        first_regeneration = self.client.post(
            "/regenerate_response",
            json={
                "conversation_id": ask_payload["conversation_id"],
                "assistant_message_id": assistant_id,
            },
        )
        self.assertEqual(first_regeneration.status_code, 200)

        reloaded = self.client.get(f"/conversation/{ask_payload['conversation_id']}")
        self.assertEqual(reloaded.status_code, 200)
        reloaded_assistant = next(
            row for row in reloaded.get_json() if row["id"] == assistant_id
        )
        self.assertEqual(reloaded_assistant["role"], "assistant")
        self.assertEqual(reloaded_assistant["content"], "First replacement")

        second_regeneration = self.client.post(
            "/regenerate_response",
            json={
                "conversation_id": ask_payload["conversation_id"],
                "assistant_message_id": assistant_id,
            },
        )
        self.assertEqual(second_regeneration.status_code, 200)
        records = load_message_records(self.conversation_a, self.user_a)
        self.assertEqual(len(records), 4)
        self.assertEqual(records[-2]["id"], ask_payload["user_message_id"])
        self.assertEqual(records[-2]["message"], "Contract prompt")
        self.assertEqual(records[-1]["id"], assistant_id)
        self.assertEqual(records[-1]["message"], "Second replacement")

    @patch("app.complete_text", return_value="Earlier response regenerated")
    @patch("app.enforce_limit", return_value=None)
    def test_regeneration_can_replace_an_older_eligible_assistant_row(self, _limited, mock_complete):
        follow_up_prompt = save_message(self.conversation_a, "user", "Follow-up prompt")
        follow_up_answer = save_message(self.conversation_a, "assistant", "Follow-up answer")
        self._login(self.user_a, self.conversation_a)

        response = self.client.post(
            "/regenerate_response",
            json={
                "conversation_id": self.conversation_a,
                "assistant_message_id": self.assistant_id,
            },
        )

        self.assertEqual(response.status_code, 200)
        records = load_message_records(self.conversation_a, self.user_a)
        self.assertEqual(len(records), 4)
        self.assertEqual(records[1]["id"], self.assistant_id)
        self.assertEqual(records[1]["message"], "Earlier response regenerated")
        self.assertEqual(records[2]["id"], follow_up_prompt)
        self.assertEqual(records[3]["id"], follow_up_answer)
        self.assertEqual(mock_complete.call_args.args[0][-1]["content"], "Original prompt")

    @patch("app.enforce_limit", return_value=None)
    def test_regeneration_rejects_invalid_or_foreign_assistant_ids(self, _limited):
        foreign_assistant_id = save_message(self.conversation_b, "assistant", "Private answer")
        self._login(self.user_a, self.conversation_a)
        for assistant_message_id in (foreign_assistant_id, 999999999):
            response = self.client.post(
                "/regenerate_response",
                json={
                    "conversation_id": self.conversation_a,
                    "assistant_message_id": assistant_message_id,
                },
            )
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.get_json()["error"], "This response cannot be regenerated.")

    @patch(
        "app.complete_text",
        side_effect=ProviderRateLimitError("openrouter", "text_primary", retry_after=3),
    )
    @patch("app.enforce_limit", return_value=None)
    def test_regeneration_rate_limit_keeps_old_response(self, _limited, _complete):
        self._login(self.user_a, self.conversation_a)
        response = self.client.post(
            "/regenerate_response",
            json={
                "conversation_id": self.conversation_a,
                "assistant_message_id": self.assistant_id,
            },
        )
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.get_json()["retry_after"], 3)
        self.assertEqual(load_message_records(self.conversation_a)[-1]["message"], "Original answer")

    @patch("app.complete_text", side_effect=RuntimeError("provider details"))
    @patch("app.enforce_limit", return_value=None)
    def test_regeneration_provider_failure_keeps_old_response(self, _limited, _complete):
        self._login(self.user_a, self.conversation_a)
        response = self.client.post(
            "/regenerate_response",
            json={
                "conversation_id": self.conversation_a,
                "assistant_message_id": self.assistant_id,
            },
        )
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.get_json(), {
            "error": "Something went wrong. Please try again."
        })
        self.assertEqual(load_message_records(self.conversation_a)[-1]["message"], "Original answer")

    @patch("app.enforce_limit", return_value=None)
    def test_regeneration_rejects_a_concurrent_request(self, _limited):
        self._login(self.user_a, self.conversation_a)
        self.assertTrue(acquire_assistant_regeneration_lock(self.user_a, self.assistant_id))
        try:
            response = self.client.post(
                "/regenerate_response",
                json={
                    "conversation_id": self.conversation_a,
                    "assistant_message_id": self.assistant_id,
                },
            )
        finally:
            release_assistant_regeneration_lock(self.assistant_id)
        self.assertEqual(response.status_code, 409)


class MessageInteractionStaticTests(unittest.TestCase):
    def test_ask_veyro_activation_snapshots_before_cleanup_and_uses_responsive_action_host(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        activation_scope = script.split("function activateAskVeyroSelection(action)", 1)[1]
        activation_scope = activation_scope.split("function showAskVeyroSelectionAction", 1)[0]
        success_scope = activation_scope.split(
            "// Attach before removing the transient pill/range.", 1
        )[1]
        show_scope = script.split("function showAskVeyroSelectionAction(context)", 1)[1]
        show_scope = show_scope.split("function refreshAskVeyroSelection", 1)[0]
        mobile_scope = script.split("function positionAskVeyroSelectionAction(action, rect)", 1)[1]
        mobile_scope = mobile_scope.split("function activateAskVeyroSelection", 1)[0]

        # This is the event-order regression: use durable state and attach it
        # before transient selection/pill cleanup can run.
        self.assertIn("const selected = { ...activeAskVeyroSelection };", activation_scope)
        self.assertLess(
            success_scope.index("attachSelectedContext(selected);"),
            success_scope.index("dismissAskVeyroSelection(true);"),
        )
        self.assertLess(
            success_scope.index("dismissAskVeyroSelection(true);"),
            success_scope.index("if (input) input.focus();"),
        )
        self.assertIn("isActivatingAskVeyroSelection", activation_scope)
        self.assertIn('action.addEventListener("pointerdown"', show_scope)
        self.assertIn("activateAskVeyroSelection(action);", show_scope)
        self.assertIn("Keyboard Enter/Space", show_scope)
        self.assertIn("isMobileFloatingChatActionLayout()", mobile_scope)
        self.assertIn('action.classList.add("ask-veyro-selection-action-mobile")', mobile_scope)
        self.assertIn('action.style.removeProperty("top")', mobile_scope)
        self.assertIn("function getAskVeyroActionHost()", script)
        self.assertIn("const actionHost = getAskVeyroActionHost();", show_scope)

    def test_selected_context_chip_state_transitions_keep_the_composer_clean(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

        render_scope = script.split("function renderSelectedContextChip()", 1)[1]
        render_scope = render_scope.split("function clearSelectedContext()", 1)[0]
        clear_scope = script.split("function clearSelectedContext()", 1)[1]
        clear_scope = clear_scope.split("function attachSelectedContext", 1)[0]
        attach_scope = script.split("function attachSelectedContext(context)", 1)[1]
        attach_scope = attach_scope.split("if (removeSelectedContext)", 1)[0]
        show_scope = script.split("function showAskVeyroSelectionAction(context)", 1)[1]
        show_scope = show_scope.split("function refreshAskVeyroSelection", 1)[0]
        send_scope = script.split("async function sendMessage(options = {})", 1)[1]
        queued_send_scope = send_scope.split("requestState.element = userMessageElement;", 1)[1]
        queued_send_scope = queued_send_scope.split("showTyping(requestState);", 1)[0]
        failure_scope = send_scope.split("} catch (err) {", 1)[1]
        failure_scope = failure_scope.split("} finally {", 1)[0]
        sent_context_scope = script.split("function clearSelectedContextForSentMessage(selectedContext)", 1)[1]
        sent_context_scope = sent_context_scope.split("function releaseRequestAttachments", 1)[0]
        finish_scope = script.split("function finishAskRequest(requestState)", 1)[1]
        finish_scope = finish_scope.split("function abortActiveAskRequest", 1)[0]
        load_scope = script.split("async function loadConversation(id)", 1)[1]
        load_scope = load_scope.split("// NEW CHAT", 1)[0]
        new_chat_scope = script.split("newChatBtn.onclick = async function ()", 1)[1]
        new_chat_scope = new_chat_scope.split('fetch("/new_chat"', 1)[0]

        # The renderer is the sole place that changes chip visibility. A null or
        # empty context clears the preview and removes the component from layout.
        self.assertIn("let composerSelectedContext = null;", script)
        self.assertIn("const preview = selectedContextPreviewText(composerSelectedContext?.text);", render_scope)
        self.assertIn("composerSelectedContext = null;", render_scope)
        self.assertIn('selectedContextPreview.textContent = "";', render_scope)
        self.assertIn("selectedContextChip.hidden = true;", render_scope)
        self.assertIn("selectedContextChip.hidden = false;", render_scope)
        self.assertIn("composerSelectedContext = {", attach_scope)
        self.assertIn("renderSelectedContextChip();", attach_scope)
        # Browser selection only creates the floating action; no composer
        # context is attached until its explicit activation handler runs.
        self.assertNotIn("attachSelectedContext", show_scope)
        self.assertNotIn("renderSelectedContextChip", show_scope)

        # Remove clears only the context state and native selection; it must not
        # touch the draft textarea. A queued contextual message detaches the
        # live composer before typing starts, while any failure restores it.
        self.assertIn("composerSelectedContext = null;", clear_scope)
        self.assertIn("window.getSelection().removeAllRanges();", clear_scope)
        self.assertIn("renderSelectedContextChip();", clear_scope)
        self.assertNotIn("input.value", clear_scope)
        self.assertIn("clearSelectedContextForSentMessage(snapshot.selectedContext);", queued_send_scope)
        self.assertIn("clearSelectedContext();", sent_context_scope)
        self.assertLess(
            queued_send_scope.index("clearSelectedContextForSentMessage(snapshot.selectedContext);"),
            send_scope.index("showTyping(requestState);") - send_scope.index("requestState.element = userMessageElement;")
        )
        self.assertNotIn("clearSelectedContext();", failure_scope)
        self.assertIn("restoreSelectedContextAfterFailedSend(requestState);", finish_scope)
        self.assertIn("clearSelectedContext();", load_scope)
        self.assertIn("clearSelectedContext();", new_chat_scope)

        # This explicit rule fixes the real initial-render bug: author display:flex
        # previously overrode the browser default for the hidden attribute.
        hidden_rule = css.split(".selected-context-chip[hidden]", 1)[1].split("}", 1)[0]
        self.assertIn("display: none !important;", hidden_rule)
        self.assertIn("margin: 0 !important;", hidden_rule)
        self.assertIn("padding: 0 !important;", hidden_rule)
        self.assertIn("border: 0 !important;", hidden_rule)

    def test_mobile_ask_veyro_uses_the_composer_action_row_not_selection_geometry(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        mobile_scope = script.split("function positionAskVeyroSelectionAction(action, rect)", 1)[1]
        mobile_scope = mobile_scope.split("const bounds = action.getBoundingClientRect();", 1)[0]
        mobile_start = css.index('@media (max-width: 768px) {', css.index('JUMP TO LATEST'))
        mobile_css = css[mobile_start:css.index("html[data-theme] #chat", mobile_start)]

        self.assertIn('id="mobileChatActions"', template)
        self.assertIn("isMobileFloatingChatActionLayout()", mobile_scope)
        self.assertIn('action.style.removeProperty("bottom")', mobile_scope)
        self.assertNotIn("getBoundingClientRect", mobile_scope)
        self.assertIn("position: absolute;", mobile_css)
        self.assertIn("pointer-events: none;", mobile_css)
        self.assertIn(".mobile-chat-actions .ask-veyro-selection-action", mobile_css)
        self.assertIn("flex: 0 0 auto;", mobile_css)
        self.assertIn("width: max-content;", mobile_css)
        self.assertIn("white-space: nowrap;", mobile_css)
        self.assertIn("left: 50%;", mobile_css)
        self.assertIn("transform: translateX(-50%);", mobile_css)

    def test_ask_veyro_selection_contract_is_assistant_only_and_safe(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        self.assertIn('closest(".message.ai .text")', script)
        self.assertIn("MAX_SELECTED_CONTEXT_CHARS = 4000", script)
        self.assertIn('action.textContent = "Ask Veyro"', script)
        self.assertIn('formData.append("selected_context"', script)
        self.assertIn('formData.append("conversation_id"', script)
        self.assertIn("clearSelectedContext();", script)
        self.assertIn("selectedContextChip", template)
        self.assertIn("removeSelectedContext", template)
        self.assertIn(".ask-veyro-selection-action", css)
        self.assertIn(".selected-context-chip", css)
        self.assertNotIn("innerHTML = `“${selectedContextPreviewText", script)
    @patch("app.internet_search")
    @patch("app.needs_internet", return_value=True)
    @patch("app.complete_text", return_value="Search-backed answer")
    @patch("app.enforce_limit", return_value=None)
    def test_search_sources_are_persisted_deduplicated_and_ownership_scoped(
        self,
        _limited,
        _complete,
        _needs_internet,
        mock_search,
    ):
        suffix = uuid.uuid4().hex[:12]
        create_user("sourceowner", f"source-owner-{suffix}@example.com", "test-pass-123")
        create_user("sourceother", f"source-other-{suffix}@example.com", "test-pass-123")
        from database import get_user_by_email

        owner = get_user_by_email(f"source-owner-{suffix}@example.com")["id"]
        other = get_user_by_email(f"source-other-{suffix}@example.com")["id"]
        owner_conversation = create_conversation(owner, "Sources")
        other_conversation = create_conversation(other, "Other sources")
        mock_search.return_value = {
            "results": [
                {"title": "Primary source", "url": "https://example.com/article#section", "content": "Useful context"},
                {"title": "Duplicate", "url": "https://example.com/article", "content": "Duplicate context"},
                {"title": "Unsafe", "url": "javascript:alert(1)", "content": "Never store this"},
                {"title": "Data", "url": "data:text/html,unsafe", "content": "Never store this"},
            ]
        }
        client = app.test_client()
        try:
            with client.session_transaction() as session_data:
                session_data["user_id"] = owner
                session_data["role"] = "user"
                session_data["conversation_id"] = owner_conversation
            response = client.post("/ask", data={"message": "Search for this"})
            self.assertEqual(response.status_code, 200)
            assistant_id = response.get_json()["assistant_message_id"]
            sources = get_assistant_message_sources(owner, assistant_id)
            self.assertEqual(sources, [{
                "title": "Primary source",
                "url": "https://example.com/article",
                "domain": "example.com",
                "snippet": "Useful context",
                "type": "web_search",
            }])
            own_response = client.get(f"/api/messages/{assistant_id}/sources")
            self.assertEqual(own_response.status_code, 200)
            self.assertEqual(own_response.get_json()["sources"], sources)
            with client.session_transaction() as session_data:
                session_data["user_id"] = other
                session_data["role"] = "user"
                session_data["conversation_id"] = other_conversation
            self.assertEqual(
                client.get(f"/api/messages/{assistant_id}/sources").status_code,
                403,
            )
        finally:
            delete_user(owner)
            delete_user(other)

    def test_sources_and_report_dialog_use_safe_responsive_contracts(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        report_scope = script.split("function openReportResponseDialog(message)", 1)[1]
        report_scope = report_scope.split("function openSourcesDialog(message)", 1)[0]
        selector_scope = script.split("function createReportCategorySelector()", 1)[1]
        selector_scope = selector_scope.split("function openReportResponseDialog(message)", 1)[0]
        self.assertIn("function openSourcesDialog(message)", script)
        self.assertIn("/api/messages/${assistantMessageId}/sources", script)
        self.assertIn("function isSafeExternalSourceUrl", script)
        self.assertIn('link.rel = "noopener noreferrer"', script)
        self.assertIn('label: "View sources"', script)
        self.assertLess(script.index('label: "Regenerate response"'), script.index('label: "View sources"'))
        self.assertLess(script.index('label: "View sources"'), script.index('label: "Report response"'))
        self.assertIn("box-sizing: border-box", css)
        self.assertIn("overflow-y: auto", css)
        self.assertIn("width: min(480px, 100%)", css)
        self.assertIn("createResponseDialogShell(message", report_scope)
        self.assertNotIn('document.createElement("select")', report_scope)
        self.assertIn("category: category.value.value", report_scope)
        self.assertIn('role", "combobox"', selector_scope)
        self.assertIn('role", "listbox"', selector_scope)
        self.assertIn('role", "option"', selector_scope)
        self.assertIn('aria-expanded", "false"', selector_scope)
        self.assertIn('event.key === "ArrowDown"', selector_scope)
        self.assertIn('event.key === "Escape"', selector_scope)
        for label in (
            "Incorrect or misleading",
            "Harmful or unsafe",
            "Privacy concern",
            "Spam",
            "Copyright concern",
            "Other",
        ):
            self.assertIn(label, selector_scope)
        self.assertIn("response-dialog-layer", script)
        self.assertIn("response-dialog-backdrop", script)
        self.assertIn("closeMessageActionMenu();", script)
        self.assertIn("activeResponseDialog", script)
        self.assertIn("No external sources were used for this response.", script)
        self.assertIn("z-index: 300200", css)
        self.assertIn("background: var(--response-dialog-surface)", css)
        self.assertIn("background: var(--response-dialog-backdrop)", css)
        self.assertIn("#chat.response-dialog-open", css)

    def test_all_persisted_assistant_rendering_paths_share_the_three_action_menu(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        add_scope = script.split("function addMessage(sender, text, type, options = {})", 1)[1]
        add_scope = add_scope.split("const siteAnnouncement", 1)[0]
        for label, icon in (
            ("Regenerate response", "solid fa-rotate-right"),
            ("View sources", "solid fa-file-lines"),
            ("Report response", "solid fa-flag"),
        ):
            action_scope = add_scope.split(f'label: "{label}"', 1)[1].split("run:", 1)[0]
            self.assertIn(f'icon: "{icon}"', action_scope)
        menu_scope = script.split("function showMessageActionMenu(anchor, actions, options = {})", 1)[1]
        menu_scope = menu_scope.split("const composer =", 1)[0]
        self.assertIn('icon.className = `message-action-menu-icon fa-${action.icon}`', menu_scope)
        self.assertIn('icon.setAttribute("aria-hidden", "true")', menu_scope)
        self.assertIn('label.className = "message-action-menu-label"', menu_scope)
        self.assertIn(".message-action-menu-icon {", css)
        self.assertIn("flex: 0 0 18px", css)
        self.assertIn("margin-right: 11px", css)
        self.assertIn("color: currentColor", css)
        self.assertIn('addMessage("AI", data.reply, "ai", {', script)
        self.assertIn('msg.role === "user"\n                    ? "You"\n                    : "AI"', script)
        self.assertIn("assistant_message_id", script)
        self.assertIn("dataset.regenerate", add_scope)

    def test_regeneration_resolves_only_the_active_persisted_assistant_row(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        resolver = script.split("function resolvePersistedAssistantRegenerationTarget", 1)[1]
        resolver = resolver.split("async function regenerateAssistantMessage", 1)[0]
        regeneration = script.split("async function regenerateAssistantMessage", 1)[1]
        regeneration = regeneration.split("function isCoarsePointerDevice", 1)[0]
        self.assertIn("messageConversationId !== currentConversationId", resolver)
        self.assertIn("const target = resolvePersistedAssistantRegenerationTarget(message);", regeneration)
        self.assertIn("Number(data.assistant_message_id) === assistantMessageId", regeneration)
        self.assertIn("setPersistedMessageIdentity(message, {", regeneration)
        self.assertIn("function setPersistedMessageIdentity", script)
        self.assertIn("Number.isSafeInteger(id) && id > 0", script)

    def test_accepted_send_resets_the_composer_after_snapshotting_and_consumes_only_research(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        send_scope = script.split("async function sendMessage(options = {})", 1)[1]
        send_scope = send_scope.split("// CHAT ACTION MENU", 1)[0]
        reset = script.split("function resetComposerAfterAcceptedSend()", 1)[1]
        reset = reset.split("function consumeDeepResearchForAcceptedSend", 1)[0]
        consume = script.split("function consumeDeepResearchForAcceptedSend", 1)[1]
        consume = consume.split("function showSettingsError", 1)[0]
        self.assertIn('input.dispatchEvent(new Event("input", { bubbles: true }));', reset)
        self.assertLess(send_scope.index("createImmutableRequestSnapshot"), send_scope.index("resetComposerAfterAcceptedSend();"))
        self.assertLess(send_scope.index('addMessage("You", message, "user"'), send_scope.index("resetComposerAfterAcceptedSend();"))
        self.assertIn('"deep_research_enabled"', consume)
        self.assertIn("snapshot?.deepResearchEnabled", consume)
        self.assertNotIn('"think_enabled"', consume)

    def test_user_messages_keep_their_role_without_rendering_a_you_header(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        add_scope = script.split("function addMessage(sender, text, type, options = {})", 1)[1]
        add_scope = add_scope.split("const siteAnnouncement", 1)[0]
        user_branch = add_scope.split('if (type === "user") {', 1)[1]
        user_branch = user_branch.split("} else {", 1)[0]

        self.assertIn('const name = type === "user"\n        ? null', add_scope)
        self.assertNotIn("bubble.appendChild(name)", user_branch)
        self.assertIn('msg.role === "user"\n                    ? "user"\n                    : "ai"', script)
        self.assertNotIn(".message.user .user-message-shell > .name", css)
        self.assertIn("createUserMessageActions(message, rawText)", user_branch)

    def test_recent_chats_heading_and_mobile_sidebar_share_clean_state_contracts(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        recent_header = template.split('<div class="recent-header">', 1)[1].split("</div>", 1)[0]

        self.assertIn("Recent Chats", recent_header)
        self.assertNotIn("icon-btn", recent_header)
        self.assertNotIn("fa-list", recent_header)
        self.assertIn('id="recentChats"', template)
        self.assertIn("recent-chat-pin", script)
        self.assertIn('aria-expanded="false"', template)
        sidebar_end = template.index("</aside>")
        main_start = template.index('<main class="main">')
        opener_start = template.index('id="mobileMenuBtn"')
        self.assertLess(sidebar_end, main_start)
        self.assertLess(main_start, opener_start)
        for token in (
            "function setMobileSidebarOpen(isOpen)",
            "function openMobileSidebar()",
            "function closeMobileSidebar()",
            'document.documentElement.classList.toggle("mobile-sidebar-open", open);',
            'mobileMenuBtn.setAttribute("aria-expanded", String(open));',
            "setMobileSidebarOpen(true);",
            "setMobileSidebarOpen(false);",
            "openMobileSidebar();",
            "closeMobileSidebar();",
        ):
            self.assertIn(token, script)
        opener_rule = css.split(
            'html.mobile-sidebar-open #mobileMenuBtn[aria-expanded="true"]', 1
        )[1].split("}", 1)[0]
        self.assertIn("visibility: hidden !important;", opener_rule)
        self.assertIn("opacity: 0 !important;", opener_rule)
        self.assertIn("pointer-events: none !important;", opener_rule)
        self.assertNotIn(".sidebar.mobile-open ~ .main #mobileMenuBtn", css)
        self.assertNotIn("#sidebarToggle[aria-expanded", css)

    def test_mobile_sidebar_left_swipe_requires_intentional_horizontal_distance(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")

        def should_close(start, end):
            delta_x = start[0] - end[0]
            delta_y = start[1] - end[1]
            return delta_x > 64 and delta_x > abs(delta_y)

        self.assertTrue(should_close((220, 80), (140, 84)))
        self.assertFalse(should_close((220, 80), (170, 82)))
        self.assertFalse(should_close((140, 80), (220, 82)))
        self.assertFalse(should_close((220, 80), (210, 180)))
        self.assertFalse(should_close((220, 80), (140, 190)))
        for token in (
            "const MOBILE_SIDEBAR_SWIPE_CLOSE_THRESHOLD_PX = 64;",
            "function shouldCloseMobileSidebarFromSwipe(start, end)",
            "deltaX > MOBILE_SIDEBAR_SWIPE_CLOSE_THRESHOLD_PX",
            "deltaX > Math.abs(deltaY)",
            'sidebar.addEventListener("touchstart"',
            'sidebar.addEventListener("touchend"',
            "{ passive: true }",
            "closeMobileSidebar();",
        ):
            self.assertIn(token, script)
        self.assertNotIn("sidebar.addEventListener(\"touchmove\"", script)

    def test_pinned_conversation_indicator_and_desktop_rail_contrast_contracts(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        row_scope = script.split("async function loadConversations()", 1)[1]
        row_scope = row_scope.split("async function loadConversation", 1)[0]
        self.assertIn("if (chatItem.pinned)", row_scope)
        self.assertIn("recent-chat-pin", row_scope)
        self.assertIn('"Pinned chat"', row_scope)
        self.assertIn("chatContent.appendChild(textWrap);", row_scope)
        self.assertIn("chatContent.appendChild(pinIndicator);", row_scope)
        self.assertIn("await loadConversations();", script)
        self.assertEqual(script.count("recent-chat-pin"), 1)
        self.assertIn(".recent-chat-pin", css)
        self.assertIn("--sidebar-icon-color", css)
        self.assertIn("--sidebar-icon-hover-color", css)
        self.assertIn("--sidebar-icon-active-color", css)
        self.assertIn("@media (min-width: 769px)", css)
        self.assertIn(".sidebar .menu-item > i", css)
        self.assertIn(".sidebar .menu-item:hover > i", css)
        self.assertIn(".sidebar .menu-item.active > i", css)
        self.assertIn('html[data-theme="light"] .sidebar.collapsed #sidebarToggle', css)

    def test_regeneration_busy_indicator_is_scoped_cancellable_and_motion_safe(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        regenerate_scope = script.split(
            "async function regenerateAssistantMessage(message)", 1
        )[1]
        regenerate_scope = regenerate_scope.split("function isCoarsePointerDevice", 1)[0]
        busy_scope = script.split("function setAssistantRegenerationBusy", 1)[1]
        busy_scope = busy_scope.split(
            "function abortAssistantRegenerationsForConversation", 1
        )[0]
        busy_css = css.split(
            ".message.ai.is-regenerating .assistant-response-actions", 1
        )[1]
        busy_css = busy_css.split("@keyframes veyro-regeneration-ellipsis", 1)[0]

        self.assertIn("const regeneratingAssistantMessages = new Map();", script)
        self.assertIn("function setAssistantRegenerationBusy", script)
        self.assertIn("response-action-regenerating", script)
        self.assertNotIn('querySelector("i.fa-ellipsis")', busy_scope)
        self.assertNotIn("response-action-ellipsis-regenerating", busy_scope)
        self.assertNotIn("icon.hidden", busy_scope)
        self.assertNotIn("regenerate-dots", script)
        self.assertNotIn("regenerate-dot", script)
        self.assertIn('setAttribute("aria-busy", "true")', script)
        self.assertIn('setAttribute("aria-label", "Regenerating response")', script)
        self.assertIn("signal: requestState.controller.signal", regenerate_scope)
        self.assertIn("error?.name === \"AbortError\"", regenerate_scope)
        self.assertIn("isCurrentAssistantRegenerationTarget(requestState)", regenerate_scope)
        self.assertIn("abortActiveAssistantRegenerations();", script.split(
            "async function loadConversation(id)", 1
        )[1][:220])
        self.assertIn("abortActiveAssistantRegenerations();", script.split(
            "newChatBtn.onclick", 1
        )[1][:220])
        self.assertIn("abortAssistantRegenerationsForConversation(Number(id));", script)
        self.assertIn(
            ".message.ai.is-regenerating .message-action-button.response-action-regenerating",
            css,
        )
        self.assertIn(
            ".message.ai.is-regenerating .assistant-response-actions",
            css,
        )
        self.assertNotIn(":hover", busy_css)
        self.assertIn(".message.user:hover .user-message-actions", css)
        self.assertNotIn(".message.ai:hover .assistant-response-actions", css)
        self.assertIn("cursor: progress", css)
        self.assertIn("> i.fa-ellipsis,", css)
        self.assertIn("> svg.svg-inline--fa[data-icon=\"ellipsis\"]", css)
        self.assertIn("@keyframes veyro-regeneration-ellipsis", css)
        self.assertNotIn(".regenerate-dots", css)
        self.assertNotIn(".regenerate-dot", css)
        self.assertIn("@media (min-width: 769px)", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        self.assertIn("animation: none;", css)

    def test_chat_bottom_fade_is_small_simple_and_noninteractive(self):
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        fade_css = css.split("TOP SCROLL FADE", 1)[1]

        self.assertIn('class="composer-region"', template)
        self.assertNotIn('class="composer-backdrop"', template)
        self.assertNotIn("COMPOSER TOP FEATHER", css)
        self.assertNotIn(".bottom .input-box::before", css)
        self.assertIn("#chat {", fade_css)
        self.assertIn("#chat.top-scroll-fade-active", fade_css)
        self.assertIn("mask-image: linear-gradient", fade_css)
        self.assertIn("calc(100% - 34px)", fade_css)
        chat_mask_css = fade_css.split("#chat {", 1)[1].split(".appearance-panel", 1)[0]
        self.assertNotIn("pointer-events", chat_mask_css)
        self.assertNotIn("backdrop-filter", chat_mask_css)
        self.assertNotIn("::before", chat_mask_css)
        self.assertNotIn("radial-gradient", chat_mask_css)
        self.assertIn("padding-bottom: 180px", css)
        self.assertIn("padding-bottom: 52px !important", css)
        self.assertIn("scroll-padding-bottom: 52px", css)
        self.assertIn("background: transparent", css)
        self.assertIn("html[data-theme] .input-box", css)
        self.assertIn("backdrop-filter: blur(var(--glass-blur))", css)
        legacy_glass_css = css.split("FROSTED GLASS THEME", 1)[1]
        legacy_glass_css = legacy_glass_css.split("THEME-AWARE CHAT ACTION SURFACES", 1)[0]
        self.assertNotIn('html[data-theme="glass"] .bottom', legacy_glass_css)
        self.assertIn("z-index: 300200", css)
        self.assertIn("function measureComposerHeight()", script)
        self.assertNotIn("function syncComposerHeight()", script)
        self.assertEqual(script.count("new ResizeObserver(updateCompactComposerAuxHeight)"), 1)
        self.assertIn('"--composer-height"', script)
        self.assertNotIn('addEventListener("scroll", syncComposerHeight)', script)

    def test_mobile_keyboard_reserves_chat_space_without_double_offsetting_composer(self):
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        keyboard_scope = script.split("function syncMobileViewportHeight(sample = null)", 1)[1]
        keyboard_scope = keyboard_scope.split("if (window.visualViewport)", 1)[0]
        keyboard_css = css

        self.assertIn("function getKeyboardInset(viewport, layoutHeightOverride = null)", script)
        self.assertIn("window.visualViewport.addEventListener", script)
        self.assertIn("function isChatNearLatest()", script)
        self.assertIn("captureMobileKeyboardOpenAnchor();", script)
        self.assertIn("reconcileMobileKeyboardOpenAnchor();", keyboard_scope)
        self.assertIn("scheduleMobileViewportPostRender();", keyboard_scope)
        post_render_scope = script.split("function scheduleMobileViewportPostRender()", 1)[1]
        post_render_scope = post_render_scope.split("function scheduleMobileViewportSync", 1)[0]
        self.assertIn("window.requestAnimationFrame", post_render_scope)
        self.assertIn("The frame height is the only keyboard geometry", keyboard_scope)
        self.assertNotIn('classList.toggle("keyboard-open"', keyboard_scope)
        self.assertIn("margin-bottom: var(--keyboard-offset, 0px)", keyboard_css)
        self.assertEqual(keyboard_css.count("margin-bottom: var(--keyboard-offset, 0px)"), 1)
        self.assertIn("padding-bottom: 52px !important", keyboard_css)
        self.assertIn("scroll-padding-bottom: 52px", keyboard_css)
        self.assertNotIn(
            "padding-bottom: calc(20px + var(--composer-fade-height) + var(--keyboard-offset",
            keyboard_css,
        )
        self.assertIn("html.keyboard-open .bottom", keyboard_css)
        self.assertIn("padding-bottom: 10px !important", keyboard_css)
        keyboard_bottom_css = keyboard_css.split("html.keyboard-open .bottom", 1)[1]
        keyboard_bottom_css = keyboard_bottom_css.split("}", 1)[0]
        self.assertNotIn("env(safe-area-inset-bottom)", keyboard_bottom_css)
        self.assertNotIn(".bottom .input-box::before", keyboard_css)
        self.assertIn("padding-bottom: 180px", keyboard_css)
        self.assertIn("z-index: 300200", css)
        for control in ("message", "attachBtn", "responseModeButton", "micBtn", "sendBtn"):
            self.assertIn(f'id="{control}"', template)

    def test_main_static_assets_revalidate_without_forcing_cache_busts(self):
        client = app.test_client()
        for asset in ("style_v2.css", "script_v2.js"):
            response = client.get(f"/static/{asset}")
            try:
                self.assertEqual(response.status_code, 200)
                self.assertIn("no-cache", response.headers.get("Cache-Control", ""))
            finally:
                response.close()

    def test_mobile_long_press_uses_a_single_viewport_portal_and_suppresses_native_callout(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        self.assertIn("document.body.appendChild(menu)", script)
        self.assertIn("function positionMessageActionMenu", script)
        self.assertIn("anchor.getBoundingClientRect()", script)
        self.assertIn("window.visualViewport", script)
        self.assertIn("document.querySelector(\".bottom\")", script)
        self.assertIn("mobile-long-press-pending", script)
        self.assertIn("bubble.addEventListener(\"contextmenu\"", script)
        self.assertIn("event.preventDefault()", script)
        self.assertIn("activeMobileLongPressCancel", script)
        self.assertIn("window.addEventListener(\"orientationchange\", onViewportChange)", script)
        self.assertIn("position: fixed", css)
        self.assertIn("width: min(230px, calc(100vw - 24px))", css)
        self.assertIn("-webkit-touch-callout: none", css)
        self.assertNotIn(".message.user:not(.native-text-selection)", css)

    def test_select_text_is_mobile_only_and_restores_native_selection_for_one_message(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        self.assertIn("function isCoarsePointerDevice", script)
        self.assertIn("if (includeSelectText)", script)
        self.assertIn("isCoarsePointerDevice(),", script)
        self.assertIn("getUserMessageActionItems(message, text, true)", script)
        self.assertIn("range.selectNodeContents(body)", script)
        self.assertIn("message.classList.add(\"native-text-selection\")", script)
        self.assertIn("function clearNativeTextSelection", script)
        self.assertIn("document.addEventListener(\"selectionchange\"", script)
        self.assertIn("-webkit-user-select: text", css)
        self.assertIn(".message.user.native-text-selection .text", css)

    def test_copy_feedback_replaces_icon_then_restores_without_duplicate_timers(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        self.assertIn("clearTimeout(button._veyroCopyResetTimer)", script)
        self.assertIn("icon.className = \"fa-solid fa-check\"", script)
        self.assertIn("button.title = \"Copied\"", script)
        self.assertIn("button.setAttribute(\"aria-label\", \"Copied\")", script)
        self.assertIn("button.textContent = \"✓ Copied\"", script)
        self.assertIn("const succeeded = await action.run(row)", script)
        self.assertIn("}, 1500)", script)
        self.assertIn("icon.className = \"fa-regular fa-copy\"", script)
        self.assertIn(".message-action-button.is-copied", css)
        self.assertIn("@keyframes veyro-copy-success", css)

    def test_copy_edit_resend_and_mobile_long_press_contract(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        self.assertIn("function createUserMessageActions", script)
        self.assertIn("Copy message", script)
        self.assertIn("setEditResendMode(text)", script)
        self.assertIn("sendMessage({ message: text, suppressAttachments: true })", script)
        self.assertIn("if (Math.hypot(deltaX, deltaY) > 10)", script)
        self.assertIn("window.setTimeout(open, 500)", script)
        self.assertIn("pendingRateLimitedRequest.element", script)
        self.assertIn("askInFlight", script)
        self.assertEqual(script.count("function addMessage("), 1)

    def test_assistant_actions_and_theme_safe_flat_structure(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        self.assertIn("/message_feedback", script)
        self.assertIn("/regenerate_response", script)
        self.assertIn('addMessage("AI", data.reply, "ai", {', script)
        self.assertIn("body.textContent = isImageFallbackLabel ? \"\" : rawText", script)
        self.assertIn(".message.ai .bubble", css)
        self.assertIn("background: transparent !important", css)
        self.assertIn("html[data-theme=\"light\"] .message.ai .text", css)
        self.assertIn("html[data-theme=\"glass\"] .message.ai .text", css)
        self.assertIn("@media (max-width: 768px)", css)

    def test_assistant_markdown_renderer_uses_safe_dom_links_and_copy_controls(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        renderer_scope = script.split("function renderAssistantMarkdown", 1)[1].split("function addMessage", 1)[0]

        self.assertIn("function safeExternalUrl", script)
        self.assertIn('["http:", "https:"].includes(url.protocol)', script)
        self.assertIn('link.target = "_blank"', script)
        self.assertIn('link.rel = "noopener noreferrer"', script)
        self.assertIn("appendSafeLink", script)
        self.assertIn("document.createElement", renderer_scope)
        self.assertNotIn("innerHTML", renderer_scope)
        self.assertIn("body.replaceChildren(root)", renderer_scope)
        self.assertIn("COPYABLE_RESPONSE_HEADINGS", script)
        self.assertIn('header.appendChild(createResponseCopyButton("Copy"', renderer_scope)
        self.assertNotIn('createResponseCopyButton("Copy code"', renderer_scope)
        self.assertIn('createResponseCopyButton("Copy"', script)
        self.assertIn("return sectionState.lines.join", script)
        self.assertIn(".veyro-response-link", css)
        self.assertIn(".veyro-code-block", css)
        self.assertIn(".veyro-code-block .veyro-response-copy-button", css)
        self.assertIn("min-height: 36px", css)
        self.assertIn('html[data-theme="light"] .veyro-code-block', css)
        self.assertIn('html[data-theme="glass"] .veyro-code-block', css)
        self.assertIn(".veyro-copyable-section", css)
        self.assertIn("overflow-wrap: anywhere", css)
        self.assertIn('.veyro-response-copy-button.is-copied > span::after', css)
        self.assertIn('content: "Copied"', css)

    def test_assistant_generated_pdf_cards_are_safe_persisted_and_responsive(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

        self.assertIn("function appendAssistantGeneratedFiles", script)
        self.assertIn('generatedFile.mime_type === "application/pdf"', script)
        self.assertIn('^\\/generated-files\\/[a-f0-9]{32}$', script)
        self.assertIn('open.rel = "noopener noreferrer"', script)
        self.assertIn("generatedFiles: data.generated_files || []", script)
        self.assertIn("generatedFiles: msg.generated_files || []", script)
        self.assertIn(".assistant-generated-file-card", css)
        self.assertIn('html[data-theme="glass"] .assistant-generated-file-card', css)
        self.assertIn("grid-template-columns: auto minmax(0, 1fr);", css)
        self.assertIn("text-overflow: ellipsis;", css)

    def test_composer_image_preview_is_transparent_compact_and_theme_safe(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        preview_css = css.split("#imagePreview.image-preview{", 1)[1].split(".chat-image{", 1)[0]

        self.assertIn("let composerAttachments = []", script)
        self.assertIn("function renderComposerAttachments()", script)
        self.assertIn('imagePreview.style.display = composerAttachments.length ? "flex" : "none"', script)
        self.assertIn("function clearComposerAttachments()", script)
        self.assertIn("URL.revokeObjectURL(attachment.objectUrl)", script)
        self.assertIn("#imagePreview.attachment-preview", css)
        self.assertIn("flex-wrap:wrap", css)
        self.assertIn("align-self:flex-start", preview_css)
        self.assertIn("max-width:100%", preview_css)
        self.assertIn("padding:0", preview_css)
        self.assertIn("background:transparent", preview_css)
        self.assertIn("border:0", preview_css)
        self.assertIn("attachment-preview-remove", css)
        self.assertIn("width:24px", preview_css)
        self.assertIn("height:24px", preview_css)
        self.assertIn("var(--surface-control", preview_css)
        self.assertNotIn("background:#2b2b2b", preview_css)

    def test_drag_drop_and_clipboard_reuse_the_composer_attachment_pipeline(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        intake_scope = script.split("function setupComposerFileIntake()", 1)[1].split("function showImagePreview", 1)[0]

        self.assertIn('id="composerDropOverlay"', template)
        self.assertIn("function addComposerFiles(fileList)", script)
        self.assertIn("function dragTransferHasFiles", script)
        self.assertIn("function clipboardAttachmentFiles", script)
        self.assertIn("const CLIPBOARD_FILE_EXTENSION_BY_TYPE", script)
        self.assertIn("function normalizedClipboardFile", script)
        self.assertIn("const directFiles = Array.from(clipboardData?.files || []).filter(Boolean);", script)
        self.assertIn("return files.map(normalizedClipboardFile);", script)
        self.assertIn("const dropTargets = [composerInputBox].filter(Boolean);", intake_scope)
        self.assertIn('target.addEventListener("drop"', intake_scope)
        self.assertIn("addComposerFiles(event.dataTransfer.files)", intake_scope)
        self.assertIn('input.addEventListener("paste"', intake_scope)
        self.assertIn("addComposerFiles(files)", intake_scope)
        self.assertIn("clipboardHasPlainText", intake_scope)
        self.assertIn("event.preventDefault();", intake_scope)
        self.assertNotIn("sendMessage(", intake_scope)
        self.assertIn("setComposerFileDragState(false)", intake_scope)
        self.assertIn("composerAttachments.length + files.length > MAX_ATTACHMENTS_PER_MESSAGE", script)
        self.assertIn("attachmentKind(file)", script)
        self.assertIn("renderComposerAttachments()", script)
        self.assertIn(".composer-drop-overlay", css)
        self.assertIn(".input-box.is-file-dragging .composer-drop-overlay", css)
        self.assertIn('html[data-theme="glass"] .composer-drop-overlay', css)
        self.assertIn("pointer-events:none", css)

    def test_attachment_request_lifecycle_has_explicit_terminal_states_and_exact_cleanup(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        send_scope = script.split("async function sendMessage(options = {})", 1)[1]
        send_body = send_scope.split("// CHAT ACTION MENU", 1)[0]
        finish_scope = script.split("function finishAskRequest(requestState)", 1)[1]
        finish_scope = finish_scope.split("function abortActiveAskRequest", 1)[0]

        self.assertIn("let activeAskRequest = null", script)
        self.assertIn("const ASK_REQUEST_TIMEOUT_MS = 28_000", script)
        self.assertIn('SUCCESS: "success"', script)
        self.assertIn('VALIDATION_ERROR: "validation_error"', script)
        self.assertIn('RETRYABLE_ERROR: "retryable_error"', script)
        self.assertIn('ABORTED: "aborted"', script)
        self.assertIn("function createImmutableRequestSnapshot", script)
        self.assertIn("Object.freeze(attachments.slice())", script)
        self.assertIn("function detachComposerAttachmentsForRequest()", script)
        self.assertIn("function finishAskRequest(requestState)", script)
        self.assertIn("function abortActiveAskRequest()", script)
        self.assertIn("new AbortController()", send_scope)
        self.assertIn("signal: requestState.controller.signal", send_scope)
        self.assertIn("showTyping(requestState)", send_scope)
        self.assertIn("finishAskRequest(requestState)", send_scope)
        self.assertIn("ASK_TERMINAL_STATE.SUCCESS", send_scope)
        self.assertIn("ASK_TERMINAL_STATE.VALIDATION_ERROR", send_scope)
        self.assertIn("ASK_TERMINAL_STATE.RETRYABLE_ERROR", send_scope)
        self.assertIn("requestState.timedOut", send_scope)
        self.assertNotIn("restoreComposer", script)
        self.assertIn(
            "requestState.terminalState === ASK_TERMINAL_STATE.RETRYABLE_ERROR",
            finish_scope,
        )
        self.assertIn("restoreRetryableRequestSnapshot(requestState)", finish_scope)
        self.assertIn("requestState.snapshot = null", finish_scope)
        self.assertLess(
            send_scope.index("detachComposerAttachmentsForRequest()"),
            send_scope.index('addMessage("You", message, "user"'),
        )
        self.assertNotIn("clearComposerAttachments();", send_body)
        self.assertIn("abortActiveAskRequest();", script.split("async function loadConversation(id)", 1)[1][:180])
        self.assertIn("abortActiveAskRequest();", script.split("newChatBtn.onclick", 1)[1][:180])

    def test_zero_byte_attachment_is_removed_before_bubble_typing_or_fetch(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        send_scope = script.split("async function sendMessage(options = {})", 1)[1]
        send_scope = send_scope.split("// CHAT ACTION MENU", 1)[0]
        local_validation = send_scope.split("const invalidAttachment", 1)[1]
        local_validation = local_validation.split("if (sendSuccessResetTimer)", 1)[0]
        selection_scope = script.split("function addComposerFiles(fileList)", 1)[1]
        selection_scope = selection_scope.split("function showImagePreview", 1)[0]
        kind_scope = script.split("function attachmentKind(file)", 1)[1]
        kind_scope = kind_scope.split("function formatAttachmentSize", 1)[0]

        self.assertIn("attachment.file.size === 0", local_validation)
        self.assertIn("discardInvalidComposerAttachment", local_validation)
        self.assertIn("EMPTY_DOCUMENT_MESSAGE", local_validation)
        self.assertIn("file.size === 0", selection_scope)
        self.assertIn("continue;", selection_scope)
        self.assertIn("composerAttachments.concat(candidates)", selection_scope)
        self.assertIn("ALLOWED_DOCUMENT_EXTENSIONS.has(extension)", kind_scope)
        self.assertNotIn("file.type", kind_scope)
        self.assertIn("resetAttachmentInputs()", script.split("function discardInvalidComposerAttachment", 1)[1][:500])
        self.assertLess(send_scope.index("const invalidAttachment"), send_scope.index('addMessage("You"'))
        self.assertLess(send_scope.index("const invalidAttachment"), send_scope.index("showTyping(requestState)"))
        self.assertLess(send_scope.index("const invalidAttachment"), send_scope.index('fetch("/ask"'))

    def test_valid_send_clears_immediately_and_validation_removes_only_rejected_item(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        send_scope = script.split("async function sendMessage(options = {})", 1)[1]
        send_scope = send_scope.split("// CHAT ACTION MENU", 1)[0]
        validation_scope = script.split("function applyAttachmentValidationError", 1)[1]
        validation_scope = validation_scope.split("function finishAskRequest", 1)[0]

        detach_index = send_scope.index("detachComposerAttachmentsForRequest()")
        bubble_index = send_scope.index('addMessage("You", message, "user"')
        typing_index = send_scope.index("showTyping(requestState)")
        self.assertLess(detach_index, bubble_index)
        self.assertLess(bubble_index, send_scope.index("resetComposerAfterAcceptedSend();"))
        self.assertLess(send_scope.index("resetAttachmentInputs()", detach_index), bubble_index)
        self.assertLess(bubble_index, typing_index)
        self.assertIn("index === invalidIndex", validation_scope)
        self.assertIn("composerAttachments = remainingAttachments", validation_scope)
        self.assertIn("input.value = requestState.snapshot.message", validation_scope)
        self.assertIn("removeOptimisticUserMessage(requestState)", validation_scope)
        self.assertIn("res.status === 413", send_scope)
        self.assertIn('res.status === 400 && typeof data.error_code === "string"', send_scope)

    def test_success_cannot_restore_snapshot_and_mobile_viewport_does_not_mutate_composer(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        send_scope = script.split("async function sendMessage(options = {})", 1)[1]
        send_scope = send_scope.split("// CHAT ACTION MENU", 1)[0]
        finish_scope = script.split("function finishAskRequest(requestState)", 1)[1]
        finish_scope = finish_scope.split("function abortActiveAskRequest", 1)[0]
        viewport_scope = script.split("function syncMobileViewportHeight", 1)[1]
        viewport_scope = viewport_scope.split("function setupMobileViewport", 1)[0]

        self.assertIn("ASK_TERMINAL_STATE.SUCCESS", finish_scope)
        self.assertIn("releaseRequestAttachments(requestState)", finish_scope)
        self.assertIn("resetAttachmentInputs()", finish_scope)
        self.assertNotIn("restoreRetryableRequestSnapshot", finish_scope.split(
            "if (requestState.terminalState === ASK_TERMINAL_STATE.SUCCESS)", 1
        )[1])
        self.assertNotIn("composerAttachments =", viewport_scope)
        self.assertNotIn("input.value =", viewport_scope)
        self.assertNotIn("renderComposerAttachments", viewport_scope)
        self.assertIn("res.status === 429", send_scope)
        self.assertIn("res.status === 503 && data.retryable === true", send_scope)
        self.assertIn("const userMessageElement = isRateLimitRetry", send_scope)
        self.assertIn("? pendingRateLimitedRequest.element", send_scope)
        self.assertEqual(finish_scope.count("restoreRetryableRequestSnapshot(requestState)"), 1)

    def test_sent_user_message_separates_text_documents_and_images(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        attachment_scope = script.split("function appendUserAttachments", 1)[1]
        attachment_scope = attachment_scope.split("function addMessage", 1)[0]
        message_scope = script.split("function addMessage", 1)[1]
        message_scope = message_scope.split("function scrollChatToLatest", 1)[0]

        self.assertIn('"bubble user-message-shell"', message_scope)
        self.assertIn('textBubble.className = "user-message-text-bubble"', message_scope)
        self.assertIn("if (body.textContent)", message_scope)
        self.assertIn("appendUserAttachments(bubble, messageAttachments)", message_scope)
        self.assertIn("user-document-stack-${documents.length}", attachment_scope)
        self.assertIn("sent-user-image-gallery-${images.length}", attachment_scope)
        self.assertLess(
            attachment_scope.index("bubble.appendChild(documentStack)"),
            attachment_scope.index("bubble.appendChild(gallery)"),
        )
        self.assertIn("tile.dataset.attachmentPosition", script)
        self.assertIn("chip.dataset.attachmentPosition", script)
        self.assertLess(
            message_scope.index("message.appendChild(bubble)"),
            message_scope.index("message.appendChild(createUserMessageActions"),
        )
        self.assertIn("setupMobileUserLongPress(message, bubble, rawText)", message_scope)

    def test_sent_image_gallery_has_professional_count_layouts_and_three_image_card_composition(self):
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        presentation_css = css.split("SENT USER ATTACHMENT PRESENTATION", 1)[1]
        presentation_css = presentation_css.split("COMPOSER FROSTED BACKDROP", 1)[0]

        for count in range(1, 5):
            self.assertIn(f".sent-user-image-gallery-{count}", presentation_css)
        self.assertIn("width: min(380px, 100%)", presentation_css)
        self.assertIn("grid-template-columns: minmax(0, 1fr)", presentation_css)
        self.assertIn("grid-auto-flow: row", presentation_css)
        self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr))", presentation_css)
        self.assertIn("grid-template-rows: repeat(2, 128px)", presentation_css)
        self.assertIn("width: min(78vw, 310px)", presentation_css)
        self.assertIn("object-fit: contain", presentation_css)
        self.assertIn("background: transparent", presentation_css)
        self.assertIn("overflow: hidden", presentation_css)
        self.assertNotIn("backdrop-filter", presentation_css)
        one_image_scope = presentation_css.split(".sent-user-image-gallery-1 .sent-image-tile {", 1)[1]
        one_image_scope = one_image_scope.split(".sent-user-image-gallery-2", 1)[0]
        self.assertIn("inset: 2px", one_image_scope)
        self.assertIn("width: auto", one_image_scope)
        self.assertIn("height: auto", one_image_scope)
        self.assertIn("transform: rotate(-0.45deg)", one_image_scope)
        two_image_scope = presentation_css.split(".sent-user-image-gallery-2 .sent-image-tile {", 1)[1]
        two_image_scope = two_image_scope.split(".sent-user-image-gallery-3", 1)[0]
        self.assertIn("width: 62%", two_image_scope)
        self.assertIn("nth-child(1)", two_image_scope)
        self.assertIn("nth-child(2)", two_image_scope)
        self.assertIn("rotate(-2.2deg)", two_image_scope)
        self.assertIn("rotate(1.7deg)", two_image_scope)
        three_image_scope = presentation_css.split(".sent-user-image-gallery-3 {", 1)[1]
        three_image_scope = three_image_scope.split(".sent-user-image-gallery-4", 1)[0]
        self.assertIn("display: block", three_image_scope)
        self.assertIn("width: min(360px, 78vw)", three_image_scope)
        self.assertNotIn("calc(100% - 8px)", three_image_scope)
        self.assertIn("height: clamp(210px, 62vw, 252px)", three_image_scope)
        self.assertIn("position: absolute", three_image_scope)
        self.assertIn("aspect-ratio: 4 / 3", three_image_scope)
        self.assertIn("border: 1px solid color-mix", three_image_scope)
        self.assertIn("var(--surface-divider)", three_image_scope)
        self.assertIn("var(--surface-control)", three_image_scope)
        self.assertIn("nth-child(1)", three_image_scope)
        self.assertIn("nth-child(2)", three_image_scope)
        self.assertIn("nth-child(3)", three_image_scope)
        self.assertIn("object-fit: cover", three_image_scope)
        self.assertNotIn("content:", three_image_scope)
        mobile_scope = presentation_css.split("@media (max-width: 767px)", 1)[1]
        self.assertIn(".sent-user-image-gallery-3", mobile_scope)
        self.assertIn("height: clamp(198px, 64vw, 232px)", mobile_scope)

    def test_three_image_collage_has_a_definite_footprint_when_cards_are_absolute(self):
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        presentation_css = css.split("SENT USER ATTACHMENT PRESENTATION", 1)[1]
        presentation_css = presentation_css.split("COMPOSER FROSTED BACKDROP", 1)[0]
        gallery_scope = presentation_css.split(".sent-user-image-gallery-3 {", 1)[1]
        gallery_scope = gallery_scope.split(".sent-user-image-gallery-3 .sent-image-tile", 1)[0]
        card_scope = presentation_css.split(".sent-user-image-gallery-3 .sent-image-tile", 1)[1]
        card_scope = card_scope.split(".sent-user-image-gallery-4", 1)[0]

        # Absolute cards do not take part in intrinsic sizing, so the gallery
        # must not derive its width from the fit-content user-message shell.
        self.assertIn("position: relative", gallery_scope)
        self.assertIn("width: min(360px, 78vw)", gallery_scope)
        self.assertIn("height: clamp(210px, 62vw, 252px)", gallery_scope)
        self.assertNotIn("calc(100% - 8px)", gallery_scope)
        self.assertIn("position: absolute", card_scope)
        self.assertIn("width: 57%", card_scope)
        self.assertIn("aspect-ratio: 4 / 3", card_scope)

    def test_one_to_three_image_collages_share_definite_theme_safe_card_geometry(self):
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        presentation_css = css.split("SENT USER ATTACHMENT PRESENTATION", 1)[1]
        presentation_css = presentation_css.split("COMPOSER FROSTED BACKDROP", 1)[0]
        shared_cards = presentation_css.split(".sent-user-image-gallery-1 .sent-image-tile,", 1)[1]
        shared_cards = shared_cards.split(".sent-user-image-gallery-1 .sent-image-tile {", 1)[0]
        mobile_scope = presentation_css.split("@media (max-width: 767px)", 1)[1]

        for width, height in (
            ("width: min(320px, 78vw)", "height: clamp(190px, 52vw, 240px)"),
            ("width: min(340px, 78vw)", "height: clamp(200px, 56vw, 238px)"),
            ("width: min(360px, 78vw)", "height: clamp(210px, 62vw, 252px)"),
        ):
            self.assertIn(width, presentation_css)
            self.assertIn(height, presentation_css)
        self.assertIn("position: absolute", shared_cards)
        self.assertIn("border: 1px solid color-mix", shared_cards)
        self.assertIn("var(--surface-divider)", shared_cards)
        self.assertIn("var(--surface-control)", shared_cards)
        self.assertIn("box-sizing: border-box", shared_cards)
        self.assertIn("object-fit: cover", presentation_css)
        for count in range(1, 4):
            self.assertIn(f".sent-user-image-gallery-{count}", mobile_scope)
        self.assertIn("height: clamp(188px, 58vw, 232px)", mobile_scope)
        self.assertIn("height: clamp(196px, 60vw, 234px)", mobile_scope)
        self.assertIn("height: clamp(198px, 64vw, 232px)", mobile_scope)

    def test_sent_document_chips_are_compact_ellipsized_and_theme_driven(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        presentation_css = css.split("SENT USER ATTACHMENT PRESENTATION", 1)[1]
        presentation_css = presentation_css.split("COMPOSER FROSTED BACKDROP", 1)[0]

        self.assertIn('return { label: "PDF", icon: "fa-regular fa-file-pdf" }', script)
        self.assertIn('return { label: "DOCX", icon: "fa-regular fa-file-word" }', script)
        self.assertIn('return { label: "TXT", icon: "fa-regular fa-file-lines" }', script)
        self.assertIn("width: min(300px, 100%)", presentation_css)
        self.assertIn("min-height: 44px", presentation_css)
        self.assertIn("max-height: 48px", presentation_css)
        self.assertIn("text-overflow: ellipsis", presentation_css)
        self.assertIn("white-space: nowrap", presentation_css)
        self.assertIn("background: var(--surface-control)", presentation_css)
        self.assertIn("color: var(--surface-text)", presentation_css)
        self.assertIn("color: var(--surface-muted)", presentation_css)

    def test_history_images_use_the_persisted_owner_scoped_source(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        tile_scope = script.split("function createSentImageTile", 1)[1]
        tile_scope = tile_scope.split("function appendUserAttachments", 1)[0]

        self.assertIn('attachment.url.startsWith("/message-attachments/")', tile_scope)
        self.assertIn("if (persistedUrl || attachment.file)", tile_scope)
        self.assertIn("image.src = persistedUrl", tile_scope)
        self.assertIn("reader.readAsDataURL(attachment.file)", tile_scope)
        self.assertIn('tile.classList.add("sent-image-tile-unavailable")', tile_scope)
        self.assertIn("createUnavailableImageContent(attachment)", tile_scope)
        self.assertNotIn("URL.createObjectURL", tile_scope)

    def test_send_animation_is_shared_for_valid_text_and_image_submissions(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        send_scope = script.split("async function sendMessage(options = {})", 1)[1]

        self.assertIn(".send-btn.is-sending i", css)
        self.assertIn("display:inline-block", css)
        self.assertIn("transform-origin:center", css)
        self.assertIn("animation:veyro-send-pulse .75s ease-in-out infinite", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        self.assertIn("let sendSuccessResetTimer = null;", script)
        self.assertIn("window.clearTimeout(sendSuccessResetTimer);", send_scope)
        self.assertEqual(script.count('sendBtn.classList.add("is-sending")'), 1)
        self.assertLess(
            send_scope.index('if (message === "" && !attachments.length)'),
            send_scope.index('sendBtn.classList.add("is-sending")'),
        )
        self.assertLess(
            send_scope.index("const invalidAttachment = attachments.find"),
            send_scope.index('sendBtn.classList.add("is-sending")'),
        )
        self.assertIn('input.addEventListener("keydown", function (e)', script)
        self.assertIn("sendMessage();", script)
        self.assertIn("attachments.forEach(function (attachment)", send_scope)
        self.assertIn('formData.append("attachments", attachment.file, attachment.file.name);', send_scope)
        self.assertIn('sendBtn.classList.remove("is-sending");', script)
        self.assertIn("sendSuccessResetTimer = window.setTimeout", send_scope)

    def test_phone_light_menu_material_and_composer_rows_are_css_only(self):
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        phone_fix = css.split("PHONE-ONLY COMPOSER / MESSAGE MENU REGRESSION FIXES", 1)[1]
        self.assertIn("@media (max-width: 767px)", phone_fix)
        self.assertIn("var(--glass-alpha", phone_fix)
        self.assertIn("var(--glass-blur)", phone_fix)
        self.assertIn("var(--glass-saturation)", phone_fix)
        self.assertIn("var(--glass-border)", phone_fix)
        self.assertIn("var(--glass-shadow)", phone_fix)
        self.assertIn("var(--glass-highlight)", phone_fix)
        self.assertIn("backdrop-filter: blur", phone_fix)
        self.assertIn("-webkit-backdrop-filter: blur", phone_fix)
        self.assertIn("background: transparent", phone_fix)
        self.assertIn("background: var(--response-dialog-surface, #f8fbff)", phone_fix)
        self.assertIn(".bottom .input-box", phone_fix)
        self.assertIn("flex-direction: column", phone_fix)
        self.assertIn(".bottom #message", phone_fix)
        self.assertIn("display: block", phone_fix)
        self.assertIn("box-sizing: border-box", phone_fix)
        self.assertIn("width: 100%", phone_fix)
        self.assertIn("min-height: 44px", phone_fix)
        self.assertIn("overflow-y: auto", phone_fix)
        self.assertIn("opacity: 1", phone_fix)
        self.assertIn(".bottom .input-toolbar", phone_fix)

    def test_phone_dark_action_menu_has_a_readable_opaque_surface(self):
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        dark_menu = css.split(
            "Dark phone menus are a fixed body-level portal.",
            1,
        )[1]
        self.assertIn('@media (max-width: 767px)', dark_menu)
        self.assertIn('html[data-theme="dark"] .message-action-menu', dark_menu)
        self.assertIn("background: var(--response-dialog-surface, #182337)", dark_menu)
        self.assertIn("backdrop-filter: blur(30px) saturate(175%)", dark_menu)
        self.assertIn("-webkit-backdrop-filter: blur(30px) saturate(175%)", dark_menu)
        self.assertIn("isolation: isolate", dark_menu)
        self.assertIn("overflow-y: auto", dark_menu)
        self.assertIn(".message-action-menu-item", dark_menu)
        self.assertIn("display: flex", dark_menu)
        self.assertIn("align-items: center", dark_menu)
        self.assertIn("min-height: 48px", dark_menu)
        self.assertIn("line-height: normal", dark_menu)
        self.assertIn("position: relative", dark_menu)

    def test_message_action_menu_cleanup_covers_composer_and_chat_lifecycle(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")

        self.assertIn("function closeMessageActionMenu()", script)
        self.assertIn("const { menu, scrim, close, onClose } = activeMenu", script)
        self.assertIn('".message-action-menu, .message-action-menu-scrim"', script)
        self.assertIn("activeMobileLongPressCancel();", script)
        self.assertIn("clearNativeTextSelection();", script)
        self.assertIn("item._veyroMenuCloseTimer", script)
        self.assertIn("button._veyroCopyResetTimer", script)
        self.assertIn("activeMenu.anchor = null;", script)
        self.assertEqual(script.count("document.body.append(scrim, menu)"), 1)
        self.assertEqual(
            script.count('scrim.className = "message-action-menu-scrim"'),
            1,
        )
        self.assertIn('input.addEventListener("focus", closeMessageActionMenu)', script)
        self.assertIn(
            'composer.addEventListener("pointerdown", closeMessageActionMenu, true)',
            script,
        )
        self.assertIn(
            'composer.addEventListener("touchstart", closeMessageActionMenu, true)',
            script,
        )
        self.assertIn(
            'composerForm.addEventListener("submit", closeMessageActionMenu)',
            script,
        )
        self.assertNotIn("micBtn", script)
        for handler in (
            "attachBtn.onclick",
            "attachImage.onclick",
            "attachDocument.onclick",
            "attachCamera.onclick",
        ):
            scope = script.split(handler, 1)[1]
            self.assertIn("closeMessageActionMenu();", scope[:180])

        send_scope = script.split("async function sendMessage(options = {})", 1)[1]
        self.assertLess(
            send_scope.index("closeMessageActionMenu();"),
            send_scope.index('addMessage("You", message, "user"'),
        )
        self.assertLess(
            send_scope.index("closeMessageActionMenu();"),
            send_scope.index("showTyping(requestState);"),
        )
        for function_signature in (
            "function addMessage(sender, text, type, options = {})",
            "function showTyping(requestState)",
            "async function regenerateAssistantMessage(message)",
            "async function loadConversations()",
            "async function loadConversation(id)",
        ):
            scope = script.split(function_signature, 1)[1]
            self.assertIn("closeMessageActionMenu();", scope[:250])

        regenerate_scope = script.split(
            'const body = message.querySelector(".text");',
            1,
        )[1]
        self.assertLess(
            regenerate_scope.index("closeMessageActionMenu();"),
            regenerate_scope.index('addMessage("AI", data.reply, "ai", {'),
        )

    def test_dark_menu_scrim_and_mobile_layering_are_portal_safe(self):
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        self.assertIn(".message-action-menu-scrim", css)
        self.assertIn("z-index: 30040", css)
        self.assertIn("z-index: 30050", css)
        self.assertIn("background: var(--response-dialog-surface, #182337)", css)
        self.assertIn("rgba(3, 8, 20, 0.38)", css)
        self.assertIn("backdrop-filter: blur(30px) saturate(175%)", css)
        self.assertIn("min-height: 48px", css)
        self.assertIn("window.visualViewport", script)
        self.assertIn("window.addEventListener(\"orientationchange\", onViewportChange)", script)
        self.assertIn("width: min(230px, calc(100vw - 24px))", css)

    def test_image_viewer_contract_covers_delegation_gestures_and_accessibility(self):
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

        for control in (
            "imageLightboxStage",
            "lightboxCloseBtn",
            "lightboxZoomOutBtn",
            "lightboxZoomInBtn",
            "lightboxDownloadBtn",
            "lightboxShareBtn",
            "lightboxPreviousBtn",
            "lightboxNextBtn",
        ):
            self.assertIn(f'id="{control}"', template)
        self.assertIn('role="dialog"', template)
        self.assertIn('aria-modal="true"', template)
        self.assertGreater(
            template.index('id="imageLightbox"'),
            template.index('id="mediaGenerationPanel"'),
        )
        self.assertGreater(
            template.index('script_v2.js'),
            template.index('id="imageLightbox"'),
        )
        for helper in (
            "function openImageLightbox",
            "function closeImageLightbox",
            "function setImageViewerZoom",
            "function setImageViewerZoomAtPoint",
            "function moveImageViewer",
            "async function downloadLightboxImage",
            "async function shareLightboxImage",
            "function startImageViewerGesture",
            "function moveImageViewerGesture",
            "function endImageViewerGesture",
            "function cancelImageViewerGesture",
            "function clearImageViewerGestureState",
            "function handleImageViewerTouch",
        ):
            self.assertIn(helper, script)
        self.assertIn('chat.addEventListener("click"', script)
        self.assertIn('imageLightboxStage.addEventListener("wheel"', script)
        self.assertIn('imageLightboxStage.addEventListener("pointerdown"', script)
        self.assertIn('imageLightboxStage.addEventListener("pointercancel"', script)
        self.assertIn('imageLightboxStage.addEventListener("lostpointercapture"', script)
        self.assertIn('imageLightboxStage.addEventListener("touchstart"', script)
        self.assertIn('imageLightboxStage.addEventListener("touchmove"', script)
        self.assertIn('imageLightboxStage.addEventListener("touchcancel"', script)
        self.assertIn("window.PointerEvent", script)
        self.assertIn("gesture.kind === \"drag\"", script)
        self.assertIn("!imageViewerState.suppressSwipe", script)
        self.assertIn("setImageViewerZoomAtPoint(", script)
        self.assertIn('event.key === "Escape"', script)
        self.assertIn('event.key === "ArrowLeft"', script)
        self.assertIn('event.key === "ArrowRight"', script)
        self.assertIn("navigator.share", script)
        self.assertIn("URL.revokeObjectURL(objectUrl)", script)
        self.assertIn("appendAssistantImageMarkdown", script)
        self.assertIn("touch-action: none", css)
        self.assertIn("-webkit-user-drag: none", css)
        self.assertIn("env(safe-area-inset-top)", css)
        self.assertIn(".image-lightbox-nav", css)

    def test_recent_chats_and_missing_conversations_have_visible_recovery_states(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        load_scope = script.split("async function loadConversations()", 1)[1]
        load_scope = load_scope.split("// LOAD SINGLE CONVERSATION", 1)[0]
        conversation_scope = script.split("async function loadConversation(id)", 1)[1]
        conversation_scope = conversation_scope.split("// NEW CHAT", 1)[0]
        open_scope = script.split("async function openConversation(id, button)", 1)[1]
        open_scope = open_scope.split("// RELOAD HISTORY", 1)[0]

        self.assertIn("function renderRecentChatsState(message, retryable = false)", script)
        self.assertIn('renderRecentChatsState("No chats yet.")', load_scope)
        self.assertIn('renderRecentChatsState("Could not load recent chats.", true)', load_scope)
        self.assertIn('recentChats.setAttribute("aria-busy", "true")', load_scope)
        self.assertIn('recentChats.removeAttribute("aria-busy")', load_scope)
        self.assertIn("res.status === 404", conversation_scope)
        self.assertIn('showAttachmentError("This chat is no longer available.")', conversation_scope)
        self.assertIn("await loadConversations();", conversation_scope)
        self.assertIn("if (await loadConversation(id))", open_scope)
        self.assertIn(".recent-chats-state", css)
        self.assertIn(".recent-chats-retry", css)


if __name__ == "__main__":
    unittest.main()
