"""Small, provider-neutral contracts for future multimodal session adapters.

This module describes identity and authorization boundaries only. It deliberately
does not capture, store, or transmit audio, screen, or camera content.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


MULTIMODAL_SESSION_CONTRACT = "veyro.multimodal-session.v1"
NORMALIZED_INPUT_CONTRACT = "veyro.normalized-input.v1"
OUTPUT_OWNERSHIP_CONTRACT = "veyro.output-ownership.v1"
SOURCE_TYPES = frozenset({"voice", "screen", "camera", "chat"})
PERSISTENT_RETENTION_POLICIES = frozenset({"project", "30_days", "90_days"})


@dataclass(frozen=True)
class SourcePermission:
    source_id: str
    source_type: str
    device_id: str | None
    granted: bool
    capture_allowed: bool
    persist_allowed: bool = False


@dataclass(frozen=True)
class ContextSelection:
    source_id: str | None
    source_type: str | None
    ambiguous: bool = False
    clarification_required: bool = False


def _identifier(value, field, *, optional=False):
    if value is None and optional:
        return None
    value = str(value or "").strip()
    if not value or len(value) > 128 or any(character.isspace() for character in value):
        raise ValueError(f"invalid {field}")
    return value


def build_voice_session_context(conversation_id):
    """Create the server-owned context embedded in the existing signed identity."""
    return {
        "contract": MULTIMODAL_SESSION_CONTRACT,
        "source_id": "voice-primary",
        "source_type": "voice",
        "device_id": None,
        "allowed_sources": ["voice"],
        "cancellation_generation": 0,
        "output_ownership_contract": OUTPUT_OWNERSHIP_CONTRACT,
        "memory_scope": {
            "kind": "conversation",
            "conversation_id": int(conversation_id),
            "persistent": False,
            "retention": "session",
        },
    }


def validate_session_context(context, conversation_id):
    if not isinstance(context, dict) or context.get("contract") != MULTIMODAL_SESSION_CONTRACT:
        raise ValueError("invalid multimodal session context")
    source_type = context.get("source_type")
    if source_type not in SOURCE_TYPES:
        raise ValueError("invalid source type")
    _identifier(context.get("source_id"), "source_id")
    _identifier(context.get("device_id"), "device_id", optional=True)
    generation = context.get("cancellation_generation")
    if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
        raise ValueError("invalid cancellation generation")
    allowed = context.get("allowed_sources")
    if not isinstance(allowed, list) or source_type not in allowed or any(item not in SOURCE_TYPES for item in allowed):
        raise ValueError("invalid allowed sources")
    memory = context.get("memory_scope")
    if (
        not isinstance(memory, dict)
        or memory.get("kind") != "conversation"
        or memory.get("conversation_id") != int(conversation_id)
        or memory.get("persistent") is not False
        or memory.get("retention") != "session"
    ):
        raise ValueError("invalid conversation memory scope")
    return context


def authorize_source(permission: SourcePermission):
    """Authorize a source explicitly; device presence/pairing is never sufficient."""
    _identifier(permission.source_id, "source_id")
    _identifier(permission.device_id, "device_id", optional=True)
    if permission.source_type not in SOURCE_TYPES:
        raise ValueError("invalid source type")
    if not permission.granted or not permission.capture_allowed:
        raise PermissionError("source permission was not granted")
    return permission


def normalize_input_event(raw, *, identity, permission: SourcePermission):
    """Normalize content-free event metadata against the signed session scope."""
    authorize_source(permission)
    if not isinstance(raw, Mapping) or not isinstance(identity, Mapping):
        raise ValueError("invalid input event")
    if raw.get("source_id") != permission.source_id or raw.get("source_type") != permission.source_type:
        raise PermissionError("input source does not match its permission")
    if raw.get("device_id") != permission.device_id:
        raise PermissionError("input device does not match its permission")
    for field in ("session_id", "turn_id", "event_id"):
        _identifier(raw.get(field), field)
    occurred_at_ms = raw.get("occurred_at_ms")
    generation = raw.get("cancellation_generation")
    if isinstance(occurred_at_ms, bool) or not isinstance(occurred_at_ms, (int, float)) or occurred_at_ms < 0:
        raise ValueError("invalid event timestamp")
    if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
        raise ValueError("invalid cancellation generation")
    if raw.get("session_id") != identity.get("client_session_id"):
        raise PermissionError("event session is outside the signed identity")
    return {
        "contract": NORMALIZED_INPUT_CONTRACT,
        "session_id": raw["session_id"],
        "turn_id": raw["turn_id"],
        "event_id": raw["event_id"],
        "source_id": permission.source_id,
        "source_type": permission.source_type,
        "device_id": permission.device_id,
        "occurred_at_ms": occurred_at_ms,
        "cancellation_generation": generation,
        "payload_kind": _identifier(raw.get("payload_kind"), "payload_kind"),
        "user_id": int(identity["user_id"]),
        "conversation_id": int(identity["conversation_id"]),
    }


def select_context(question, active_sources, previous=None):
    """Select screen/camera context, preserving it until the question changes it."""
    sources = {item.source_type: item for item in active_sources if item.granted and item.capture_allowed}
    normalized = " ".join(str(question or "").casefold().split())
    mentions_screen = any(term in normalized for term in ("screen", "display", "window", "स्क्रीन"))
    mentions_camera = any(term in normalized for term in ("camera", "कैमरा"))
    if mentions_screen != mentions_camera:
        selected_type = "screen" if mentions_screen else "camera"
        selected = sources.get(selected_type)
        return ContextSelection(selected.source_id, selected_type) if selected else ContextSelection(None, None)
    deictic = any(term in normalized for term in ("what is this", "what's this", "ye kya hai", "ये क्या है"))
    visual_sources = [sources[kind] for kind in ("screen", "camera") if kind in sources]
    if deictic and len(visual_sources) > 1:
        return ContextSelection(None, None, ambiguous=True, clarification_required=True)
    if deictic and len(visual_sources) == 1:
        selected = visual_sources[0]
        return ContextSelection(selected.source_id, selected.source_type)
    if previous and previous.source_id:
        selected = next((item for item in sources.values() if item.source_id == previous.source_id), None)
        if selected:
            return ContextSelection(selected.source_id, selected.source_type)
    return ContextSelection(None, None)


def validate_memory_scope(scope, *, authorized_project_ids=()):
    """Validate opt-in account preferences or isolated project memory metadata."""
    if not isinstance(scope, Mapping):
        raise ValueError("invalid memory scope")
    kind = scope.get("kind")
    consent = scope.get("consent") is True
    if kind == "account_preferences":
        if not consent or scope.get("retention") != "account":
            raise PermissionError("persistent account preferences require consent")
        return dict(scope)
    if kind != "project":
        raise ValueError("invalid memory scope kind")
    project_id = _identifier(scope.get("project_id"), "project_id")
    if not consent or scope.get("retention") not in PERSISTENT_RETENTION_POLICIES:
        raise PermissionError("persistent project memory requires consent and retention")
    authorized = {str(value) for value in authorized_project_ids}
    if project_id not in authorized:
        raise PermissionError("project memory is outside the authorized scope")
    return dict(scope)
