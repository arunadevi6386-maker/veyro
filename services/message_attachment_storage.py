"""Private, durable storage for validated user image attachments."""

from __future__ import annotations

import base64
import binascii
import uuid
from pathlib import Path


class MessageAttachmentStorageError(Exception):
    """Raised when a validated chat image cannot be stored safely."""


def store_message_images(storage_root, user_id, attachments):
    """Persist normalized image bytes under a server-generated private key."""
    root = Path(storage_root).resolve()
    stored = {}
    created = []
    try:
        for attachment in attachments:
            if getattr(attachment, 'kind', None) == 'document':
                attachment_id = uuid.uuid4().hex
                storage_key = f'u{int(user_id)}/{attachment_id}.txt'
                target = (root / storage_key).resolve()
                if root not in target.parents:
                    raise MessageAttachmentStorageError('Document storage path was invalid.')
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(attachment.document_text or '', encoding='utf-8')
                created.append(target)
                stored[attachment.position] = {'id': attachment_id, 'storage_key': storage_key, 'mime_type': attachment.mime_type}
                continue
            if getattr(attachment, "kind", None) != "image":
                continue
            try:
                data = base64.b64decode(attachment.image_base64 or "", validate=True)
            except (ValueError, binascii.Error) as error:
                raise MessageAttachmentStorageError("Validated image data was unavailable.") from error
            if not data:
                raise MessageAttachmentStorageError("Validated image data was unavailable.")

            attachment_id = uuid.uuid4().hex
            storage_key = f"u{int(user_id)}/{attachment_id}.jpg"
            target = (root / storage_key).resolve()
            if root not in target.parents:
                raise MessageAttachmentStorageError("Image storage path was invalid.")
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary_target = target.with_suffix(".part")
            temporary_target.write_bytes(data)
            temporary_target.replace(target)
            created.append(target)
            stored[attachment.position] = {
                "id": attachment_id,
                "storage_key": storage_key,
                "mime_type": "image/jpeg",
            }
    except Exception as error:
        for target in created:
            target.unlink(missing_ok=True)
        if isinstance(error, MessageAttachmentStorageError):
            raise
        raise MessageAttachmentStorageError("The attached image could not be stored.") from error
    return stored


def discard_stored_message_images(storage_root, stored_images):
    """Best-effort cleanup when database persistence fails after file writes."""
    root = Path(storage_root).resolve()
    for metadata in (stored_images or {}).values():
        target = (root / str(metadata.get("storage_key") or "")).resolve()
        if root in target.parents:
            target.unlink(missing_ok=True)


def resolve_message_image(storage_root, storage_key):
    """Resolve a stored normalized JPEG without allowing path traversal."""
    root = Path(storage_root).resolve()
    target = (root / str(storage_key)).resolve()
    if root not in target.parents or target.suffix.lower() != ".jpg":
        return None
    return target if target.is_file() else None
