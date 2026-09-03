import io
import tempfile
import unittest
import uuid
from unittest.mock import patch

from docx import Document
from PIL import Image

from app import app
from database import (
    create_conversation,
    create_user,
    delete_user,
    get_user_by_email,
    load_message_records,
)
from services.ai import ProviderRateLimitError, ProviderUnavailableError
from services.input_protection import MAX_ATTACHMENTS_PER_MESSAGE


def jpeg_bytes(color=(30, 90, 180)):
    output = io.BytesIO()
    Image.new("RGB", (24, 18), color=color).save(output, format="JPEG")
    return output.getvalue()


def image_bytes(image_format):
    output = io.BytesIO()
    image = Image.new("RGB", (24, 18), color=(30, 90, 180))
    if image_format == "GIF":
        image.save(output, format=image_format)
    else:
        image.save(output, format=image_format)
    return output.getvalue()


def docx_bytes(text="DOCX attachment text"):
    output = io.BytesIO()
    document = Document()
    document.add_paragraph(text)
    document.save(output)
    return output.getvalue()


def pdf_bytes(text="PDF attachment text"):
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    output = io.BytesIO()
    output.write(b"%PDF-1.4\n")
    offsets = [0]
    for index, body in enumerate(objects, 1):
        offsets.append(output.tell())
        output.write(f"{index} 0 obj\n".encode("ascii"))
        output.write(body)
        output.write(b"\nendobj\n")
    xref = output.tell()
    output.write(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    output.write(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.write(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii")
    )
    return output.getvalue()


class MultiAttachmentRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self._attachment_root = tempfile.TemporaryDirectory(prefix="veyro-message-attachments-")
        self._original_attachment_root = app.config["MESSAGE_ATTACHMENTS_ROOT"]
        app.config["MESSAGE_ATTACHMENTS_ROOT"] = self._attachment_root.name
        suffix = uuid.uuid4().hex[:10]
        self.email = f"attachments-{suffix}@example.com"
        create_user(f"attachments{suffix}", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conversation_id = create_conversation(self.user["id"], "Attachments")
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = self.user["id"]
            session_data["role"] = "user"
            session_data["conversation_id"] = self.conversation_id

    def tearDown(self):
        try:
            delete_user(self.user["id"])
        finally:
            app.config["MESSAGE_ATTACHMENTS_ROOT"] = self._original_attachment_root
            self._attachment_root.cleanup()

    def post(self, message="check these", attachments=(), **legacy):
        data = {"message": message}
        if attachments:
            data["attachments"] = [
                (io.BytesIO(payload), filename)
                for payload, filename in attachments
            ]
        data.update(legacy)
        return self.client.post("/ask", data=data)

    @patch("app.complete_text", return_value="combined answer")
    @patch("app.describe_images")
    def test_one_to_four_images_are_processed_once_in_order(self, mock_describe, mock_text):
        for count in range(1, MAX_ATTACHMENTS_PER_MESSAGE + 1):
            with self.subTest(count=count):
                attachments = [
                    (jpeg_bytes((index * 20, 80, 160)), f"image-{index}.jpg")
                    for index in range(count)
                ]
                mock_describe.reset_mock()
                mock_describe.return_value = [{
                    "positions": tuple(range(count)),
                    "display_name": ", ".join(f"image-{index}.jpg" for index in range(count)),
                    "text": "first image" if count == 1 else "images handled",
                }]

                response = self.post("describe", attachments)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(mock_describe.call_count, 1)
                if count == 1:
                    self.assertEqual(response.get_json()["reply"], "first image")
                else:
                    prompt = mock_text.call_args.args[0][-1]["content"]
                    for index in range(count):
                        self.assertIn(f"Attachment {index + 1}", prompt)
                        self.assertIn(f"image-{index}.jpg", prompt)

    @patch("app.complete_text", return_value="documents handled")
    @patch("app.describe_images", return_value=[{
        "positions": (0,), "display_name": "photo.jpg", "text": "image handled",
    }])
    def test_pdf_docx_txt_and_mixed_attachments_are_private_model_context(self, _mock_vision, mock_text):
        response = self.post(
            "summarize",
            [
                (jpeg_bytes(), "photo.jpg"),
                (pdf_bytes("PDF private text"), "report.pdf"),
                (docx_bytes("DOCX private text"), "notes.docx"),
                (b"TXT private text", "todo.txt"),
            ],
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["reply"], "documents handled")
        self.assertEqual([item["kind"] for item in payload["attachments"]], [
            "image", "document", "document", "document",
        ])
        model_prompt = mock_text.call_args.args[0][-1]["content"]
        self.assertIn("PDF private text", model_prompt)
        self.assertIn("DOCX private text", model_prompt)
        self.assertIn("TXT private text", model_prompt)

        history = self.client.get(f"/conversation/{self.conversation_id}").get_json()
        serialized = str(history)
        self.assertNotIn("PDF private text", serialized)
        self.assertNotIn("DOCX private text", serialized)
        self.assertNotIn("TXT private text", serialized)
        self.assertEqual(len(history[-2]["attachments"]), 4)
        self.assertEqual(history[-2]["attachments"][1]["display_name"], "report.pdf")

    @patch("app.describe_images")
    def test_fifth_attachment_and_fake_extensions_are_rejected_before_ai(self, mock_describe):
        five_images = [(jpeg_bytes(), f"{index}.jpg") for index in range(5)]
        response = self.post("too many", five_images)
        self.assertEqual(response.status_code, 400)
        payload = response.get_json()
        self.assertIn("up to 4", payload["error"])
        self.assertEqual(payload["error_code"], "attachment_limit")
        self.assertEqual(payload["invalid_attachment_index"], 4)
        self.assertEqual(payload["invalid_attachment_name"], "4.jpg")
        self.assertFalse(payload["retryable"])
        mock_describe.assert_not_called()

        response = self.post("fake", [(pdf_bytes(), "not-an-image.jpg")])
        self.assertEqual(response.status_code, 400)
        payload = response.get_json()
        self.assertEqual(payload["invalid_attachment_index"], 0)
        self.assertEqual(payload["invalid_attachment_name"], "not-an-image.jpg")
        self.assertEqual(load_message_records(self.conversation_id, self.user["id"]), [])
        mock_describe.assert_not_called()

    @patch("app.complete_text")
    def test_empty_unreadable_and_malformed_documents_are_rejected(self, mock_text):
        for payload, filename in (
            (b"", "empty.txt"),
            (b"\x00\x01\x02", "binary.txt"),
            (b"not a zip", "bad.docx"),
            (b"not a pdf", "bad.pdf"),
        ):
            with self.subTest(filename=filename):
                response = self.post("read", [(payload, filename)])
                self.assertEqual(response.status_code, 400)
        mock_text.assert_not_called()
        self.assertEqual(load_message_records(self.conversation_id, self.user["id"]), [])

    @patch("app.complete_text")
    def test_zero_byte_document_is_structured_and_rejected_before_persistence(self, mock_text):
        response = self.post(
            "keep this prompt",
            [(b"", "empty.pdf"), (b"valid text", "keep.txt")],
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json(), {
            "error": "This attachment is empty or unavailable.",
            "error_code": "empty_attachment",
            "invalid_attachment_index": 0,
            "invalid_attachment_name": "empty.pdf",
            "retryable": False,
        })
        self.assertEqual(load_message_records(self.conversation_id, self.user["id"]), [])
        mock_text.assert_not_called()

    @patch("app.complete_text")
    def test_second_invalid_attachment_reports_its_order_and_name(self, mock_text):
        response = self.post(
            "keep the valid file",
            [(b"valid text", "keep.txt"), (b"not a pdf", "broken.pdf")],
        )

        self.assertEqual(response.status_code, 400)
        payload = response.get_json()
        self.assertEqual(payload["error_code"], "invalid_attachment")
        self.assertEqual(payload["invalid_attachment_index"], 1)
        self.assertEqual(payload["invalid_attachment_name"], "broken.pdf")
        self.assertFalse(payload["retryable"])
        self.assertEqual(load_message_records(self.conversation_id, self.user["id"]), [])
        mock_text.assert_not_called()

    @patch("app.complete_text", return_value="document accepted")
    def test_mime_empty_iphone_pdf_uses_signature_validation(self, mock_text):
        response = self.client.post(
            "/ask",
            data={
                "message": "read this",
                "attachments": (io.BytesIO(pdf_bytes()), "iphone-file.pdf", ""),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["reply"], "document accepted")
        mock_text.assert_called_once()

    @patch("app.describe_images", return_value=[{
        "positions": (0,), "display_name": "photo", "text": "seen",
    }])
    def test_supported_image_formats_are_validated_by_content_not_client_mime(self, _mock_vision):
        for image_format, filename in (
            ("JPEG", "photo.jpg"),
            ("PNG", "photo.png"),
            ("WEBP", "photo.webp"),
            ("GIF", "photo.gif"),
        ):
            with self.subTest(filename=filename):
                response = self.post("describe", [(image_bytes(image_format), filename)])
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.get_json()["attachments"][0]["kind"], "image")

    @patch("app.describe_images", return_value=[{
        "positions": (0,), "display_name": "photo.jpg", "text": "seen",
    }])
    def test_five_sequential_image_sends_remain_independent(self, _mock_vision):
        for index in range(5):
            response = self.post(
                f"describe image {index}",
                [(jpeg_bytes((index * 20, 80, 160)), f"photo-{index}.jpg")],
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["reply"], "seen")

    @patch("app.describe_images")
    def test_heic_and_heif_return_a_clear_unsupported_format_error(self, mock_vision):
        for filename in ("iphone.heic", "iphone.heif"):
            with self.subTest(filename=filename):
                response = self.post("describe", [(b"mobile image", filename)])
                payload = response.get_json()
                self.assertEqual(response.status_code, 400)
                self.assertIn("HEIC and HEIF", payload["error"])
                self.assertFalse(payload["retryable"])
        mock_vision.assert_not_called()

    def test_request_size_413_is_structured_and_does_not_persist(self):
        original_limit = app.config.get("MAX_CONTENT_LENGTH")
        app.config["MAX_CONTENT_LENGTH"] = 512
        try:
            response = self.post("oversized request", [(b"x" * 2_048, "large.txt")])
        finally:
            app.config["MAX_CONTENT_LENGTH"] = original_limit

        self.assertEqual(response.status_code, 413)
        payload = response.get_json()
        self.assertEqual(payload["error_code"], "attachment_request_too_large")
        self.assertIn("invalid_attachment_index", payload)
        self.assertIn("invalid_attachment_name", payload)
        self.assertFalse(payload["retryable"])
        self.assertEqual(load_message_records(self.conversation_id, self.user["id"]), [])

    @patch("app.complete_text", side_effect=RuntimeError("provider unavailable"))
    def test_provider_failure_persists_only_the_owned_user_message(self, _mock_text):
        response = self.post("retry this", [(b"retry text", "retry.txt")])
        self.assertEqual(response.status_code, 500)
        records = load_message_records(self.conversation_id, self.user["id"])
        self.assertEqual([record["role"] for record in records], ["user"])
        self.assertEqual(records[0]["attachments"][0]["display_name"], "retry.txt")

    @patch(
        "app.describe_images",
        side_effect=ProviderRateLimitError("nvidia", "vision_primary", retry_after=2),
    )
    def test_rate_limit_does_not_persist_an_assistant_error(self, _mock_vision):
        response = self.post("retry image", [(jpeg_bytes(), "retry.jpg")])
        self.assertEqual(response.status_code, 429)
        records = load_message_records(self.conversation_id, self.user["id"])
        self.assertEqual([record["role"] for record in records], ["user"])

    @patch(
        "app.complete_text",
        side_effect=ProviderUnavailableError("openrouter", "text_primary"),
    )
    def test_document_provider_timeout_is_structured_and_keeps_only_user_message(self, _mock_text):
        response = self.post("summarize", [(b"document content", "retry.txt")])
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json(), {
            "error": "AI service timed out or is unavailable. Please try again.",
            "error_code": "ai_service_unavailable",
            "retryable": True,
        })
        records = load_message_records(self.conversation_id, self.user["id"])
        self.assertEqual([record["role"] for record in records], ["user"])

    @patch("app.describe_images", return_value=[{
        "positions": (0,), "display_name": "legacy.jpg", "text": "seen",
    }])
    def test_legacy_single_image_field_remains_compatible(self, _mock_vision):
        response = self.client.post(
            "/ask",
            data={
                "message": "legacy image",
                "image": (io.BytesIO(jpeg_bytes()), "legacy.jpg"),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["reply"], "seen")

    @patch("app.describe_images", return_value=[{
        "positions": (0,), "display_name": "persisted.jpg", "text": "seen",
    }])
    def test_image_survives_send_completion_history_hydration_and_owner_checked_fetch(self, _mock_vision):
        response = self.post("describe", [(jpeg_bytes(), "persisted.jpg")])
        self.assertEqual(response.status_code, 200)
        response_attachment = response.get_json()["attachments"][0]
        self.assertEqual(response_attachment["kind"], "image")
        self.assertRegex(response_attachment["url"], r"^/message-attachments/[a-f0-9]{32}$")

        # This is the completed-send source used to replace the optimistic FileReader tile.
        image_response = self.client.get(response_attachment["url"])
        self.assertEqual(image_response.status_code, 200)
        self.assertEqual(image_response.content_type, "image/jpeg")
        self.assertTrue(image_response.data.startswith(b"\xff\xd8"))

        # This is the later loadConversation()/page-refresh source; it must be
        # reconstructable without the browser's original File object.
        history = self.client.get(f"/conversation/{self.conversation_id}")
        self.assertEqual(history.status_code, 200)
        hydrated_attachment = next(
            row for row in history.get_json() if row["role"] == "user"
        )["attachments"][0]
        self.assertEqual(hydrated_attachment["url"], response_attachment["url"])
        self.assertEqual(self.client.get(hydrated_attachment["url"]).status_code, 200)

        other_email = f"other-{uuid.uuid4().hex[:10]}@example.com"
        create_user("other", other_email, "test-pass-123")
        other = get_user_by_email(other_email)
        try:
            with self.client.session_transaction() as session_data:
                session_data["user_id"] = other["id"]
                session_data["role"] = "user"
            self.assertEqual(self.client.get(response_attachment["url"]).status_code, 404)
        finally:
            delete_user(other["id"])


class MultiAttachmentFrontendStaticTests(unittest.TestCase):
    def test_attachment_array_preview_and_repeated_multipart_contract(self):
        root = __import__("pathlib").Path(__file__).resolve().parents[1]
        template = (root / "templates" / "index_v2.html").read_text(encoding="utf-8")
        script = (root / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (root / "static" / "style_v2.css").read_text(encoding="utf-8")

        self.assertGreaterEqual(template.count("multiple"), 2)
        self.assertIn("let composerAttachments = []", script)
        self.assertIn("MAX_ATTACHMENTS_PER_MESSAGE = 4", script)
        self.assertIn('formData.append("attachments", attachment.file, attachment.file.name)', script)
        self.assertIn("URL.revokeObjectURL(attachment.objectUrl)", script)
        self.assertIn("clearComposerAttachments();", script)
        self.assertIn("pendingRateLimitedRequest.attachments", script)
        self.assertIn("createImmutableRequestSnapshot(message, attachments, responseMode)", script)
        self.assertIn("askInFlight", script)
        self.assertIn("HEIC and HEIF images are not supported yet", script)
        self.assertIn("attachment-preview-document", css)
        self.assertIn("message-attachment-chip", css)
        self.assertIn("flex-wrap:wrap", css)
        self.assertIn("max-width:100%", css)

    def test_successful_send_replaces_the_optimistic_tile_with_its_persisted_source(self):
        root = __import__("pathlib").Path(__file__).resolve().parents[1]
        script = (root / "static" / "script_v2.js").read_text(encoding="utf-8")
        hydration_scope = script.split("function hydrateOptimisticUserAttachments", 1)[1]
        hydration_scope = hydration_scope.split("function appendUserAttachments", 1)[0]
        send_scope = script.split("async function sendMessage(options = {})", 1)[1]

        self.assertIn('attachment.url.startsWith("/message-attachments/")', hydration_scope)
        self.assertIn("tile.replaceWith(createSentImageTile(attachment, position))", hydration_scope)
        self.assertIn("hydrateOptimisticUserAttachments(userMessageElement, data.attachments || []);", send_scope)


if __name__ == "__main__":
    unittest.main()
