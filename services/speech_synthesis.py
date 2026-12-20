"""Server-only Gemini text-to-speech boundary for Veyro Voice Mode."""

from __future__ import annotations

import base64
import html
import io
import json
import logging
import os
import queue
import re
import threading
import time
import unicodedata
import wave
from dataclasses import dataclass

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()

logger = logging.getLogger("veyro.speech_synthesis")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SPEECH_SYNTHESIS_PRIMARY_MODEL = (
    os.getenv("VEYRO_TTS_PRIMARY_MODEL")
    or os.getenv("VEYRO_TTS_GEMINI_MODEL")
    or "gemini-3.8-flash-tts"
).strip()
SPEECH_SYNTHESIS_FALLBACK_MODEL = (
    os.getenv("VEYRO_TTS_FALLBACK_MODEL") or "gemini-3.8-flash-lite-tts"
).strip()
# Compatibility alias for the existing streaming helper and callers that only
# need the configured default. The browser never receives either setting.
SPEECH_SYNTHESIS_MODEL = SPEECH_SYNTHESIS_PRIMARY_MODEL
SPEECH_SYNTHESIS_FEMALE_VOICE = (
    os.getenv("VEYRO_TTS_FEMALE_VOICE")
    or os.getenv("VEYRO_TTS_GEMINI_VOICE")
    or "Kore"
).strip()
SPEECH_SYNTHESIS_MALE_VOICE = (os.getenv("VEYRO_TTS_MALE_VOICE") or "Charon").strip()
SPEECH_SYNTHESIS_VOICES = {
    "female": SPEECH_SYNTHESIS_FEMALE_VOICE,
    "male": SPEECH_SYNTHESIS_MALE_VOICE,
}
# Compatibility alias for older server-side callers and diagnostics.
SPEECH_SYNTHESIS_VOICE = SPEECH_SYNTHESIS_FEMALE_VOICE
SPEECH_SYNTHESIS_TIMEOUT_SECONDS = 30


def _bounded_float_env(name, default, minimum, maximum):
    try:
        value = float(os.getenv(name, default))
    except (TypeError, ValueError):
        value = float(default)
    return max(float(minimum), min(float(maximum), value))


# The previous 650 ms wall deadline consistently expired around 665 ms before
# the provider could return usable audio. Keep this configurable and below the
# browser's outer deadline so cloud speech gets a fair but bounded first try.
SPEECH_FIRST_CHUNK_TIMEOUT_SECONDS = _bounded_float_env(
    "VEYRO_TTS_FIRST_CHUNK_TIMEOUT_SECONDS", 8.0, 2.0, 12.0,
)
MAX_SPEECH_SYNTHESIS_TEXT_CHARS = 64_000
MAX_SPEECH_SYNTHESIS_REQUEST_BYTES = 512 * 1024
MAX_SPEECH_SYNTHESIS_AUDIO_BYTES = 64 * 1024 * 1024
DEFAULT_PCM_SAMPLE_RATE = 24_000
SPEECH_CHUNK_TARGET_CHARS = 900
SPEECH_CHUNK_MAX_CHARS = 1_200
SPEECH_FIRST_CHUNK_TARGET_CHARS = 220
SPEECH_FIRST_CHUNK_MAX_CHARS = 320
SPEECH_TRANSIENT_RETRIES = 1
SPEAKING_STYLE_CONTRACT = "veyro.speaking-style.v1"


@dataclass(frozen=True)
class SpeechSynthesisError(Exception):
    code: str
    message: str
    status: int = 400
    retryable: bool = False
    retry_after_seconds: int | None = None
    browser_fallback_allowed: bool = False
    fallback_reasons: tuple[str, ...] = ()

    def __str__(self):
        return self.message


@dataclass(frozen=True)
class SpeechSynthesisResult:
    audio_bytes: bytes
    mime_type: str
    prepared_text: str
    model: str
    voice_profile: str = "female"
    elapsed_ms: int = 0
    fallback_reasons: tuple[str, ...] = ()
    provider_ms: int = 0
    wav_wrap_ms: int = 0
    attempt_count: int = 1
    language_hint: str = "auto"
    provider_style_applied: bool = False
    provider_voice: str = ""


