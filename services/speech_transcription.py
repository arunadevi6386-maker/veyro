"""Authoritative multilingual speech-to-text provider boundary.

Veyro records one user-invoked utterance in the browser and sends the audio to
Gemini's dedicated transcription model.  Language hints stay empty on purpose:
the model owns automatic language detection and intra-sentence code-switching.
"""

from __future__ import annotations

import base64
import logging
import os
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import requests
from dotenv import load_dotenv


load_dotenv()

logger = logging.getLogger("veyro.speech_transcription")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SPEECH_TRANSCRIPTION_MODEL = (
    os.getenv("VEYRO_STT_GEMINI_MODEL") or "gemini-3.5-transcribe"
).strip()
SPEECH_LIVE_TRANSCRIPTION_MODEL = (
    os.getenv("VEYRO_STT_GEMINI_LIVE_MODEL") or "gemini-3.5-transcribe-live"
).strip()
SPEECH_TRANSCRIPTION_TIMEOUT_SECONDS = 24
SPEECH_TRANSCRIPTION_MAX_ATTEMPTS = 2
SPEECH_TRANSCRIPTION_TURN_BUDGET_SECONDS = 24
SPEECH_LIVE_TOKEN_TIMEOUT_SECONDS = 12
MAX_SPEECH_AUDIO_BYTES = 8 * 1024 * 1024
SPEECH_LIVE_WEBSOCKET_URL = (
    "wss://generativelanguage.googleapis.com/ws/"
    "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContentConstrained"
)

# A deliberately small bias list protects Veyro's common product/code terms
# without attempting to replace the recognizer with a hand-built vocabulary.
SPEECH_TECHNICAL_VOCABULARY = (
    "Veyro",
    "GitHub",
    "Python",
    "JavaScript",
    "API",
    "Railway",
    "VisualViewport",
    "CSS",
    "HTML",
    "Fast",
    "Normal",
    "Smart",
    "Vision",
    "Mic",
)

_PROVIDER_AUDIO_MIMES = frozenset({
    "audio/wav",
    "audio/mp3",
    "audio/aiff",
    "audio/aac",
    "audio/ogg",
    "audio/flac",
    "audio/mpeg",
    "audio/m4a",
    "audio/l16",
    "audio/opus",
    "audio/alaw",
    "audio/mulaw",
    "audio/webm",
})
_AUDIO_MIME_ALIASES = {
    "audio/x-wav": "audio/wav",
    "audio/x-m4a": "audio/m4a",
    # Safari records an M4A-compatible MPEG-4 audio container under this MIME.
    "audio/mp4": "audio/m4a",
}


@dataclass(frozen=True)
class SpeechTranscriptionError(Exception):
    code: str
    message: str
    status: int = 400
    retryable: bool = False

    def __str__(self):
        return self.message


def _configured(value):
    text = str(value or "").strip()
    return bool(text and text.lower() not in {"none", "null", "replace-me", "changeme"})


def normalize_speech_audio_mime(mime_type):
    normalized = str(mime_type or "").split(";", 1)[0].strip().lower()
    normalized = _AUDIO_MIME_ALIASES.get(normalized, normalized)
    if normalized not in _PROVIDER_AUDIO_MIMES:
        raise SpeechTranscriptionError(
            "unsupported_audio_format",
            "This browser's recording format is not supported for transcription.",
            415,
        )
    return normalized


def speech_transcription_capabilities():
    from services.realtime_voice import realtime_voice_capabilities

    available = _configured(GEMINI_API_KEY)
    capabilities = {
        "live_transcription_available": available,
        "live_transcription_interim": available,
        "live_transcription_provider": "gemini",
        "live_transcription_transport": "websocket",
        "available": available,
        "engine": "gemini_multilingual_transcription",
        "language_mode": "auto",
        "code_switching": True,
        "model": SPEECH_TRANSCRIPTION_MODEL,
        "live_available": available,
        "live_interim": available,
        "live_model": SPEECH_LIVE_TRANSCRIPTION_MODEL,
        "live_transport": "websocket",
    }
    capabilities.update(realtime_voice_capabilities())
    return capabilities


