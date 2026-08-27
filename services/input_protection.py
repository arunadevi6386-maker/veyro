"""Day 5 Step 2: server-side input limits for /ask and related routes.

Limits follow existing product behavior where it already exists
(image 10MB / 1280px, document extract 3000 chars, last 10 chat
messages, auto-title 40 chars, Google username 80 chars).
"""

from __future__ import annotations

import io
import os
import zipfile
from dataclasses import dataclass

from docx import Document
from pypdf import PdfReader
from werkzeug.utils import secure_filename

from services.ai import MAX_UPLOAD_BYTES, VisionImageError, prepare_vision_image

# Keep individual uploads bounded even when a request contains several files.
MAX_MESSAGE_CHARS = 8000
MAX_DOCUMENT_BYTES = MAX_UPLOAD_BYTES
MAX_DOCUMENT_EXTRACT_CHARS = 40_000
MAX_TOTAL_DOCUMENT_EXTRACT_CHARS = 100_000
MAX_TOTAL_ATTACHMENT_BYTES = 20 * 1024 * 1024
MAX_ATTACHMENTS_PER_MESSAGE = 4
MAX_PDF_PAGES = 50
MAX_DOCX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
MAX_PROVIDER_HISTORY_MESSAGES = 10
MAX_TITLE_CHARS = 80
MAX_TAG_CHARS = 24
MAX_USERNAME_CHARS = 80
MAX_EMAIL_CHARS = 254
MAX_PASSWORD_CHARS = 256
MIN_PASSWORD_CHARS = 6

ALLOWED_DOCUMENT_EXTENSIONS = frozenset({".txt", ".pdf", ".docx"})
ALLOWED_IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png", ".webp", ".gif"})
UNSUPPORTED_MOBILE_IMAGE_EXTENSIONS = frozenset({".heic", ".heif"})


class DocumentInputError(Exception):
    """User-facing document validation/processing error."""

    def __init__(self, user_message):
        super().__init__(user_message)
        self.user_message = user_message


class AttachmentInputError(DocumentInputError):
    """Safe, user-facing validation failure for any uploaded attachment."""

    def __init__(
        self,
        user_message,
        error_code="invalid_attachment",
        invalid_attachment_index=None,
        invalid_attachment_name=None,
    ):
        super().__init__(user_message)
        self.error_code = error_code
        self.invalid_attachment_index = invalid_attachment_index
        self.invalid_attachment_name = invalid_attachment_name

    def attach_context(self, position, display_name):
        if self.invalid_attachment_index is None:
            self.invalid_attachment_index = position
        if self.invalid_attachment_name is None:
            self.invalid_attachment_name = display_name
        return self


@dataclass(frozen=True)
class ValidatedAttachment:
    position: int
    kind: str
    display_name: str
    mime_type: str
    size: int
    image_base64: str | None = None
    image_mime_type: str | None = None
    document_text: str | None = None

    def metadata(self):
        return {
            "position": self.position,
            "kind": self.kind,
            "display_name": self.display_name,
            "mime_type": self.mime_type,
            "size": self.size,
        }


def has_file_upload(storage):
    return bool(storage and getattr(storage, "filename", None))


def document_extension(filename):
    name = os.path.basename(filename or "").strip().lower()
    _, ext = os.path.splitext(name)
    return ext


def safe_attachment_filename(filename, position):
    """Store and display only a basename-safe, bounded attachment label."""
    safe_name = secure_filename(os.path.basename(filename or ""))
    if not safe_name:
        safe_name = f"attachment-{position + 1}"
    return safe_name[:120]


def validate_message_length(message):
    if len(message or "") > MAX_MESSAGE_CHARS:
        raise ValueError(
            "Message is too long. Please shorten it and try again."
        )
    return message or ""


def validate_chat_title(title):
    cleaned = (title or "").strip()
    if not cleaned:
        raise ValueError("Title cannot be empty.")
    if len(cleaned) > MAX_TITLE_CHARS:
        raise ValueError("Title is too long.")
    return cleaned


def validate_chat_tag(tag):
    cleaned = "" if tag is None else str(tag).strip()
    if len(cleaned) > MAX_TAG_CHARS:
        raise ValueError("Tag is too long.")
    return cleaned


