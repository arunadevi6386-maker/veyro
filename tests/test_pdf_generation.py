import pathlib
import shutil
import tempfile
import unittest
import uuid
from unittest.mock import patch

from pypdf import PdfReader

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import create_conversation, create_user, delete_user, save_message
from services.pdf_generation import (
    MAX_PDF_SOURCE_CHARS,
    PDFGenerationError,
    _document_title,
    create_pdf,
    detect_pdf_intent,
)


class PDFGenerationTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.storage_root = pathlib.Path(tempfile.mkdtemp(prefix="veyro-pdf-tests-"))
        self.original_storage_root = app.config["GENERATED_FILES_ROOT"]
        app.config.update(TESTING=True, GENERATED_FILES_ROOT=str(self.storage_root))
        suffix = uuid.uuid4().hex[:12]
        self.user_a = self._create_user(f"pdf-a-{suffix}@example.com")
        self.user_b = self._create_user(f"pdf-b-{suffix}@example.com")
        self.conversation_a = create_conversation(self.user_a, "PDF test")
        self.conversation_b = create_conversation(self.user_b, "Other PDF test")

    def tearDown(self):
        app.config["GENERATED_FILES_ROOT"] = self.original_storage_root
        for user_id in (self.user_a, self.user_b):
            try:
                delete_user(user_id)
            except Exception:
                pass
        shutil.rmtree(self.storage_root, ignore_errors=True)

    def _create_user(self, email):
        create_user(email.split("@", 1)[0], email, "test-pass-123")
        from database import get_user_by_email
        return get_user_by_email(email)["id"]

    def _login(self, user_id, conversation_id):
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = user_id
            session_data["role"] = "user"
            session_data["conversation_id"] = conversation_id

    def _post(self, message):
        return self.client.post("/ask", data={"message": message})

    @patch("app.enforce_limit", return_value=None)
    def test_previous_answer_export_creates_a_real_owned_pdf_and_persists_card(self, _limited):
        source = "## Solution\n\nStep 1: subtract 7.\n\n**Final Answer:** x = 5"
        save_message(self.conversation_a, "assistant", source)
        self._login(self.user_a, self.conversation_a)

        response = self._post("Is answer ka PDF bana do")

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["reply"], "Your PDF is ready.")
        self.assertEqual(len(payload["generated_files"]), 1)
        generated = payload["generated_files"][0]
        self.assertRegex(generated["id"], r"^[a-f0-9]{32}$")
        self.assertTrue(generated["display_name"].endswith(".pdf"))
        self.assertNotIn("/", generated["display_name"])

        pdf_response = self.client.get(generated["url"])
        try:
            self.assertEqual(pdf_response.status_code, 200)
            self.assertEqual(pdf_response.mimetype, "application/pdf")
            self.assertTrue(pdf_response.data.startswith(b"%PDF-"))
        finally:
            pdf_response.close()
        stored = next(self.storage_root.rglob("*.pdf"))
        reader = PdfReader(str(stored))
        try:
            extracted = "\n".join(page.extract_text() or "" for page in reader.pages)
        finally:
            reader.close()
        self.assertIn("Final Answer:", extracted)

        history = self.client.get(f"/conversation/{self.conversation_a}").get_json()
        self.assertEqual(history[-1]["generated_files"][0]["id"], generated["id"])

        self._login(self.user_b, self.conversation_b)
        self.assertEqual(self.client.get(generated["url"]).status_code, 404)

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="# Python Notes\n\n- Variables\n- Functions")
    def test_pdf_request_can_generate_content_then_attach_a_card(self, mock_complete, _limited):
        self._login(self.user_a, self.conversation_a)
        response = self._post("Python ke short notes bana ke PDF do")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["generated_files"])
        mock_complete.assert_called_once()

    @patch("app.enforce_limit", return_value=None)
    def test_inline_html_is_pdf_text_not_executable_and_server_paths_stay_private(self, _limited):
        self._login(self.user_a, self.conversation_a)
        response = self._post("Is text ko PDF bana do: # ../../secret\n<script>alert(1)</script>")

        self.assertEqual(response.status_code, 200)
        generated = response.get_json()["generated_files"][0]
        self.assertNotIn("..", generated["display_name"])
        self.assertNotIn("/", generated["display_name"])
        stored = next(self.storage_root.rglob("*.pdf")).resolve()
        self.assertTrue(stored.is_relative_to(self.storage_root.resolve()))
        reader = PdfReader(str(stored))
        try:
            extracted = "\n".join(page.extract_text() or "" for page in reader.pages)
        finally:
            reader.close()
        self.assertIn("<script>alert(1)</script>", extracted)

    @patch("app.enforce_limit", return_value=None)
    def test_missing_previous_answer_returns_clear_error(self, _limited):
        self._login(self.user_a, self.conversation_a)
        response = self._post("Is answer ka PDF bana do")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "pdf_source_missing")

    def test_intent_detection_avoids_normal_pdf_questions(self):
        for request in (
            "Create a PDF of this.",
            "Make this into a PDF.",
            "Iska PDF bana do.",
            "Ye notes PDF me bana do.",
            "Previous answer ka PDF bana do.",
            "Is response ko PDF me convert karo.",
        ):
            with self.subTest(request=request):
                self.assertTrue(detect_pdf_intent(request))
        self.assertFalse(detect_pdf_intent("PDF kya hota hai?"))

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="# Notes\n\nPDF-ready content")
    def test_pdf_workflow_is_identical_for_fast_normal_and_smart(self, complete, _limited):
        self._login(self.user_a, self.conversation_a)
        for mode in ("fast", "normal", "smart"):
            with self.subTest(mode=mode):
                response = self.client.post("/ask", data={
                    "message": "Create a PDF of these notes",
                    "response_mode": mode,
                })
                payload = response.get_json()
                self.assertEqual(response.status_code, 200)
                self.assertEqual(payload["response_mode"], mode)
                self.assertEqual(len(payload["generated_files"]), 1)
        self.assertEqual(complete.call_count, 3)

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="content")
    @patch("app.create_pdf", side_effect=PDFGenerationError(
        "pdf_generation_failed", "The PDF could not be generated. Please try again.", 500,
    ))
    def test_pdf_execution_failure_does_not_deny_the_capability(self, _create, _complete, _limited):
        self._login(self.user_a, self.conversation_a)
        response = self._post("Create a PDF of this")
        payload = response.get_json()
        self.assertEqual(response.status_code, 500)
        self.assertEqual(payload["error_code"], "pdf_generation_failed")
        self.assertNotIn("cannot", payload["error"].lower())

    def test_system_prompt_states_the_real_pdf_capability(self):
        from services.prompts import compose_system_prompt
        self.assertIn("PDF export: Veyro can generate a PDF", compose_system_prompt())

    @patch("app.enforce_limit", return_value=None)
    @patch("app.complete_text", return_value="PDF is a portable document format.")
    def test_normal_pdf_question_uses_the_normal_ai_path(self, mock_complete, _limited):
        self._login(self.user_a, self.conversation_a)
        response = self._post("PDF kya hota hai?")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["generated_files"], [])
        mock_complete.assert_called_once()

    def test_oversized_content_is_rejected_before_writing(self):
        with self.assertRaises(PDFGenerationError) as raised:
            create_pdf(self.storage_root, self.user_a, "x" * (MAX_PDF_SOURCE_CHARS + 1))
        self.assertEqual(raised.exception.code, "pdf_content_too_large")
        self.assertFalse(list(self.storage_root.rglob("*.pdf")))

    def test_semantic_heading_beats_conversational_preamble_and_is_not_repeated(self):
        source = (
            "Haan, bilkul. Main is organizational structure ko clean format mein bana deta hoon.\n\n"
            "# Organizational Structure Document\n\n"
            "## Leadership\n\nChief Executive Officer"
        )
        self.assertEqual(_document_title(source), "Organizational Structure Document")

        generated = create_pdf(self.storage_root, self.user_a, source)
        self.assertEqual(generated["display_name"], "Organizational Structure Document.pdf")
        stored = next(self.storage_root.rglob("*.pdf"))
        reader = PdfReader(str(stored))
        try:
            extracted = "\n".join(page.extract_text() or "" for page in reader.pages)
            self.assertEqual(reader.metadata.title, "Organizational Structure Document")
        finally:
            reader.close()
        self.assertEqual(extracted.count("Organizational Structure Document"), 1)
        self.assertNotIn("Haan, bilkul", extracted.split("\n", 1)[0])