def create_speech_live_token():
    """Mint one short-lived browser credential without exposing the API key."""
    if not _configured(GEMINI_API_KEY):
        raise SpeechTranscriptionError(
            "speech_provider_not_configured",
            "Live multilingual speech transcription is not configured.",
            503,
            False,
        )
    now = datetime.now(timezone.utc)
    payload = {
        "uses": 1,
        "expireTime": (now + timedelta(minutes=20)).isoformat().replace("+00:00", "Z"),
        "newSessionExpireTime": (
            now + timedelta(minutes=2)
        ).isoformat().replace("+00:00", "Z"),
    }
    try:
        response = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/auth_tokens",
            headers={
                "x-goog-api-key": GEMINI_API_KEY,
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=SPEECH_LIVE_TOKEN_TIMEOUT_SECONDS,
        )
    except requests.RequestException:
        raise SpeechTranscriptionError(
            "speech_live_unavailable",
            "Live speech transcription is temporarily unavailable.",
            503,
            True,
        ) from None
    if not 200 <= response.status_code < 300:
        provider_code, provider_type, provider_message = _provider_error_details(response)
        logger.warning(
            "speech_live_token_provider_error provider_status=%s provider_code=%s "
            "provider_type=%s provider_message=%r",
            response.status_code,
            provider_code,
            provider_type,
            provider_message,
        )
        raise SpeechTranscriptionError(
            "speech_live_unavailable",
            "Live speech transcription is temporarily unavailable.",
            503,
            response.status_code == 429 or response.status_code >= 500,
        )
    try:
        token = response.json().get("name")
    except (AttributeError, TypeError, ValueError):
        token = None
    if not isinstance(token, str) or not token.startswith("auth_tokens/"):
        logger.warning("speech_live_token_missing provider_status=%s", response.status_code)
        raise SpeechTranscriptionError(
            "speech_live_unavailable",
            "Live speech transcription is temporarily unavailable.",
            503,
            True,
        )
    return {
        "token": token,
        "model": SPEECH_LIVE_TRANSCRIPTION_MODEL,
        "websocket_url": SPEECH_LIVE_WEBSOCKET_URL,
        "language_mode": "auto",
    }


def build_gemini_transcription_payload(audio_bytes, mime_type):
    if not isinstance(audio_bytes, (bytes, bytearray)) or not audio_bytes:
        raise SpeechTranscriptionError(
            "empty_audio", "No speech audio was recorded. Please try again."
        )
    if len(audio_bytes) > MAX_SPEECH_AUDIO_BYTES:
        raise SpeechTranscriptionError(
            "audio_too_large",
            "The recording is too long. Please record a shorter message.",
            413,
        )
    provider_mime = normalize_speech_audio_mime(mime_type)
    return {
        "model": SPEECH_TRANSCRIPTION_MODEL,
        "input": [{
            "type": "audio",
            "data": base64.b64encode(audio_bytes).decode("ascii"),
            "mime_type": provider_mime,
        }],
        "generation_config": {
            "transcription_config": {
                # Empty means automatic language detection, including dynamic
                # language switches within one utterance.
                "language_codes": [],
                "mode": {"type": "verbatim"},
                "custom_vocabulary": list(SPEECH_TECHNICAL_VOCABULARY),
            },
        },
    }


def _provider_error_details(response):
    try:
        payload = response.json()
    except (AttributeError, TypeError, ValueError):
        payload = {}
    provider_error = payload.get("error") if isinstance(payload, dict) else None
    if not isinstance(provider_error, dict):
        return None, None, None
    code = provider_error.get("code")
    error_type = provider_error.get("status") or provider_error.get("type")
    message = " ".join(str(provider_error.get("message") or "").split())[:300]
    if _configured(GEMINI_API_KEY) and GEMINI_API_KEY in message:
        message = message.replace(GEMINI_API_KEY, "[redacted]")
    return code, error_type, message or None