def validate_register_fields(username, email, password):
    if not username or not email or not password:
        raise ValueError("All fields are required.")
    if len(username) > MAX_USERNAME_CHARS:
        raise ValueError("Username is too long.")
    if len(email) > MAX_EMAIL_CHARS or "@" not in email:
        raise ValueError("Please enter a valid email address.")
    if len(password) < MIN_PASSWORD_CHARS:
        raise ValueError("Password must be at least 6 characters.")
    if len(password) > MAX_PASSWORD_CHARS:
        raise ValueError("Password is too long.")
    return username, email, password


def read_upload_bytes(file_storage, max_bytes, too_large_message):
    data = file_storage.read(max_bytes + 1)
    if not data:
        raise DocumentInputError("Please upload a valid document.")
    if len(data) > max_bytes:
        raise DocumentInputError(too_large_message)
    return data


def _read_attachment_bytes(file_storage):
    try:
        return read_upload_bytes(
            file_storage,
            MAX_DOCUMENT_BYTES,
            "Each attachment must be 10 MB or smaller.",
        )
    except DocumentInputError as error:
        if error.user_message == "Please upload a valid document.":
            raise AttachmentInputError(
                "This attachment is empty or unavailable.",
                error_code="empty_attachment",
            ) from error
        raise AttachmentInputError(
            error.user_message,
            error_code="attachment_too_large",
        ) from error


def _readable_text(text):
    cleaned = "".join(
        character
        for character in (text or "")
        if character.isprintable() or character in "\n\r\t"
    ).strip()
    if not cleaned:
        raise AttachmentInputError("No readable text found in this document.")
    return cleaned[:MAX_DOCUMENT_EXTRACT_CHARS]


