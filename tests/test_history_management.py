from pathlib import Path
import unittest
import uuid
from unittest.mock import patch

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import (
    BULK_CONVERSATION_DELETE_MAX,
    conversation_belongs_to_user,
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
)


ROOT = Path(__file__).resolve().parents[1]


class HistoryManagementApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email_a = f"history-a-{suffix}@example.com"
        self.email_b = f"history-b-{suffix}@example.com"
        create_user("historya", self.email_a, "test-pass-123")
        create_user("historyb", self.email_b, "test-pass-123")
        self.user_a = get_user_by_email(self.email_a)
        self.user_b = get_user_by_email(self.email_b)
        self.conversations_a = [
            create_conversation(self.user_a["id"], f"History {index}")
            for index in range(55)
        ]
        self.conversation_b = create_conversation(self.user_b["id"], "Private B")

    def tearDown(self):
        delete_user(self.user_a["id"])
        delete_user(self.user_b["id"])

    def _login(self, user_id, conversation_id=None):
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = user_id
            session_data["role"] = "user"
            if conversation_id is not None:
                session_data["conversation_id"] = conversation_id

    def test_history_is_authenticated_paginated_owned_metadata_only(self):
        self.assertEqual(self.client.get("/api/conversations/history").status_code, 401)
        self._login(self.user_a["id"])
        with patch("app.load_messages", side_effect=AssertionError("history must not load messages")):
            first = self.client.get("/api/conversations/history")
        self.assertEqual(first.status_code, 200)
        payload = first.get_json()
        self.assertEqual(len(payload["conversations"]), 40)
        self.assertTrue(payload["next_cursor"])
        self.assertNotIn(self.conversation_b, [row["id"] for row in payload["conversations"]])
        self.assertEqual(set(payload["conversations"][0]), {"id", "title", "created_at", "pinned"})

        second = self.client.get(f"/api/conversations/history?cursor={payload['next_cursor']}")
        self.assertEqual(second.status_code, 200)
        second_ids = [row["id"] for row in second.get_json()["conversations"]]
        self.assertEqual(len(second_ids), 15)
        self.assertFalse(set(second_ids) & {row["id"] for row in payload["conversations"]})

    def test_bulk_delete_is_all_or_nothing_and_does_not_leak_other_users(self):
        owned = self.conversations_a[0]
        self._login(self.user_a["id"])
        response = self.client.post("/api/conversations/bulk-delete", json={
            "conversation_ids": [owned, self.conversation_b],
        })
        self.assertEqual(response.status_code, 404)
        self.assertTrue(conversation_belongs_to_user(owned, self.user_a["id"]))
        self.assertTrue(conversation_belongs_to_user(self.conversation_b, self.user_b["id"]))

    def test_bulk_delete_deduplicates_and_resets_an_open_deleted_conversation(self):
        active = self.conversations_a[1]
        other = self.conversations_a[2]
        self._login(self.user_a["id"], active)
        response = self.client.post("/api/conversations/bulk-delete", json={
            "conversation_ids": [active, other, active],
        })
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(set(payload["deleted_ids"]), {active, other})
        self.assertFalse(conversation_belongs_to_user(active, self.user_a["id"]))
        self.assertFalse(conversation_belongs_to_user(other, self.user_a["id"]))
        self.assertTrue(conversation_belongs_to_user(payload["new_conversation_id"], self.user_a["id"]))

    def test_bulk_delete_validates_input(self):
        self._login(self.user_a["id"])
        for payload in (
            {},
            {"conversation_ids": []},
            {"conversation_ids": [True]},
            {"conversation_ids": ["1"]},
            {"conversation_ids": [0]},
            {"conversation_ids": list(range(1, BULK_CONVERSATION_DELETE_MAX + 2))},
            {"conversation_ids": [self.conversations_a[0]], "user_id": self.user_b["id"]},
        ):
            self.assertEqual(self.client.post("/api/conversations/bulk-delete", json=payload).status_code, 400)