def _provider_error(response, mime_type, audio_byte_length):
    status = int(getattr(response, "status_code", 0) or 0)
    provider_code, provider_type, provider_message = _provider_error_details(response)
    logger.warning(
        "speech_transcription_provider_error provider_status=%s provider_code=%s "
        "provider_type=%s provider_message=%r mime_type=%s audio_bytes=%s",
        status,
        provider_code,
        provider_type,
        provider_message,
        mime_type,
        audio_byte_length,
    )
    if status in {401, 403}:
        return SpeechTranscriptionError(
            "speech_provider_not_configured",
            "Multilingual speech transcription is not configured correctly.",
            503,
            False,
        )
    if status in {400, 415, 422}:
        return SpeechTranscriptionError(
            "transcription_provider_error",
            "The recording could not be transcribed. Please try again.",
            422,
        )
    if status == 429:
        return SpeechTranscriptionError(
            "speech_provider_busy",
            "Speech transcription is busy. Please wait a moment and try again.",
            503,
            True,
        )
    return SpeechTranscriptionError(
        "speech_provider_unavailable",
        "Multilingual speech transcription is temporarily unavailable.",
        503,
        True,
    )


def extract_gemini_transcript(payload):
    """Extract text from either an SDK-shaped or raw REST Interaction."""
    if not isinstance(payload, dict):
        return None
    output_text = payload.get("output_text")
    if isinstance(output_text, str) and output_text.strip():
        return output_text.strip()

    text_parts = []
    steps = payload.get("steps")
    if not isinstance(steps, list):
        return None
    for step in steps:
        if not isinstance(step, dict) or step.get("type") != "model_output":
            continue
        content_items = step.get("content")
        if not isinstance(content_items, list):
            continue
        for content in content_items:
            if not isinstance(content, dict) or content.get("type") != "text":
                continue
            text = content.get("text")
            if isinstance(text, str) and text.strip():
                text_parts.append(text.strip())
    return "\n".join(text_parts) or None


def transcribe_speech(audio_bytes, mime_type):
    """Return faithful transcript text without translating or sending it."""
    if not _configured(GEMINI_API_KEY):
        raise SpeechTranscriptionError(
            "speech_provider_not_configured",
            "Multilingual speech transcription is not configured.",
            503,
            False,
        )
    payload = build_gemini_transcription_payload(audio_bytes, mime_type)
    started_at = time.monotonic()
    response = None
    last_transport_failure = False
    for attempt in range(SPEECH_TRANSCRIPTION_MAX_ATTEMPTS):
        remaining = SPEECH_TRANSCRIPTION_TURN_BUDGET_SECONDS - (time.monotonic() - started_at)
        if remaining <= 0:
            break
        try:
            response = requests.post(
                "https://generativelanguage.googleapis.com/v1beta/interactions",
                headers={
                    "x-goog-api-key": GEMINI_API_KEY,
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=min(SPEECH_TRANSCRIPTION_TIMEOUT_SECONDS, max(0.1, remaining)),
            )
            last_transport_failure = False
        except requests.RequestException:
            response = None
            last_transport_failure = True
            if attempt + 1 < SPEECH_TRANSCRIPTION_MAX_ATTEMPTS:
                continue
            break
        if 200 <= response.status_code < 300:
            break
        failure = _provider_error(response, payload["input"][0]["mime_type"], len(audio_bytes))
        # Retry one fast transient 5xx only. Authentication, validation, and
        # rate-limit responses are never repeated against the same domain.
        if (
            failure.retryable
            and int(getattr(response, "status_code", 0) or 0) >= 500
            and attempt + 1 < SPEECH_TRANSCRIPTION_MAX_ATTEMPTS
        ):
            continue
        raise failure
    if response is None or last_transport_failure:
        raise SpeechTranscriptionError(
            "speech_provider_unavailable",
            "Multilingual speech transcription is temporarily unavailable.",
            503,
            True,
        ) from None
    if not 200 <= response.status_code < 300:
        raise _provider_error(response, payload["input"][0]["mime_type"], len(audio_bytes))
    try:
        response_payload = response.json()
    except (AttributeError, TypeError, ValueError):
        response_payload = None
    transcript = extract_gemini_transcript(response_payload)
    if not isinstance(transcript, str) or not transcript.strip():
        interaction_status = (
            response_payload.get("status") if isinstance(response_payload, dict) else None
        )
        logger.warning(
            "speech_transcription_empty_output provider_status=%s interaction_status=%s "
            "mime_type=%s audio_bytes=%s",
            response.status_code,
            interaction_status,
            payload["input"][0]["mime_type"],
            len(audio_bytes),
        )
        raise SpeechTranscriptionError(
            "empty_transcript",
            "No speech was recognized. Please try again.",
            422,
        )
    return transcript.strip()
