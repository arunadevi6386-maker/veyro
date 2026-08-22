import pathlib
import unittest
import uuid
from unittest.mock import patch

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
)
from services.ai import ProviderRateLimitError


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
        self.assertIn("const succeeded = await action.run(button)", script)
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
        self.assertIn("body.textContent = data.reply", script)
        self.assertIn("body.textContent = isImageFallbackLabel ? \"\" : rawText", script)
        self.assertIn(".message.ai .bubble", css)
        self.assertIn("background: transparent !important", css)
        self.assertIn("html[data-theme=\"light\"] .message.ai .text", css)
        self.assertIn("html[data-theme=\"glass\"] .message.ai .text", css)
        self.assertIn("@media (max-width: 768px)", css)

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
        self.assertLess(send_scope.index('input.value = ""'), bubble_index)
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

    def test_sent_image_gallery_has_professional_count_layouts_and_phone_bound(self):
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        presentation_css = css.split("SENT USER ATTACHMENT PRESENTATION", 1)[1]

        for count in range(1, 5):
            self.assertIn(f".sent-user-image-gallery-{count}", presentation_css)
        self.assertIn("width: min(380px, 100%)", presentation_css)
        self.assertIn("width: min(320px, 100%)", presentation_css)
        self.assertIn("max-height: 240px", presentation_css)
        self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr))", presentation_css)
        self.assertIn("grid-template-columns: minmax(0, 2fr) minmax(0, 1fr)", presentation_css)
        self.assertIn("grid-row: 1 / span 2", presentation_css)
        self.assertIn("grid-template-rows: repeat(2, 128px)", presentation_css)
        self.assertIn("width: min(78vw, 310px)", presentation_css)
        self.assertIn("object-fit: contain", presentation_css)
        self.assertIn("background: transparent", presentation_css)
        self.assertIn("overflow: hidden", presentation_css)
        self.assertNotIn("backdrop-filter", presentation_css)

    def test_sent_document_chips_are_compact_ellipsized_and_theme_driven(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        presentation_css = css.split("SENT USER ATTACHMENT PRESENTATION", 1)[1]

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

    def test_history_image_metadata_keeps_gallery_shape_without_fake_urls(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        tile_scope = script.split("function createSentImageTile", 1)[1]
        tile_scope = tile_scope.split("function appendUserAttachments", 1)[0]

        self.assertIn("if (attachment.file)", tile_scope)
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
        self.assertIn("background: rgba(245, 249, 255, 0.96)", phone_fix)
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

    def test_phone_dark_action_menu_has_a_readable_single_glass_surface(self):
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        dark_menu = css.split(
            "Dark phone menus are a fixed body-level portal.",
            1,
        )[1]
        self.assertIn('@media (max-width: 767px)', dark_menu)
        self.assertIn('html[data-theme="dark"] .message-action-menu', dark_menu)
        self.assertIn("rgba(12, 20, 36, 0.97)", dark_menu)
        self.assertIn("backdrop-filter: blur(30px) saturate(175%)", dark_menu)
        self.assertIn("-webkit-backdrop-filter: blur(30px) saturate(175%)", dark_menu)
        self.assertIn("isolation: isolate", dark_menu)
        self.assertIn("overflow-y: auto", dark_menu)
        self.assertIn(".message-action-menu > button", dark_menu)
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
        self.assertIn("button._veyroMenuCloseTimer", script)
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
        self.assertIn("[modelBtn, micBtn].forEach", script)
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
            'if (body && typeof data.reply === "string")',
            1,
        )[1]
        self.assertLess(
            regenerate_scope.index("closeMessageActionMenu();"),
            regenerate_scope.index("body.textContent = data.reply;"),
        )

    def test_dark_menu_scrim_and_mobile_layering_are_portal_safe(self):
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        self.assertIn(".message-action-menu-scrim", css)
        self.assertIn("z-index: 30040", css)
        self.assertIn("z-index: 30050", css)
        self.assertIn("rgba(12, 20, 36, 0.97)", css)
        self.assertIn("rgba(12, 20, 36, 0.98)", css)
        self.assertIn("rgba(3, 8, 20, 0.38)", css)
        self.assertIn("backdrop-filter: blur(30px) saturate(175%)", css)
        self.assertIn("min-height: 48px", css)
        self.assertIn("window.visualViewport", script)
        self.assertIn("window.addEventListener(\"orientationchange\", onViewportChange)", script)
        self.assertIn("width: min(230px, calc(100vw - 24px))", css)


if __name__ == "__main__":
    unittest.main()
