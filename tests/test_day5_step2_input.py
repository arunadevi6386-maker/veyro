import io
import unittest
import uuid
from unittest.mock import patch

from database import create_conversation, create_user, delete_user, get_user_by_email
from services.input_protection import (
    MAX_DOCUMENT_BYTES,
    MAX_DOCUMENT_EXTRACT_CHARS,
    MAX_MESSAGE_CHARS,
    MAX_PROVIDER_HISTORY_MESSAGES,
    MAX_TITLE_CHARS,
    DocumentInputError,
    document_extension,
    extract_document_text,
    validate_chat_title,
    validate_message_length,
    validate_register_fields,
)
from app import app, build_chat_messages
from database import save_message


class _Upload:
    def __init__(self, filename, data):
        self.filename = filename
        self._data = data

    def read(self, size=-1):
        if size is None or size < 0:
            return self._data
        return self._data[:size]


class Day5Step2HelperTests(unittest.TestCase):

    def test_message_length_limit(self):
        validate_message_length("ok")
        with self.assertRaises(ValueError):
            validate_message_length("x" * (MAX_MESSAGE_CHARS + 1))

    def test_title_limit(self):
        self.assertEqual(validate_chat_title("  Hello  "), "Hello")
        with self.assertRaises(ValueError):
            validate_chat_title("t" * (MAX_TITLE_CHARS + 1))

    def test_register_field_limits(self):
        validate_register_fields("user", "a@b.com", "abcdef")
        with self.assertRaises(ValueError):
            validate_register_fields("u", "not-an-email", "abcdef")
        with self.assertRaises(ValueError):
            validate_register_fields("u", "a@b.com", "123")

    def test_document_extension_uses_basename(self):
        self.assertEqual(document_extension("../../secret.pdf"), ".pdf")
        self.assertEqual(document_extension("notes.TXT"), ".txt")

    def test_document_rejects_bad_type_and_oversize(self):
        with self.assertRaises(DocumentInputError):
            extract_document_text(_Upload("virus.exe", b"MZ"))
        with self.assertRaises(DocumentInputError):
            extract_document_text(_Upload("notes.txt", b"a" * (MAX_DOCUMENT_BYTES + 1)))

    def test_txt_document_is_truncated(self):
        text = extract_document_text(
            _Upload("notes.txt", ("hello " * 2000).encode("utf-8"))
        )
        self.assertLessEqual(len(text), MAX_DOCUMENT_EXTRACT_CHARS)
        self.assertTrue(text.startswith("hello"))

    def test_provider_history_stays_capped(self):
        self.assertEqual(MAX_PROVIDER_HISTORY_MESSAGES, 10)


class Day5Step2AskRouteTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email = f"day5i-{suffix}@example.com"
        create_user(f"day5i{suffix}", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conv = create_conversation(self.user["id"], "Day5 input")

    def tearDown(self):
        delete_user(self.user["id"])

    def _login(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.user["id"]
            sess["role"] = "user"
            sess["conversation_id"] = self.conv

    def test_ask_rejects_oversized_message(self):
        self._login()
        response = self.client.post(
            "/ask",
            data={"message": "x" * (MAX_MESSAGE_CHARS + 1)},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_ask_rejects_unsupported_document(self):
        self._login()
        response = self.client.post(
            "/ask",
            data={
                "message": "summarize",
                "document": (io.BytesIO(b"hello"), "payload.exe"),
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    @patch("app.complete_text", return_value="ok")
    def test_ask_accepts_txt_document(self, _mock_text):
        self._login()
        response = self.client.post(
            "/ask",
            data={
                "message": "summarize",
                "document": (io.BytesIO(b"hello world"), "notes.txt"),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json().get("reply"), "ok")

    def test_rename_rejects_long_title_and_bad_json(self):
        self._login()
        long_title = self.client.post(
            "/rename_chat",
            json={"id": self.conv, "title": "t" * (MAX_TITLE_CHARS + 1)},
        )
        self.assertEqual(long_title.status_code, 400)

        bad_json = self.client.post(
            "/rename_chat",
            data="not-json",
            content_type="application/json",
        )
        self.assertEqual(bad_json.status_code, 400)

        bad_id = self.client.post(
            "/rename_chat",
            json={"id": "abc", "title": "ok"},
        )
        self.assertEqual(bad_id.status_code, 400)

    def test_build_chat_messages_truncates_and_caps_history(self):
        for i in range(15):
            save_message(self.conv, "user", f"msg-{i}-" + ("z" * 50))
            save_message(self.conv, "assistant", f"reply-{i}")
        save_message(self.conv, "user", "y" * (MAX_MESSAGE_CHARS + 25))
        bundled = build_chat_messages(self.conv)
        non_system = [m for m in bundled if m["role"] != "system"]
        self.assertEqual(len(non_system), MAX_PROVIDER_HISTORY_MESSAGES)
        self.assertLessEqual(len(non_system[-1]["content"]), MAX_MESSAGE_CHARS)


if __name__ == "__main__":
    unittest.main()