class HistoryManagementFrontendTests(unittest.TestCase):
    def test_sidebar_skills_and_history_contracts_are_scoped(self):
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        sidebar_nav = template.split('<nav class="sidebar-menu">', 1)[1].split("</nav>", 1)[0]
        history_open_scope = script.split("function openHistoryPanel()", 1)[1].split("function closeHistoryPanel()", 1)[0]
        history_close_scope = script.split("function closeHistoryPanel()", 1)[1].split("function positionSkillsPanel", 1)[0]
        skills_open_scope = script.split("function openSkillsPanel(trigger,", 1)[1].split("function closeSkillsPanel", 1)[0]
        skills_close_scope = script.split("function closeSkillsPanel", 1)[1].split("function showHistoryRowMenu", 1)[0]

        self.assertIn('id="skillsNav"', template)
        skills_scope = template.split('id="skillsNav"', 1)[1].split("</button>", 1)[0]
        self.assertIn("fa-puzzle-piece", skills_scope)
        self.assertNotIn("fa-wand-magic-sparkles", skills_scope)
        self.assertIn("<span>Skills</span>", template)
        self.assertIn('class="menu-item active"', sidebar_nav)
        self.assertNotIn("<span>Chats</span>", sidebar_nav)
        self.assertNotIn("fa-comments", sidebar_nav)
        self.assertIn("<span>Recent Chats</span>", template)
        self.assertIn('id="historyNav"', template)
        self.assertIn('id="historyPanel"', template)
        self.assertIn('id="historySelectToggle"', template)
        self.assertIn('id="historyDeleteSelected"', template)
        self.assertIn('fetch(`/api/conversations/history${cursor}`)', script)
        self.assertIn('"/api/conversations/bulk-delete"', script)
        self.assertIn("function enterMediaComposerMode", script)
        self.assertIn('beginMobileKeyboardDismissal();', history_open_scope)
        self.assertIn('historyPreviousFocus = composerWasFocused ? historyNav : document.activeElement;', history_open_scope)
        self.assertIn('scheduleMobileViewportSync("HISTORY_OPEN");', history_open_scope)
        self.assertIn('scheduleMobileViewportSync("HISTORY_CLOSE");', history_close_scope)
        self.assertIn('shouldRestorePreviousFocus(historyPreviousFocus)', history_close_scope)
        self.assertIn('acquirePageScrollLock("history");', history_open_scope)
        self.assertIn('releasePageScrollLock("history");', history_close_scope)
        self.assertIn("closeMobileSidebar();", script)
        self.assertIn(".history-list", css)
        self.assertIn("overflow-y: auto", css)
        self.assertIn("@media (max-width: 768px)", css)
        self.assertIn("html[data-theme] .menu-item.active", css)
        self.assertIn('skillsNav?.classList.remove("active");', history_open_scope)
        self.assertIn('skillsNav?.classList.add("active");', history_close_scope)
        self.assertIn('historyNav?.classList.remove("active");', skills_open_scope)
        self.assertIn('[skillsNav, pluginBtn].forEach', skills_close_scope)

    def test_history_child_actions_are_portaled_above_the_workspace_and_keep_it_open(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        history_menu_scope = script.split("function showHistoryRowMenu", 1)[1].split("function renameHistoryConversation", 1)[0]
        rename_scope = script.split("function renameHistoryConversation", 1)[1].split("async function applyHistoryDeletion", 1)[0]
        delete_scope = script.split("function deleteHistoryConversation", 1)[1].split("function showHistoryBulkDeleteConfirmation", 1)[0]
        bulk_scope = script.split("function showHistoryBulkDeleteConfirmation", 1)[1].split("async function deleteSelectedHistoryConversations", 1)[0]

        self.assertIn("document.body.appendChild(menu);", history_menu_scope)
        self.assertIn('overlayClass: "history-child-dialog"', rename_scope)
        self.assertIn('overlayClass: "history-child-dialog"', delete_scope)
        self.assertIn('overlay.className = "chat-delete-modal history-child-dialog";', bulk_scope)
        self.assertIn('if (document.querySelector(".history-child-dialog") || document.getElementById("historyRowMenu")) return;', script)
        self.assertIn("restoreHistoryActionFocus(origin)", rename_scope)
        self.assertIn("restoreHistoryActionFocus(origin)", delete_scope)
        self.assertIn("event.key !== \"Escape\"", history_menu_scope)
        self.assertNotIn("closeHistoryPanel()", rename_scope)
        self.assertNotIn("closeHistoryPanel()", delete_scope)
        self.assertNotIn("closeHistoryPanel()", bulk_scope)

        self.assertLess(css.index("z-index: 100120"), css.index("z-index: 100130"))
        self.assertLess(css.index("z-index: 100130"), css.index(".history-child-dialog { z-index: 100140; }"))
        self.assertNotIn("9999999", css)
        self.assertIn("html.veyro-visible-frame .workspace-panel", css)
        self.assertIn("height: var(--veyro-vv-height, 100dvh);", css)
        self.assertIn("html.veyro-visible-frame .workspace-panel-card", css)

    def test_skills_and_history_use_explicit_dark_light_and_glass_materials(self):
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        workspace_scope = css.split("SKILLS + COMPLETE CHAT HISTORY WORKSPACES", 1)[1].split("@media (max-width: 768px)", 1)[0]

        for token in (
            "var(--workspace-backdrop)",
            "var(--workspace-bg)",
            "var(--workspace-row-bg)",
            "var(--workspace-control-bg)",
            "var(--workspace-control-hover)",
            "var(--workspace-border)",
            "var(--workspace-shadow)",
            "var(--workspace-selected-bg)",
            "var(--workspace-selected-border)",
            "var(--workspace-scrollbar-thumb)",
            "var(--surface-text)",
            "var(--surface-muted)",
        ):
            self.assertIn(token, workspace_scope)

        theme_token_scope = css.split("LIQUID GLASS SYSTEM", 1)[1].split(
            "html[data-theme] body", 1
        )[0]
        dark_scope = theme_token_scope.split('html[data-theme="dark"]', 1)[1].split("}", 1)[0]
        light_scope = theme_token_scope.split('html[data-theme="light"]', 1)[1].split("}", 1)[0]
        glass_scope = theme_token_scope.split('html[data-theme="glass"]', 1)[1].split("}", 1)[0]
        self.assertIn("--workspace-bg: #182337;", dark_scope)
        self.assertIn("--workspace-row-bg: #1f2c42;", dark_scope)
        self.assertIn("--workspace-backdrop: rgba(3, 8, 20, 0.64);", dark_scope)
        self.assertIn("--workspace-bg: #f8fbff;", light_scope)
        self.assertIn("--workspace-row-bg: #ffffff;", light_scope)
        self.assertIn("--workspace-backdrop: rgba(63, 82, 110, 0.24);", light_scope)
        self.assertIn("--workspace-bg:", glass_scope)
        self.assertIn("var(--glass-tint)", glass_scope)
        self.assertIn("var(--glass-alpha)", glass_scope)
        self.assertIn("--workspace-backdrop: rgba(24, 43, 74, 0.30);", glass_scope)

        self.assertNotIn("var(--response-dialog-backdrop)", workspace_scope)
        self.assertNotIn("var(--glass-bg)", workspace_scope)
        self.assertIn('html[data-theme="glass"] :is(.workspace-panel-card, .history-row-menu)', workspace_scope)
        self.assertIn("backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturation));", workspace_scope)
        self.assertIn("background: var(--workspace-row-bg);", workspace_scope)
        self.assertIn("background: var(--workspace-control-bg);", workspace_scope)
        self.assertIn("background: var(--workspace-control-hover);", workspace_scope)

    def test_recent_chat_activation_uses_the_existing_loading_flow_without_triggering_actions(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        row_scope = script.split("async function loadConversations()", 1)[1]
        row_scope = row_scope.split("async function loadConversation", 1)[0]
        open_scope = script.split("async function openConversation(id, button)", 1)[1]
        open_scope = open_scope.split("// RELOAD HISTORY", 1)[0]

        self.assertIn('btn.addEventListener("click", activateRecentChat);', row_scope)
        self.assertIn('btn.addEventListener("keydown"', row_scope)
        self.assertIn('["Enter", " ", "Spacebar"]', row_scope)
        self.assertIn('event.target.closest(".recent-chat-actions, .recent-chat-delete")', row_scope)
        self.assertIn("suppressRecentChatActivationUntil", row_scope)
        self.assertIn("await openConversation(chatItem.id, btn);", row_scope)
        self.assertIn("if (await loadConversation(id))", open_scope)
        self.assertIn("highlightChat(button);", open_scope)
        self.assertIn("closeMobileSidebar();", open_scope)
        self.assertIn('btn.classList.toggle("active", Number(chatItem.id) === activeConversationId);', row_scope)


if __name__ == "__main__":
    unittest.main()