def _extract_txt_text(data):
    if b"\x00" in data:
        raise AttachmentInputError("No readable text found in this document.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("utf-8", errors="replace")
        if text.count("\ufffd") > max(8, len(text) // 100):
            raise AttachmentInputError("No readable text found in this document.")
    return _readable_text(text)


def _extract_pdf_text(data):
    if not data.startswith(b"%PDF"):
        raise AttachmentInputError("This file is not a valid PDF document.")
    try:
        reader = PdfReader(io.BytesIO(data), strict=True)
        if reader.is_encrypted:
            raise AttachmentInputError("Encrypted documents are not supported.")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise AttachmentInputError("PDFs may contain up to 50 pages.")
        parts = []
        remaining = MAX_DOCUMENT_EXTRACT_CHARS
        for page in reader.pages:
            if remaining <= 0:
                break
            page_text = page.extract_text() or ""
            parts.append(page_text[:remaining])
            remaining -= len(parts[-1])
    except AttachmentInputError:
        raise
    except Exception as error:
        raise AttachmentInputError("This file is not a readable PDF document.") from error
    return _readable_text("\n".join(parts))


def _validate_docx_archive(data):
    if not zipfile.is_zipfile(io.BytesIO(data)):
        raise AttachmentInputError("This file is not a valid DOCX document.")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            infos = archive.infolist()
            if not infos or len(infos) > 2_000:
                raise AttachmentInputError("This DOCX document is not supported.")
            if any(info.flag_bits & 0x1 for info in infos):
                raise AttachmentInputError("Encrypted documents are not supported.")
            if sum(info.file_size for info in infos) > MAX_DOCX_UNCOMPRESSED_BYTES:
                raise AttachmentInputError("This DOCX document is too large to process.")
            names = {info.filename for info in infos}
            lower_names = {name.lower() for name in names}
            if not {"[Content_Types].xml", "word/document.xml"}.issubset(names):
                raise AttachmentInputError("This file is not a valid DOCX document.")
            if any(name.endswith("vbaproject.bin") for name in lower_names):
                raise AttachmentInputError("Macro-enabled documents are not supported.")
    except AttachmentInputError:
        raise
    except (OSError, zipfile.BadZipFile, ValueError) as error:
        raise AttachmentInputError("This file is not a valid DOCX document.") from error


def _extract_docx_text(data):
    _validate_docx_archive(data)
    try:
        document = Document(io.BytesIO(data))
        parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text]
        for table in document.tables:
            for row in table.rows:
                parts.append("\t".join(cell.text for cell in row.cells))
    except Exception as error:
        raise AttachmentInputError("This file is not a readable DOCX document.") from error
    return _readable_text("\n".join(parts))


def _extract_document_bytes(data, extension):
    if extension == ".txt":
        return _extract_txt_text(data), "text/plain"
    if extension == ".pdf":
        return _extract_pdf_text(data), "application/pdf"
    if extension == ".docx":
        return (
            _extract_docx_text(data),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    raise AttachmentInputError("Unsupported document type. Please use TXT, PDF, or DOCX.")


def _validated_attachment(file_storage, position):
    filename = getattr(file_storage, "filename", None)
    if not filename:
        raise AttachmentInputError("Please upload a valid attachment.")

    extension = document_extension(filename)
    if extension in UNSUPPORTED_MOBILE_IMAGE_EXTENSIONS:
        raise AttachmentInputError(
            "HEIC and HEIF images are not supported yet. Please choose JPG, PNG, WEBP, or GIF."
        )
    if extension not in ALLOWED_IMAGE_EXTENSIONS | ALLOWED_DOCUMENT_EXTENSIONS:
        raise AttachmentInputError(
            "Unsupported attachment type. Please use JPG, JPEG, PNG, WEBP, GIF, PDF, DOCX, or TXT."
        )

    display_name = safe_attachment_filename(filename, position)
    data = _read_attachment_bytes(file_storage)

    if extension in ALLOWED_IMAGE_EXTENSIONS:
        try:
            prepared = prepare_vision_image(data)
        except VisionImageError as error:
            raise AttachmentInputError(error.user_message) from error
        return ValidatedAttachment(
            position=position,
            kind="image",
            display_name=display_name,
            mime_type=prepared["mime_type"],
            size=len(data),
            image_base64=prepared["image_base64"],
            image_mime_type=prepared["mime_type"],
        )

    text, detected_mime = _extract_document_bytes(data, extension)
    return ValidatedAttachment(
        position=position,
        kind="document",
        display_name=display_name,
        mime_type=detected_mime,
        size=len(data),
        document_text=text,
    )


def validate_attachments(file_storages):
    """Validate ordered multipart uploads once and return safe, bounded records."""
    uploads = [storage for storage in file_storages if has_file_upload(storage)]
    if len(uploads) > MAX_ATTACHMENTS_PER_MESSAGE:
        position = MAX_ATTACHMENTS_PER_MESSAGE
        raise AttachmentInputError(
            "You can attach up to 4 files per message.",
            error_code="attachment_limit",
            invalid_attachment_index=position,
            invalid_attachment_name=safe_attachment_filename(
                uploads[position].filename,
                position,
            ),
        )

    attachments = []
    total_bytes = 0
    total_document_chars = 0
    for position, storage in enumerate(uploads):
        display_name = safe_attachment_filename(storage.filename, position)
        try:
            attachment = _validated_attachment(storage, position)
        except AttachmentInputError as error:
            raise error.attach_context(position, display_name)
        total_bytes += attachment.size
        if total_bytes > MAX_TOTAL_ATTACHMENT_BYTES:
            raise AttachmentInputError(
                "Attachments must total 20 MB or less.",
                error_code="attachment_total_too_large",
                invalid_attachment_index=position,
                invalid_attachment_name=display_name,
            )
        if attachment.document_text is not None:
            total_document_chars += len(attachment.document_text)
            if total_document_chars > MAX_TOTAL_DOCUMENT_EXTRACT_CHARS:
                raise AttachmentInputError(
                    "The attached documents contain too much text to process together.",
                    error_code="attachment_text_too_large",
                    invalid_attachment_index=position,
                    invalid_attachment_name=display_name,
                )
        attachments.append(attachment)
    return attachments


def extract_document_text(file_storage):
    attachment = _validated_attachment(file_storage, 0)
    if attachment.kind != "document" or attachment.document_text is None:
        raise DocumentInputError("Unsupported document type. Please use TXT, PDF, or DOCX.")
    return attachment.document_text
