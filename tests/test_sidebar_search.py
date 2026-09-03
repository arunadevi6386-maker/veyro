from pathlib import Path
import unittest
import uuid
from unittest import mock

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
import database
from database import (
    CONVERSATION_SEARCH_RESULT_LIMIT_DEFAULT,
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
    save_message,
)


ROOT = Path(__file__).resolve().parents[1]


class SidebarSearchRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        create_user("search-a", f"search-a-{suffix}@example.com", "test-pass-123")
        create_user("search-b", f"search-b-{suffix}@example.com", "test-pass-123")
        self.user_a = get_user_by_email(f"search-a-{suffix}@example.com")
        self.user_b = get_user_by_email(f"search-b-{suffix}@example.com")
        self.title_conversation = create_conversation(self.user_a["id"], "Quarterly roadmap")
        self.message_conversation = create_conversation(self.user_a["id"], "Implementation notes")
        save_message(
            self.message_conversation, "assistant", "The orchid migration needs a rollback plan."
        )
        self.owned_orchid_conversation = create_conversation(self.user_a["id"], "Orchid delivery plan")
        self.other_conversation = create_conversation(self.user_b["id"], "Orchid private plan")
        save_message(self.other_conversation, "assistant", "The orchid details belong only to user B.")
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = self.user_a["id"]
            session_data["role"] = "user"
            session_data["conversation_id"] = self.title_conversation

    def tearDown(self):
        delete_user(self.user_a["id"])
        delete_user(self.user_b["id"])

    def search(self, query):
        return self.client.get("/api/conversations/search", query_string={"q": query})

    def test_title_search_is_case_insensitive_and_does_not_search_messages(self):
        title_response = self.search("QUARTERLY")
        self.assertEqual(title_response.status_code, 200)
        title_result = title_response.get_json()["results"][0]
        self.assertEqual(title_result, {
            "conversation_id": self.title_conversation,
            "title": "Quarterly roadmap",
        })

        message_response = self.search("rollback plan")
        self.assertEqual(message_response.status_code, 200)
        self.assertEqual(message_response.get_json()["results"], [])

    def test_search_is_owner_scoped_and_tampered_conversation_access_stays_forbidden(self):
        results = self.search("orchid").get_json()["results"]
        self.assertEqual([item["conversation_id"] for item in results], [self.owned_orchid_conversation])
        self.assertNotIn("user B", str(results))
        self.assertEqual(self.client.get(f"/conversation/{self.other_conversation}").status_code, 403)

    def test_postgresql_uses_the_same_title_only_query_shape(self):
        class RecordingConnection:
            row_factory = None

            def __init__(self):
                self.statement = None
                self.params = None
                self.closed = False

            def execute(self, statement, params):
                self.statement = statement
                self.params = params
                return self

            def fetchall(self):
                return [(41, "Hello")]

            def close(self):
                self.closed = True

        connection = RecordingConnection()
        with mock.patch.object(database, "DATABASE_BACKEND", "postgresql"), mock.patch.object(database, "connect_db", return_value=connection):
            results = database.search_owned_conversations(9, "hello")

        self.assertEqual(results, [{"conversation_id": 41, "title": "Hello"}])
        self.assertIn("LOWER(title) LIKE LOWER(?)", connection.statement)
        self.assertNotIn("chats", connection.statement.lower())
        self.assertEqual(connection.params, (9, "%hello%", CONVERSATION_SEARCH_RESULT_LIMIT_DEFAULT))
        self.assertTrue(connection.closed)

    def test_search_is_bounded_and_treats_sql_wildcards_literally(self):
        literal_conversation = create_conversation(self.user_a["id"], "100%_literal search")
        for index in range(CONVERSATION_SEARCH_RESULT_LIMIT_DEFAULT + 5):
            create_conversation(self.user_a["id"], f"bounded needle {index}")

        literal_results = self.search("100%_").get_json()["results"]
        self.assertEqual([item["conversation_id"] for item in literal_results], [literal_conversation])
        bounded_results = self.search("bounded needle").get_json()["results"]
        self.assertEqual(len(bounded_results), CONVERSATION_SEARCH_RESULT_LIMIT_DEFAULT)

    def test_empty_short_long_and_unauthenticated_queries_are_rejected_safely(self):
        for query in ("", " ", "x", "a" * 81):
            self.assertEqual(self.search(query).status_code, 400)

        anonymous = app.test_client().get("/api/conversations/search", query_string={"q": "orchid"})
        self.assertIn(anonymous.status_code, {302, 401, 403})

    def test_server_failure_returns_one_json_error_payload(self):
        with mock.patch("app.search_owned_conversations", side_effect=RuntimeError("database unavailable")):
            response = self.search("quarterly")

        self.assertEqual(response.status_code, 500)
        self.assertIsInstance(response.get_json(), dict)
        self.assertIn("error", response.get_json())


class SidebarSearchFrontendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        cls.script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

    def test_sidebar_search_is_debounced_accessible_and_safe_to_render(self):
        for identifier in ("searchBtn", "sidebarSearchPanel", "sidebarSearchInput", "sidebarSearchResults"):
            self.assertIn(f'id="{identifier}"', self.template)
        self.assertIn('aria-controls="sidebarSearchPanel"', self.template)
        self.assertIn('role="status"', self.template)
        self.assertIn("function searchSidebarConversations", self.script)
        self.assertIn("/api/conversations/search?q=${encodeURIComponent(query)}", self.script)
        self.assertIn("}, 240);", self.script)
        self.assertIn('sidebarSearchResults?.setAttribute("aria-busy", "true")', self.script)
        self.assertIn('sidebarSearchResults?.removeAttribute("aria-busy")', self.script)
        self.assertIn("title.textContent", self.script)
        self.assertNotIn("matched_message_id", self.script)
        renderer_scope = self.script.split("function renderSidebarSearchResults", 1)[1].split("async function searchSidebarConversations", 1)[0]
        self.assertNotIn("snippet.textContent", renderer_scope)
        self.assertIn("function cancelSidebarSearchRequest", self.script)
        self.assertIn("requestId !== sidebarSearchRequestId || sidebarSearchPanel?.hidden", self.script)

    def test_result_navigation_opens_the_conversation_without_message_search_state(self):
        scope = self.script.split("async function openSidebarSearchResult", 1)[1].split("function renderSidebarSearchResults", 1)[0]
        self.assertIn("setSidebarSearchOpen(false);", scope)
        self.assertIn("await loadConversation(conversationId)", scope)
        self.assertIn("await loadConversations();", scope)
        self.assertNotIn("sidebarSearchResultMessage", scope)
        self.assertNotIn("sidebar-search-match-highlight", self.script)
        self.assertNotIn(".message.sidebar-search-match-highlight", self.css)

    def test_one_explicit_close_control_clears_and_closes_search(self):
        search_panel = self.template.split('<section id="sidebarSearchPanel"', 1)[1].split("</section>", 1)[0]
        self.assertEqual(search_panel.count('id="sidebarSearchClear"'), 1)
        self.assertEqual(search_panel.count("fa-xmark"), 1)
        self.assertIn('aria-label="Close chat search"', search_panel)
        self.assertNotIn('id="sidebarSearchClear" type="button" aria-label="Close chat search" hidden', search_panel)
        self.assertIn("input::-webkit-search-cancel-button", self.css)
        clear_scope = self.script.split("if (sidebarSearchClear)", 1)[1].split("function shouldCloseMobileSidebarFromSwipe", 1)[0]
        self.assertIn("setSidebarSearchOpen(false);", clear_scope)
        self.assertIn("searchBtn?.focus();", clear_scope)
        self.assertEqual(self.script.count('"Could not search chats."'), 1)

    def test_compact_recent_cards_and_mobile_sidebar_close_paths_remain(self):
        self.assertIn(".sidebar .recent-chat", self.css)
        compact_scope = self.css.split(".sidebar .recent-chat {", 1)[1].split("}", 1)[0]
        self.assertIn("min-height: 44px", compact_scope)
        self.assertIn("padding: 6px 8px", compact_scope)
        self.assertIn("text-overflow: ellipsis", self.css)
        self.assertNotIn('id="sidebarClose"', self.template)
        self.assertIn("function closeMobileSidebar()", self.script)
        self.assertIn("shouldCloseMobileSidebarFromSwipe", self.script)
        self.assertIn("closeMobileSidebar();", self.script)


if __name__ == "__main__":
    unittest.main()
