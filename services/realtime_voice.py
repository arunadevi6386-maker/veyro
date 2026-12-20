"""Server-only OpenAI Realtime session configuration and credential minting."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass

import requests
from dotenv import load_dotenv
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from services.multimodal_session import build_voice_session_context, validate_session_context
from services.realtime_context import render_realtime_instructions, validate_realtime_context_claim


load_dotenv()

OPENAI_API_KEY = (os.getenv("OPENAI_API_KEY") or "").strip()
REALTIME_MODEL = (os.getenv("VEYRO_REALTIME_MODEL") or "gpt-realtime-2.1").strip()
REALTIME_FEMALE_VOICE = (os.getenv("VEYRO_REALTIME_FEMALE_VOICE") or "marin").strip()
REALTIME_MALE_VOICE = (os.getenv("VEYRO_REALTIME_MALE_VOICE") or "cedar").strip()
REALTIME_TRANSCRIPTION_MODEL = (
    os.getenv("VEYRO_REALTIME_TRANSCRIPTION_MODEL") or "gpt-4o-mini-transcribe"
).strip()
REALTIME_CLIENT_SECRET_URL = "https://api.openai.com/v1/realtime/client_secrets"
REALTIME_CREDENTIAL_TIMEOUT_SECONDS = 10
SUPPORTED_REALTIME_VOICES = frozenset({
    "alloy", "ash", "ballad", "coral", "echo", "sage", "shimmer", "verse", "marin", "cedar",
})
VOICE_CAPABILITY_CONTRACT = "veyro.voice.capabilities.v1"
VOICE_SESSION_IDENTITY_CONTRACT = "veyro.session-identity.v1"
VOICE_SESSION_IDENTITY_MAX_AGE_SECONDS = 60 * 60
VOICE_SESSION_IDENTITY_SALT = "veyro-realtime-session-v1"

VOICE_INSTRUCTIONS = """You are Veyro in Voice Mode. Answer directly in the first sentence, then continue naturally only as needed. Be concise and conversational. Understand and naturally reply in Hindi, Hinglish, or English to match the user. Do not speak markdown, formatting symbols, giant lists, or filler such as 'That's a great question' unless genuinely useful. Handle interruptions naturally and preserve Veyro's identity and helpful personality."""


@dataclass(frozen=True)
class RealtimeVoiceError(Exception):
    code: str
    message: str
    status: int = 503
    retryable: bool = True

    def __str__(self):
        return self.message


@dataclass(frozen=True)
class RealtimeSessionIdentityError(Exception):
    code: str
    message: str
    status: int

    def __str__(self):
        return self.message


def create_realtime_session_identity(
    user_id, conversation_id, client_session_id, signing_secret, realtime_context=None
):
    """Sign the immutable owner/conversation scope for one browser voice session."""
    serializer = URLSafeTimedSerializer(
        str(signing_secret),
        salt=VOICE_SESSION_IDENTITY_SALT,
    )
    multimodal_context = build_voice_session_context(conversation_id)
    realtime_context_claim = realtime_context.claim() if realtime_context is not None else None
    identity_payload = {
        "contract": VOICE_SESSION_IDENTITY_CONTRACT,
        "user_id": int(user_id),
        "conversation_id": int(conversation_id),
        "client_session_id": str(client_session_id),
        "scope": "conversation",
        "multimodal": multimodal_context,
    }
    if realtime_context_claim is not None:
        identity_payload["realtime_context"] = realtime_context_claim
    token = serializer.dumps(identity_payload)
    response = {
        "contract": VOICE_SESSION_IDENTITY_CONTRACT,
        "token": token,
        "client_session_id": str(client_session_id),
        "conversation_id": int(conversation_id),
        "expires_in": VOICE_SESSION_IDENTITY_MAX_AGE_SECONDS,
        "multimodal": multimodal_context,
    }
    if realtime_context_claim is not None:
        response["realtime_context"] = realtime_context_claim
    return response


def verify_realtime_session_identity(token, signing_secret, max_age=None):
    """Verify and return the server-authenticated scope carried by a voice session."""
    serializer = URLSafeTimedSerializer(
        str(signing_secret),
        salt=VOICE_SESSION_IDENTITY_SALT,
    )
    try:
        payload = serializer.loads(
            str(token or ""),
            max_age=max_age or VOICE_SESSION_IDENTITY_MAX_AGE_SECONDS,
        )
    except SignatureExpired:
        raise RealtimeSessionIdentityError(
            "realtime_session_expired",
            "The realtime voice session expired before this turn could be saved.",
            409,
        ) from None
    except BadSignature:
        raise RealtimeSessionIdentityError(
            "invalid_realtime_session",
            "The realtime voice session identity is invalid.",
            403,
        ) from None
    if (
        not isinstance(payload, dict)
        or payload.get("contract") != VOICE_SESSION_IDENTITY_CONTRACT
        or payload.get("scope") != "conversation"
        or isinstance(payload.get("user_id"), bool)
        or not isinstance(payload.get("user_id"), int)
        or isinstance(payload.get("conversation_id"), bool)
        or not isinstance(payload.get("conversation_id"), int)
        or not isinstance(payload.get("client_session_id"), str)
    ):
        raise RealtimeSessionIdentityError(
            "invalid_realtime_session",
            "The realtime voice session identity is invalid.",
            403,
        )
    context = payload.get("multimodal")
    # Old signed v1 identities remain valid during rollout. New identities carry
    # the optional, server-authenticated multimodal extension.
    if context is not None:
        try:
            validate_session_context(context, payload["conversation_id"])
        except (TypeError, ValueError):
            raise RealtimeSessionIdentityError(
                "invalid_realtime_session",
                "The realtime voice session identity is invalid.",
                403,
            ) from None
    realtime_context = payload.get("realtime_context")
    if realtime_context is not None:
        try:
            validate_realtime_context_claim(realtime_context)
        except (TypeError, ValueError):
            raise RealtimeSessionIdentityError(
                "invalid_realtime_session",
                "The realtime voice session identity is invalid.",
                403,
            ) from None
    return payload


def _configured(value):
    normalized = str(value or "").strip().lower()
    return bool(normalized and normalized not in {"none", "null", "replace-me", "changeme"})


def realtime_voice_capabilities():
    available = _configured(OPENAI_API_KEY) and bool(REALTIME_MODEL)
    status = "available" if available else "not_configured"
    return {
        "voice_capability_contract": VOICE_CAPABILITY_CONTRACT,
        "realtime_voice_available": available,
        "realtime_voice_full_duplex": available,
        "realtime_voice_status": status,
        "realtime_voice_provider": "openai",
        "realtime_voice_transport": "webrtc",
        "realtime_voice_model": REALTIME_MODEL,
        "realtime_voice_reason": None if available else "openai_realtime_not_configured",
    }


def realtime_voice_for_profile(profile):
    configured_voice = REALTIME_MALE_VOICE if profile == "male" else REALTIME_FEMALE_VOICE
    if configured_voice not in SUPPORTED_REALTIME_VOICES:
        return "cedar" if profile == "male" else "marin"
    return configured_voice


def _safety_identifier(user_id, safety_salt):
    raw = f"{safety_salt}:{int(user_id)}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def create_realtime_client_secret(
    user_id, voice_profile="female", safety_salt="veyro", realtime_context=None
):
    """Mint a short-lived browser credential; never return the standard API key."""
    if not realtime_voice_capabilities()["realtime_voice_available"]:
        raise RealtimeVoiceError(
            "realtime_voice_not_configured",
            "Realtime voice is not configured; Veyro will use its standard voice path.",
            503,
            False,
        )

    voice = realtime_voice_for_profile(voice_profile)
    payload = {
        "expires_after": {"anchor": "created_at", "seconds": 60},
        "session": {
            "type": "realtime",
            "model": REALTIME_MODEL,
            "output_modalities": ["audio"],
            "instructions": render_realtime_instructions(VOICE_INSTRUCTIONS, realtime_context),
            "audio": {
                "input": {
                    "noise_reduction": {"type": "near_field"},
                    "transcription": {"model": REALTIME_TRANSCRIPTION_MODEL},
                    "turn_detection": {
                        "type": "semantic_vad",
                        "eagerness": "high",
                        "create_response": True,
                        "interrupt_response": True,
                    },
                },
                "output": {"voice": voice},
            },
        },
    }
    try:
        response = requests.post(
            REALTIME_CLIENT_SECRET_URL,
            headers={
                "Authorization": f"Bearer {OPENAI_API_KEY}",
                "Content-Type": "application/json",
                "OpenAI-Safety-Identifier": _safety_identifier(user_id, safety_salt),
            },
            json=payload,
            timeout=REALTIME_CREDENTIAL_TIMEOUT_SECONDS,
        )
    except requests.RequestException:
        raise RealtimeVoiceError(
            "realtime_voice_unavailable",
            "Realtime voice is temporarily unavailable; Veyro will use its standard voice path.",
        ) from None

    if not 200 <= response.status_code < 300:
        if response.status_code in {401, 403}:
            raise RealtimeVoiceError(
                "realtime_voice_authentication_failed",
                "Realtime voice is not configured correctly; Veyro will use its standard voice path.",
                503,
                False,
            )
        raise RealtimeVoiceError(
            "realtime_voice_unavailable",
            "Realtime voice is temporarily unavailable; Veyro will use its standard voice path.",
            503,
            response.status_code >= 500 or response.status_code == 429,
        )
    try:
        data = response.json()
    except ValueError:
        data = {}
    secret = data.get("value")
    if not isinstance(secret, str) or not secret.strip():
        raise RealtimeVoiceError(
            "realtime_voice_invalid_credential",
            "Realtime voice is temporarily unavailable; Veyro will use its standard voice path.",
        )
    session = data.get("session") if isinstance(data.get("session"), dict) else {}
    return {
        "client_secret": secret,
        "expires_at": data.get("expires_at"),
        "session_id": session.get("id"),
        "model": REALTIME_MODEL,
        "voice": voice,
        "transport": "webrtc",
    }