@dataclass(frozen=True)
class SpeechSynthesisPlan:
    prepared_text: str
    chunks: tuple[str, ...]


@dataclass(frozen=True)
class SpeakingStyle:
    contract: str = SPEAKING_STYLE_CONTRACT
    pace_hint: str = "conversational"
    expressiveness_hint: str = "adaptive"
    language_hint: str = "auto"
    humming: bool = False
    provider_controls_applied: bool = False

    def as_dict(self):
        return {
            "contract": self.contract,
            "pace_hint": self.pace_hint,
            "expressiveness_hint": self.expressiveness_hint,
            "language_hint": self.language_hint,
            "humming": self.humming,
            "provider_controls_applied": self.provider_controls_applied,
        }


def normalize_speaking_style(value=None):
    """Validate bounded hints before mapping them to Gemini speech metadata."""
    if value is None:
        return SpeakingStyle()
    if not isinstance(value, dict) or set(value) - {
        "contract", "pace_hint", "expressiveness_hint", "language_hint", "humming",
    }:
        raise SpeechSynthesisError(
            "invalid_speaking_style", "The speaking style request is invalid.", 400, False
        )
    contract = value.get("contract", SPEAKING_STYLE_CONTRACT)
    pace = value.get("pace_hint", "conversational")
    expression = value.get("expressiveness_hint", "adaptive")
    language = value.get("language_hint", "auto")
    humming = value.get("humming", False)
    if (
        contract != SPEAKING_STYLE_CONTRACT
        or pace not in {"conversational", "quick", "deliberate"}
        or expression not in {"adaptive", "neutral"}
        or language not in {"auto", "english", "hindi", "hinglish"}
        or humming is not False
    ):
        raise SpeechSynthesisError(
            "invalid_speaking_style", "The speaking style request is invalid.", 400, False
        )
    return SpeakingStyle(
        pace_hint=pace,
        expressiveness_hint=expression,
        language_hint=language,
    )


def detect_speech_language(value):
    """Classify only enough to select a pronunciation style; never rewrite text."""
    text = str(value or "")
    has_devanagari = bool(re.search(r"[\u0900-\u097f]", text))
    has_latin = bool(re.search(r"[A-Za-z]", text))
    if has_devanagari and has_latin:
        return "hinglish"
    if has_devanagari:
        return "hindi"
    return "english"


def provider_speech_input(value, speaking_style=None):
    """Build the documented Gemini 3.8 single-speaker speech_metadata input."""
    text = prepare_speech_text(value)
    style = speaking_style if isinstance(speaking_style, SpeakingStyle) else normalize_speaking_style(speaking_style)
    language = style.language_hint if style.language_hint != "auto" else detect_speech_language(text)
    pace = {
        "quick": "brisk but clear",
        "deliberate": "calm and deliberate",
        "conversational": "natural conversational",
    }[style.pace_hint]
    language_direction = {
        "english": "English with smooth sentence rhythm and clear technical terms",
        "hindi": "Hindi with clear Devanagari pronunciation and connected phrasing",
        "hinglish": "Hinglish with smooth Hindi-English code-switching while preserving English technical terms",
    }[language]
    expression = "warm, adaptive expression" if style.expressiveness_hint == "adaptive" else "neutral expression"
    provider_style = f"{pace} {language_direction}; {expression}; brief, natural punctuation pauses"
    return ([{
        "type": "user_input",
        "content": [{
            "type": "text",
            "text": text,
            "annotations": [{
                "type": "speech_metadata",
                "style": provider_style,
            }],
        }],
    }], language)


def _configured(value):
    text = str(value or "").strip()
    return bool(text and text.lower() not in {"none", "null", "replace-me", "changeme"})


def normalize_voice_profile(value):
    profile = str(value or "").strip().lower()
    if profile not in SPEECH_SYNTHESIS_VOICES:
        raise SpeechSynthesisError(
            "invalid_voice_profile", "Voice must be Female or Male.", 400, False
        )
    return profile


