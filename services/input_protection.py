"""Day 5 Step 2: server-side input limits for /ask and related routes.

Limits follow existing product behavior where it already exists
(image 10MB / 1280px, document extract 3000 chars, last 10 chat
messages, auto-title 40 chars, Google username 80 chars).
"""

from __future__ import annotations

import io
import os

from docx import Document
from pypdf import PdfReader

from services.ai import MAX_UPLOAD_BYTES

# Existing Flask request cap is 12MB; keep uploads under that.
MAX_MESSAGE_CHARS = 8000
MAX_DOCUMENT_BYTES = MAX_UPLOAD_BYTES
MAX_DOCUMENT_EXTRACT_CHARS = 3000
MAX_PROVIDER_HISTORY_MESSAGES = 10
MAX_TITLE_CHARS = 80
MAX_TAG_CHARS = 24
MAX_USERNAME_CHARS = 80
MAX_EMAIL_CHARS = 254
MAX_PASSWORD_CHARS = 256
MIN_PASSWORD_CHARS = 6

ALLOWED_DOCUMENT_EXTENSIONS = frozenset({".txt", ".pdf", ".docx"})


class DocumentInputError(Exception):
    """User-facing document validation/processing error."""

    def __init__(self, user_message):
        super().__init__(user_message)
        self.user_message = user_message


def has_file_upload(storage):
    return bool(storage and getattr(storage, "filename", None))


def document_extension(filename):
    name = os.path.basename(filename or "").strip().lower()
    _, ext = os.path.splitext(name)
    return ext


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


def extract_document_text(file_storage):
    filename = getattr(file_storage, "filename", None)
    if not filename:
        raise DocumentInputError("Please upload a valid document.")

    ext = document_extension(filename)
    if ext not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise DocumentInputError(
            "Unsupported document type. Please use TXT, PDF, or DOCX."
        )

    data = read_upload_bytes(
        file_storage,
        MAX_DOCUMENT_BYTES,
        "Document is too large. Please upload a smaller file.",
    )
    stream = io.BytesIO(data)

    if ext == ".txt":
        text = data.decode("utf-8", errors="ignore")
    elif ext == ".pdf":
        reader = PdfReader(stream)
        parts = []
        total = 0
        for page in reader.pages:
            parts.append(page.extract_text() or "")
            total = sum(len(part) for part in parts)
            if total >= MAX_DOCUMENT_EXTRACT_CHARS:
                break
        text = "".join(parts)
    else:
        doc = Document(stream)
        text = "\n".join(para.text for para in doc.paragraphs)

    return text[:MAX_DOCUMENT_EXTRACT_CHARS]