def provider_voice_for_profile(value):
    profile = normalize_voice_profile(value)
    voice = SPEECH_SYNTHESIS_VOICES[profile]
    if not _configured(voice):
        raise SpeechSynthesisError(
            "speech_synthesis_configuration_error",
            "Veyro Voice playback is not available with the current provider configuration.",
            503,
            False,
        )
    return voice


def prepare_speech_text(value):
    """Remove presentation syntax without translating or changing prose meaning."""
    if not isinstance(value, str) or not value.strip():
        raise SpeechSynthesisError(
            "empty_speech_text", "There is no assistant response to speak.", 400, False
        )
    if len(value) > MAX_SPEECH_SYNTHESIS_TEXT_CHARS:
        raise SpeechSynthesisError(
            "speech_text_too_long",
            "This response is too long for Voice Mode playback.",
            413,
            False,
        )

    # NFC keeps Devanagari matras and mixed-script technical terms intact. It
    # does not transliterate or otherwise change the answer's language.
    text = unicodedata.normalize("NFC", html.unescape(value))
    # Preserve paragraph intent as a spoken sentence boundary before final
    # whitespace normalization. No provider-specific pause markup is emitted.
    text = re.sub(r"(?<![.!?।！？])\s*\n\s*\n+", ". ", text)
    text = re.sub(r"\s*\n\s*\n+", " ", text)
    text = re.sub(
        r"```[\s\S]*?```",
        " A code example is included in the visible response. ",
        text,
    )
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r" \1 ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"https?://\S+|www\.\S+", " link ", text, flags=re.IGNORECASE)
    text = re.sub(r"^\s{0,3}#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)", "", text, flags=re.MULTILINE)
    text = re.sub(r"\[(?:\d+|source|citation)\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"[`*_~>|]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        raise SpeechSynthesisError(
            "empty_speech_text", "There is no assistant response to speak.", 400, False
        )
    return text


def _split_oversized_speech_unit(unit, max_chars):
    clauses = [part.strip() for part in re.split(r"(?<=[,;:—–])\s+", unit) if part.strip()]
    if len(clauses) > 1:
        clause_chunks = []
        current_clause = ""
        for clause in clauses:
            candidate = f"{current_clause} {clause}".strip()
            if current_clause and len(candidate) > max_chars:
                clause_chunks.extend(
                    [current_clause] if len(current_clause) <= max_chars
                    else _split_oversized_speech_unit(current_clause, max_chars)
                )
                current_clause = clause
            else:
                current_clause = candidate
        if current_clause:
            clause_chunks.extend(
                [current_clause] if len(current_clause) <= max_chars
                else _split_oversized_speech_unit(current_clause, max_chars)
            )
        return clause_chunks
    words = unit.split()
    chunks = []
    current = ""
    for word in words:
        if len(word) > max_chars:
            # Never split a word or phonetic unit merely to satisfy a soft TTS
            # target. An exceptional long token remains one provider unit.
            if current:
                chunks.append(current)
                current = ""
            chunks.append(word)
            continue
        candidate = f"{current} {word}".strip()
        if current and len(candidate) > max_chars:
            chunks.append(current)
            current = word
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def split_speech_text(value, target_chars=SPEECH_CHUNK_TARGET_CHARS):
    """Make a short natural lead chunk, then longer ordered playback chunks."""
    prepared = prepare_speech_text(value)
    safe_target = max(80, min(int(target_chars), SPEECH_CHUNK_MAX_CHARS))
    sentence_units = re.split(r"(?<=[.!?।！？])\s+", prepared)
    units = []
    for sentence in sentence_units:
        sentence = sentence.strip()
        if not sentence:
            continue
        unit_limit = SPEECH_FIRST_CHUNK_MAX_CHARS if not units else SPEECH_CHUNK_MAX_CHARS
        if len(sentence) <= unit_limit:
            units.append(sentence)
        else:
            units.extend(_split_oversized_speech_unit(sentence, unit_limit))

    chunks = []
    current = ""
    for unit in units:
        candidate = f"{current} {unit}".strip()
        chunk_target = min(SPEECH_FIRST_CHUNK_TARGET_CHARS, safe_target) if not chunks else safe_target
        if current and len(candidate) > chunk_target:
            chunks.append(current)
            current = unit
        else:
            current = candidate
    if current:
        chunks.append(current)
    if not chunks or " ".join(chunks) != prepared:
        raise SpeechSynthesisError(
            "invalid_speech_plan",
            "Veyro could not prepare this response for speech.",
            500,
            False,
        )
    return SpeechSynthesisPlan(prepared_text=prepared, chunks=tuple(chunks))


def validate_speech_stream(plan, start_chunk=0):
    if not isinstance(plan, SpeechSynthesisPlan):
        raise TypeError("plan must be a SpeechSynthesisPlan")
    try:
        safe_start = int(start_chunk)
    except (TypeError, ValueError):
        safe_start = -1
    if safe_start < 0 or safe_start >= len(plan.chunks):
        raise SpeechSynthesisError(
            "invalid_speech_chunk",
            "The requested speech position is invalid.",
            400,
            False,
        )
    return safe_start


def pcm_to_wav(pcm_bytes, sample_rate=DEFAULT_PCM_SAMPLE_RATE, channels=1):
    if not isinstance(pcm_bytes, (bytes, bytearray)) or not pcm_bytes:
        raise SpeechSynthesisError(
            "invalid_speech_audio",
            "Veyro received invalid speech audio. Please try again.",
            502,
            True,
        )
    safe_rate = int(sample_rate or DEFAULT_PCM_SAMPLE_RATE)
    safe_channels = int(channels or 1)
    if len(pcm_bytes) % (2 * safe_channels) != 0:
        raise SpeechSynthesisError(
            "invalid_speech_audio",
            "Veyro received invalid speech audio. Please try again.",
            502,
            True,
        )
    if safe_rate < 8_000 or safe_rate > 96_000 or safe_channels not in {1, 2}:
        raise SpeechSynthesisError(
            "invalid_speech_audio",
            "Veyro received an unsupported speech audio format. Please try again.",
            502,
            True,
        )
    output = io.BytesIO()
    with wave.open(output, "wb") as wav_file:
        wav_file.setnchannels(safe_channels)
        wav_file.setsampwidth(2)
        wav_file.setframerate(safe_rate)
        wav_file.writeframes(bytes(pcm_bytes))
    return output.getvalue()


def _audio_field(audio, name, default=None):
    if isinstance(audio, dict):
        return audio.get(name, default)
    return getattr(audio, name, default)


def _decode_audio_data(data):
    if isinstance(data, bytes):
        return data
    if not isinstance(data, str) or not data.strip():
        return b""
    try:
        return base64.b64decode(data, validate=True)
    except (ValueError, TypeError):
        return b""


def _browser_audio_result(interaction):
    audio = _audio_field(interaction, "output_audio")
    audio_bytes = _decode_audio_data(_audio_field(audio, "data"))
    if not audio_bytes or len(audio_bytes) > MAX_SPEECH_SYNTHESIS_AUDIO_BYTES:
        raise SpeechSynthesisError(
            "invalid_speech_audio",
            "Veyro did not receive playable speech audio. Please try again.",
            502,
            True,
        )
    mime_type = str(_audio_field(audio, "mime_type", "") or "").lower()
    if mime_type == "audio/wav" and audio_bytes[:4] == b"RIFF" and audio_bytes[8:12] == b"WAVE":
        return audio_bytes, "audio/wav"
    if mime_type in {"audio/mp3", "audio/mpeg", "audio/ogg", "audio/aac", "audio/m4a"}:
        return audio_bytes, mime_type
    return (
        pcm_to_wav(
            audio_bytes,
            _audio_field(audio, "sample_rate", DEFAULT_PCM_SAMPLE_RATE),
            _audio_field(audio, "channels", 1),
        ),
        "audio/wav",
    )


def _provider_status(error):
    status = getattr(error, "status_code", None)
    try:
        return int(status) if status is not None else None
    except (TypeError, ValueError):
        return None


def _provider_error(error):
    status = _provider_status(error)
    retryable = status == 429 or (status is not None and status >= 500)
    if status is None and isinstance(error, (TimeoutError, ConnectionError)):
        retryable = True
    if status == 429:
        message = str(error or "")
        retry_match = re.search(r"retry in\s+([\d.]+)s", message, flags=re.IGNORECASE)
        retry_after = None
        if retry_match:
            retry_after = max(1, min(60, int(float(retry_match.group(1)) + 0.999)))
        return SpeechSynthesisError(
            "speech_synthesis_busy",
            "Veyro Voice is temporarily at provider capacity. Please retry shortly.",
            429,
            True,
            retry_after,
        )
    if status == 404:
        return SpeechSynthesisError(
            "speech_synthesis_model_unavailable",
            "The configured neural speech model is unavailable.",
            503,
            False,
        )
    if status in {400, 401, 403}:
        return SpeechSynthesisError(
            "speech_synthesis_configuration_error",
            "Veyro Voice playback is not available with the current provider configuration.",
            503,
            False,
        )
    if status is None and isinstance(error, TimeoutError):
        return SpeechSynthesisError(
            "speech_synthesis_timeout",
            "Veyro Voice timed out while contacting the speech provider.",
            504,
            True,
        )
    if status is None and isinstance(error, ConnectionError):
        return SpeechSynthesisError(
            "speech_synthesis_network_error",
            "Veyro Voice could not reach the speech provider.",
            503,
            True,
        )
    return SpeechSynthesisError(
        "speech_synthesis_unavailable",
        "Veyro Voice playback is temporarily unavailable.",
        503,
        retryable or status is None,
    )


def _stream_audio_delta(event):
    if getattr(event, "event_type", None) != "step.delta":
        return b""
    delta = getattr(event, "delta", None)
    if getattr(delta, "type", None) != "audio":
        return b""
    return _decode_audio_data(getattr(delta, "data", None))


def _stream_event_failure(event):
    if getattr(event, "event_type", None) != "error":
        return None
    provider_error = getattr(event, "error", None)
    code = str(getattr(provider_error, "code", "") or "").strip().lower()
    message = str(getattr(provider_error, "message", "") or "")
    if code in {"quota_exceeded", "rate_limit_exceeded", "resource_exhausted"}:
        retry_match = re.search(r"retry in\s+([\d.]+)s", message, flags=re.IGNORECASE)
        retry_after = None
        if retry_match:
            retry_after = max(1, min(60, int(float(retry_match.group(1)) + 0.999)))
        return SpeechSynthesisError(
            "speech_synthesis_busy",
            "Veyro Voice is temporarily at provider capacity. Please retry shortly.",
            429,
            True,
            retry_after,
        )
    if code in {"invalid_api_key", "permission_denied", "unauthenticated", "invalid_request"}:
        return SpeechSynthesisError(
            "speech_synthesis_configuration_error",
            "Veyro Voice playback is not available with the current provider configuration.",
            503,
            False,
        )
    return SpeechSynthesisError(
        "speech_synthesis_unavailable",
        "Veyro Voice playback is temporarily unavailable.",
        503,
        True,
    )


def stream_speech_events(plan, start_chunk=0):
    """Yield ordered NDJSON-ready PCM events from Gemini's real TTS stream."""
    safe_start = validate_speech_stream(plan, start_chunk)
    if not _configured(GEMINI_API_KEY):
        raise SpeechSynthesisError(
            "speech_synthesis_not_configured",
            "Veyro Voice playback is not configured.",
            503,
            False,
        )

    client = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(api_version="v1beta"),
    )
    started_at = time.perf_counter()
    total_audio_bytes = 0
    yield {
        "type": "meta",
        "chunk_count": len(plan.chunks),
        "start_chunk": safe_start,
        "sample_rate": DEFAULT_PCM_SAMPLE_RATE,
        "channels": 1,
        "sample_width": 2,
    }
    for chunk_index in range(safe_start, len(plan.chunks)):
        chunk_text = plan.chunks[chunk_index]
        attempt = 0
        emitted_for_chunk = False
        yield {"type": "chunk_start", "chunk": chunk_index}
        while True:
            try:
                provider_input, _language = provider_speech_input(chunk_text)
                provider_stream = client.interactions.create(
                    model=SPEECH_SYNTHESIS_MODEL,
                    input=provider_input,
                    response_format={"type": "audio"},
                    generation_config={
                        "speech_config": [{"voice": SPEECH_SYNTHESIS_VOICE}],
                    },
                    stream=True,
                    timeout=SPEECH_SYNTHESIS_TIMEOUT_SECONDS,
                )
                for event in provider_stream:
                    event_failure = _stream_event_failure(event)
                    if event_failure:
                        raise event_failure
                    audio_bytes = _stream_audio_delta(event)
                    if not audio_bytes:
                        continue
                    emitted_for_chunk = True
                    total_audio_bytes += len(audio_bytes)
                    if total_audio_bytes > MAX_SPEECH_SYNTHESIS_AUDIO_BYTES:
                        raise SpeechSynthesisError(
                            "speech_audio_too_large",
                            "This response is too long for Voice Mode playback.",
                            413,
                            False,
                        )
                    yield {
                        "type": "audio",
                        "chunk": chunk_index,
                        "data": base64.b64encode(audio_bytes).decode("ascii"),
                        "server_elapsed_ms": round((time.perf_counter() - started_at) * 1000),
                    }
                if not emitted_for_chunk:
                    raise SpeechSynthesisError(
                        "invalid_speech_audio",
                        "Veyro did not receive playable speech audio. Please try again.",
                        502,
                        True,
                    )
                yield {"type": "chunk_end", "chunk": chunk_index}
                break
            except Exception as error:
                failure = error if isinstance(error, SpeechSynthesisError) else _provider_error(error)
                provider_status = _provider_status(error)
                logger.warning(
                    "speech_synthesis_stream_failure error_type=%s provider_status=%s "
                    "failure_code=%s retry_after=%s model=%s chunk=%s attempt=%s emitted=%s",
                    type(error).__name__,
                    provider_status,
                    failure.code,
                    failure.retry_after_seconds,
                    SPEECH_SYNTHESIS_MODEL,
                    chunk_index,
                    attempt + 1,
                    emitted_for_chunk,
                )
                if (
                    failure.retryable
                    and not emitted_for_chunk
                    and failure.code != "speech_synthesis_busy"
                    and attempt < SPEECH_TRANSIENT_RETRIES
                ):
                    attempt += 1
                    yield {"type": "retry", "chunk": chunk_index, "attempt": attempt + 1}
                    continue
                yield {
                    "type": "error",
                    "chunk": chunk_index,
                    "error": failure.message,
                    "error_code": failure.code,
                    "retryable": failure.retryable,
                    "safe_to_retry": not emitted_for_chunk,
                    "retry_after": failure.retry_after_seconds,
                }
                return
    yield {
        "type": "done",
        "chunk_count": len(plan.chunks),
        "audio_bytes": total_audio_bytes,
        "server_elapsed_ms": round((time.perf_counter() - started_at) * 1000),
    }


def speech_event_ndjson(events):
    for event in events:
        yield (json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def synthesize_speech(
    value, model=None, voice_profile="female",
    timeout_seconds=SPEECH_SYNTHESIS_TIMEOUT_SECONDS,
    speaking_style=None,
):
    """Generate one bounded, browser-playable rendering of assistant text."""
    prepared_text = prepare_speech_text(value)
    if not _configured(GEMINI_API_KEY):
        raise SpeechSynthesisError(
            "speech_synthesis_not_configured",
            "Veyro Voice playback is not configured.",
            503,
            False,
        )
    selected_model = str(model or SPEECH_SYNTHESIS_PRIMARY_MODEL).strip()
    selected_profile = normalize_voice_profile(voice_profile)
    selected_voice = provider_voice_for_profile(selected_profile)
    provider_input, detected_language = provider_speech_input(prepared_text, speaking_style)
    if not selected_model:
        raise SpeechSynthesisError(
            "speech_synthesis_configuration_error",
            "Veyro Voice playback is not available with the current provider configuration.",
            503,
            False,
        )
    started_at = time.perf_counter()
    try:
        provider_started_at = time.perf_counter()
        provider_result = queue.Queue(maxsize=1)

        def request_audio():
            try:
                client = genai.Client(
                    api_key=GEMINI_API_KEY,
                    http_options=types.HttpOptions(
                        api_version="v1beta",
                        retry_options=types.HttpRetryOptions(attempts=1),
                    ),
                )
                interaction = client.interactions.create(
                    model=selected_model,
                    input=provider_input,
                    # Gemini selects its supported PCM audio MIME. Supplying
                    # audio/l16 explicitly is rejected by current Flash TTS.
                    response_format={"type": "audio"},
                    generation_config={
                        "speech_config": [{"voice": selected_voice}],
                    },
                    timeout=timeout_seconds,
                )
                provider_result.put((interaction, None))
            except Exception as error:
                provider_result.put((None, error))

        # The SDK timeout is transport-scoped, not an interaction-level wall
        # clock. A daemon worker lets the request return a safe device-speech
        # fallback even if the SDK remains blocked while polling an interaction.
        threading.Thread(target=request_audio, daemon=True).start()
        try:
            interaction, provider_error = provider_result.get(
                timeout=max(0.01, float(timeout_seconds))
            )
        except queue.Empty:
            raise SpeechSynthesisError(
                "speech_synthesis_timeout",
                "Veyro Voice timed out while contacting the speech provider.",
                504,
                True,
            ) from None
        if provider_error is not None:
            raise provider_error
        provider_ms = round((time.perf_counter() - provider_started_at) * 1000)
        wav_started_at = time.perf_counter()
        audio_bytes, mime_type = _browser_audio_result(interaction)
        wav_wrap_ms = round((time.perf_counter() - wav_started_at) * 1000)
    except SpeechSynthesisError:
        raise
    except Exception as error:
        failure = _provider_error(error)
        logger.warning(
            "speech_synthesis_provider_failure error_type=%s provider_status=%s model=%s",
            type(error).__name__,
            _provider_status(error),
            selected_model,
        )
        raise failure from None
    return SpeechSynthesisResult(
        audio_bytes=audio_bytes,
        mime_type=mime_type,
        prepared_text=prepared_text,
        model=selected_model,
        voice_profile=selected_profile,
        elapsed_ms=round((time.perf_counter() - started_at) * 1000),
        provider_ms=provider_ms,
        wav_wrap_ms=wav_wrap_ms,
        language_hint=detected_language,
        provider_style_applied=True,
        provider_voice=selected_voice,
    )


def _fallback_reason(provider, failure):
    prefix = provider if provider in {"primary", "secondary", "locked"} else "provider"
    if failure.code == "speech_synthesis_busy" or failure.status == 429:
        suffix = "429"
    elif failure.code == "speech_synthesis_timeout":
        suffix = "timeout"
    elif failure.code == "invalid_speech_audio":
        suffix = "invalid_audio"
    elif failure.code in {
        "speech_synthesis_not_configured",
        "speech_synthesis_configuration_error",
        "speech_synthesis_model_unavailable",
    }:
        suffix = "configuration"
    else:
        suffix = "unavailable"
    return f"{prefix}_{suffix}"


def _eligible_for_gemini_fallback(failure):
    return failure.retryable or failure.code in {
        "invalid_speech_audio",
        "speech_synthesis_timeout",
        "speech_synthesis_network_error",
    }


def synthesize_speech_chunk(
    plan, chunk_index=0, voice_profile="female", preferred_model=None,
    speaking_style=None,
):
    """Try the two ordered Gemini engines once for one semantic speech chunk."""
    safe_index = validate_speech_stream(plan, chunk_index)
    selected_profile = normalize_voice_profile(voice_profile)
    started_at = time.perf_counter()
    failures = []
    configured_models = tuple(dict.fromkeys(
        model for model in (
            SPEECH_SYNTHESIS_PRIMARY_MODEL,
            SPEECH_SYNTHESIS_FALLBACK_MODEL,
        ) if _configured(model)
    ))
    selected_preference = str(preferred_model or "").strip() or None
    if selected_preference is not None and selected_preference not in configured_models:
        raise SpeechSynthesisError(
            "invalid_speech_engine",
            "The requested speech engine is unavailable.",
            400,
            False,
        )
    if selected_preference is not None:
        # Once a response has started, keep its neural model and voice stable.
        # A failure falls through to the authorized browser/text-only policy
        # instead of changing timbre midway through the same answer.
        providers = [("locked", selected_preference)]
    else:
        providers = [("primary", SPEECH_SYNTHESIS_PRIMARY_MODEL)]
        if (
            _configured(SPEECH_SYNTHESIS_FALLBACK_MODEL)
            and SPEECH_SYNTHESIS_FALLBACK_MODEL != SPEECH_SYNTHESIS_PRIMARY_MODEL
        ):
            providers.append(("secondary", SPEECH_SYNTHESIS_FALLBACK_MODEL))
    first_chunk_deadline = (
        started_at + SPEECH_FIRST_CHUNK_TIMEOUT_SECONDS
        if safe_index == 0 and selected_preference is None else None
    )
    for provider, model in providers:
        try:
            provider_started_at = time.perf_counter()
            provider_timeout = SPEECH_SYNTHESIS_TIMEOUT_SECONDS
            if safe_index == 0:
                provider_timeout = SPEECH_FIRST_CHUNK_TIMEOUT_SECONDS
                if provider != "primary" and first_chunk_deadline is not None:
                    provider_timeout = first_chunk_deadline - time.perf_counter()
                    if provider_timeout <= 0.1:
                        break
            synthesis_options = {
                "model": model,
                "voice_profile": selected_profile,
                "timeout_seconds": provider_timeout,
            }
            if speaking_style is not None:
                synthesis_options["speaking_style"] = speaking_style
            result = synthesize_speech(plan.chunks[safe_index], **synthesis_options)
            provider_elapsed_ms = round((time.perf_counter() - provider_started_at) * 1000)
            logger.info(
                "speech_synthesis_provider_result provider=%s status=success model=%s "
                "voice_profile=%s chunk=%s elapsed_ms=%s",
                provider, model, selected_profile, safe_index, provider_elapsed_ms,
            )
            total_elapsed_ms = round((time.perf_counter() - started_at) * 1000)
            return SpeechSynthesisResult(
                audio_bytes=result.audio_bytes,
                mime_type=result.mime_type,
                prepared_text=plan.prepared_text,
                model=result.model,
                voice_profile=selected_profile,
                elapsed_ms=total_elapsed_ms,
                provider_ms=max(0, total_elapsed_ms - result.wav_wrap_ms),
                wav_wrap_ms=result.wav_wrap_ms,
                fallback_reasons=tuple(reason for _failure, reason in failures),
                attempt_count=len(failures) + 1,
                language_hint=result.language_hint,
                provider_style_applied=result.provider_style_applied,
                provider_voice=result.provider_voice,
            )
        except SpeechSynthesisError as failure:
            reason = _fallback_reason(provider, failure)
            failures.append((failure, reason))
            logger.warning(
                "speech_synthesis_provider_fallback provider=%s failure_reason=%s "
                "failure_code=%s status=%s retryable=%s retry_after=%s model=%s chunk=%s elapsed_ms=%s",
                provider,
                reason,
                failure.code,
                failure.status,
                failure.retryable,
                failure.retry_after_seconds,
                model,
                safe_index,
                round((time.perf_counter() - provider_started_at) * 1000),
            )
            if provider == "primary" and not _eligible_for_gemini_fallback(failure):
                break
    last_failure = failures[-1][0]
    retry_after = next(
        (failure.retry_after_seconds for failure, _reason in failures if failure.retry_after_seconds),
        None,
    )
    raise SpeechSynthesisError(
        "speech_synthesis_fallback_exhausted",
        "Cloud voice is temporarily unavailable. Veyro will try device speech.",
        503,
        any(failure.retryable for failure, _reason in failures),
        retry_after or last_failure.retry_after_seconds,
        True,
        tuple(reason for _failure, reason in failures),
    )
