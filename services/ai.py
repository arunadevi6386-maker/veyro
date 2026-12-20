"""
Day 3: AI provider abstraction / router.

Application routes call complete_text / complete_vision only. Provider SDKs,
payload adapters, model selection, fallback, and final-output enforcement stay
behind this boundary so /ask does not change when environment configuration
selects a different supported model or provider.
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import time
from dataclasses import dataclass

import requests
from dotenv import load_dotenv
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI, RateLimitError
from PIL import Image, ImageOps, UnidentifiedImageError

from services.provider_adapters import (
    CLOUDFLARE_FINAL_ANSWER_SYSTEM_MESSAGE,
    build_cloudflare_text_payload,
    build_cloudflare_vision_payload,
    build_nvidia_text_payload,
    build_nvidia_vision_payload,
    cloudflare_vision_final_text,
)
from services.nvidia_models import nvidia_model_catalog
from services.nvidia_provider import NvidiaChatProvider, NvidiaReasoningOptions
from services.operational_metrics import observed_provider_call, latency_stage
from services.provider_errors import (
    MAX_SAFE_RETRY_AFTER_SECONDS,
    ProviderAuthenticationError,
    ProviderInvalidRequestError,
    ProviderOutputSafetyError,
    ProviderRateLimitError,
    ProviderResponseFormatError,
    ProviderUnavailableError,
    provider_failure_allows_fallback,
    raise_normalized_provider_error,
    retry_after_seconds,
)
from services.provider_results import ProviderTextResult, normalized_text_result
from services import load_test_provider
from services.prompts import VEYRO_VISION_GUIDANCE
from services.model_router import (
    DEFAULT_GEMINI_CHAT_MODEL,
    TEXT_FAST,
    TEXT_GENERAL,
    TEXT_REASONING,
    VISION,
    ModelCandidate,
    VeyroModelRouter,
)

load_dotenv(encoding="utf-8-sig")

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
CLOUDFLARE_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
# CLOUDFLARE_API_TOKEN is accepted only as a deployment migration alias. New
# deployments use CLOUDFLARE_AI_TOKEN; neither value ever leaves this module.
CLOUDFLARE_AI_TOKEN = os.getenv("CLOUDFLARE_AI_TOKEN") or os.getenv("CLOUDFLARE_API_TOKEN")
CLOUDFLARE_API_TOKEN = CLOUDFLARE_AI_TOKEN
BLUESMINDS_API_KEY = os.getenv("BLUESMINDS_API_KEY")
# Verified against BluesMinds' OpenAI-compatible API documentation.  The .ai
# hostname was a non-routable placeholder and is retained only as an explicit
# environment override if a deployment needs a private gateway.
BLUESMINDS_BASE_URL = os.getenv("BLUESMINDS_BASE_URL", "https://api.bluesminds.com/v1").rstrip("/")
_MODEL_ROUTER = VeyroModelRouter()


class ProviderStreamingUnsupported(RuntimeError):
    """The selected configured provider remains on full-response Option B."""


@dataclass(frozen=True)
class ProviderTextStream:
    """Provider-neutral final-answer content deltas for one routed attempt."""

    provider: str
    model: str
    deltas: object
    metadata: dict | None = None


class VoiceStreamingDeadlineError(RuntimeError):
    """The bounded pre-speech Voice provider attempts produced no content."""

    def __init__(self, attempts, provider, model):
        super().__init__("Voice providers missed the first-content deadline.")
        self.attempts = int(attempts)
        self.provider = str(provider or "unknown")
        self.model = str(model or "unknown")


def _configured_capabilities(name, default):
    """Read declared model capabilities from configuration, not model names."""
    raw = os.getenv(name)
    if raw is None:
        return frozenset(default)
    return frozenset(
        capability.strip().lower()
        for capability in raw.split(",")
        if capability.strip()
    )


# All model IDs and provider selection are configured here.  A deployment
# changes these environment values and restarts the worker; no route, upload
# handler, extraction logic, or frontend code needs changing.
TEXT_PRIMARY_PROVIDER = os.getenv("TEXT_PRIMARY_PROVIDER", "openrouter").strip().lower()
TEXT_MODEL = os.getenv("TEXT_MODEL", "openrouter/free").strip()
TEXT_FALLBACK_PROVIDER = os.getenv("TEXT_FALLBACK_PROVIDER", "cloudflare").strip().lower()
TEXT_FALLBACK_MODEL = os.getenv(
    "TEXT_FALLBACK_MODEL",
    "@cf/meta/llama-4-scout-17b-16e-instruct",
).strip()
VISION_PRIMARY_PROVIDER = os.getenv("VISION_PRIMARY_PROVIDER", "nvidia").strip().lower()
VISION_PRIMARY_MODEL = os.getenv(
    "VISION_PRIMARY_MODEL",
    "meta/llama-3.2-90b-vision-instruct",
).strip()
VISION_FALLBACK_PROVIDER = os.getenv("VISION_FALLBACK_PROVIDER", "cloudflare").strip().lower()
VISION_FALLBACK_MODEL = os.getenv(
    "VISION_FALLBACK_MODEL",
    "@cf/meta/llama-4-scout-17b-16e-instruct",
).strip()
VISION_PRIMARY_CAPABILITIES = _configured_capabilities(
    "VISION_PRIMARY_CAPABILITIES", ("vision", "ocr", "multi_image")
)
VISION_FALLBACK_CAPABILITIES = _configured_capabilities(
    "VISION_FALLBACK_CAPABILITIES", ("vision", "ocr", "multi_image")
)

# Public aliases retain compatibility with earlier tests and integrations.
CLOUDFLARE_VISION_MODEL = VISION_FALLBACK_MODEL
CLOUDFLARE_TEXT_FALLBACK_MODEL = TEXT_FALLBACK_MODEL
NVIDIA_VISION_MODEL = VISION_PRIMARY_MODEL
MAX_TOKENS = max(256, min(8192, int(os.getenv("OPENROUTER_MAX_TOKENS", "4096"))))
# A maximum bounds output; it does not force long answers. The former 512
# ceiling truncated valid calculator JSON and document content mid-response.
NORMAL_CHAT_MAX_TOKENS = MAX_TOKENS
# Procfile is `web: gunicorn app:app` with no --timeout, so Gunicorn
# uses its default worker timeout of 30 seconds. Provider waits must
# fit sequentially (NVIDIA then Cloudflare) with leftover margin for
# image prep and response handling.
def _safe_timeout_from_env(name, default, minimum=1):
    """Match Gunicorn's safe integer fallback without importing its config."""
    try:
        return max(minimum, int(os.getenv(name, default)))
    except (TypeError, ValueError):
        return default


GUNICORN_WORKER_TIMEOUT_SECONDS = _safe_timeout_from_env("GUNICORN_TIMEOUT", 30, 2)
# Each provider attempt is bounded below Gunicorn's default 30-second timeout.
OPENROUTER_TIMEOUT_SECONDS = min(15, GUNICORN_WORKER_TIMEOUT_SECONDS - 1)
GEMINI_TIMEOUT_SECONDS = min(12, GUNICORN_WORKER_TIMEOUT_SECONDS - 1)
# Requests accepts a ``(connect, read)`` timeout tuple.  NVIDIA generation
# requests need a little more read time than the previous single 12-second
# scalar allowed, while connection establishment stays tightly bounded.
NVIDIA_CONNECT_TIMEOUT_SECONDS = 5
NVIDIA_READ_TIMEOUT_SECONDS = min(25, GUNICORN_WORKER_TIMEOUT_SECONDS - 1)
NVIDIA_TIMEOUT_SECONDS = (
    NVIDIA_CONNECT_TIMEOUT_SECONDS,
    NVIDIA_READ_TIMEOUT_SECONDS,
)
CLOUDFLARE_TIMEOUT_SECONDS = min(8, GUNICORN_WORKER_TIMEOUT_SECONDS - 1)

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_VISION_DIM = 1280
VISION_JPEG_QUALITY = 85
ALLOWED_IMAGE_MIMES = frozenset({
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "image/gif",
})
ALLOWED_IMAGE_FORMATS = frozenset({"JPEG", "PNG", "WEBP", "GIF"})


class VisionImageError(Exception):
    """User-facing image validation/processing error."""

    def __init__(self, user_message):
        super().__init__(user_message)
        self.user_message = user_message


_FINAL_ANSWER_SECTION_RE = re.compile(
    r"(?ims)^\s*(?:#{1,6}\s*)?(?:\*\*)?final\s+answer(?:\*\*)?\s*:\s*(?P<answer>\S[\s\S]*)$"
)
_LEAKED_REASONING_PREFIX_RE = re.compile(
    r"""(?ix)^\s*(?:
        here(?:'|’)?s\s+(?:a\s+)?thinking\s+process |
        thinking\s+process |
        <think(?:\s[^>]*)?> |
        analysis\s*: |
        analyze\s+user\s+input\b |
        check\s+instructions\b |
        determine\s+response\s+style\b |
        (?:system|developer)\s+(?:prompt|instructions?)\b
    )"""
)


def _final_user_facing_text(text, provider, stage):
    """Accept a final answer only; never expose provider reasoning text."""
    if not isinstance(text, str):
        raise ProviderResponseFormatError(provider, stage)
    candidate = text.strip()
    if not candidate:
        raise ProviderResponseFormatError(provider, stage)

    # A clearly separated final answer is the only allowed recovery from a
    # response that also contains reasoning/scratchpad material.
    leaked_reasoning = bool(
        _LEAKED_REASONING_PREFIX_RE.match(candidate)
        or re.search(r"<think(?:\s[^>]*)?>", candidate, re.IGNORECASE)
    )
    if not leaked_reasoning:
        return candidate

    final_section = _FINAL_ANSWER_SECTION_RE.search(candidate)
    candidate = final_section.group("answer").strip() if final_section else ""
    if (
        not candidate
        or _LEAKED_REASONING_PREFIX_RE.match(candidate)
        or re.search(r"<think(?:\s[^>]*)?>", candidate, re.IGNORECASE)
    ):
        raise ProviderOutputSafetyError(provider, stage)

    return candidate


def ensure_final_user_facing_text(text):
    """Last boundary before any assistant text is sent or persisted."""
    return _final_user_facing_text(text, "application", "response_boundary")


def prepare_vision_image(image_bytes, declared_mime=None):
    """Validate and optionally resize/compress an upload for vision APIs.

    Returns JPEG bytes/base64. Does not affect chat display.
    """
    if not image_bytes:
        raise VisionImageError("Please upload a valid image.")

    if len(image_bytes) > MAX_UPLOAD_BYTES:
        raise VisionImageError(
            "Image is too large. Please upload a smaller photo or screenshot."
        )

    mime = (declared_mime or "").lower().split(";")[0].strip()
    if mime and mime not in ALLOWED_IMAGE_MIMES:
        raise VisionImageError(
            "Unsupported image format. Please use JPG, PNG, WEBP, or GIF."
        )

    try:
        image = Image.open(io.BytesIO(image_bytes))
        if image.width * image.height > 40_000_000 or max(image.size) > 16000:
            raise ValueError('Image dimensions exceed the supported limit.')
        image.load()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise VisionImageError(
            "This file is not a valid image. Please try another photo."
        )

    fmt = (image.format or "").upper()
    if fmt == "JPG":
        fmt = "JPEG"
    if fmt not in ALLOWED_IMAGE_FORMATS:
        raise VisionImageError(
            "Unsupported image format. Please use JPG, PNG, WEBP, or GIF."
        )

    try:
        image = ImageOps.exif_transpose(image)
    except Exception:
        pass

    if image.mode != "RGB":
        image = image.convert("RGB")

    original_width, original_height = image.size
    resized = (
        original_width > MAX_VISION_DIM
        or original_height > MAX_VISION_DIM
    )
    if resized:
        image.thumbnail((MAX_VISION_DIM, MAX_VISION_DIM), Image.LANCZOS)

    output = io.BytesIO()
    image.save(
        output,
        format="JPEG",
        quality=VISION_JPEG_QUALITY,
        optimize=True,
    )
    processed = output.getvalue()

    if len(processed) > MAX_UPLOAD_BYTES:
        raise VisionImageError(
            "Image is too large. Please upload a smaller photo or screenshot."
        )

    return {
        "image_base64": base64.b64encode(processed).decode("utf-8"),
        "mime_type": "image/jpeg",
        "width": image.width,
        "height": image.height,
        "original_width": original_width,
        "original_height": original_height,
        "resized": resized,
        "byte_size": len(processed),
    }


openrouter_client = OpenAI(
    base_url="https://openrouter.ai/api/v1", api_key=OPENROUTER_API_KEY, max_retries=0,
) if (OPENROUTER_API_KEY or "").strip() else None

MODEL_REGISTRY = {
    "cloudflare_glm_4_7_flash": {
        "provider": "cloudflare", "model": "@cf/zai-org/glm-4.7-flash",
        "capabilities": ("text", "chat"), "role": "fast", "cost_class": "free_allocation",
    },
    "cloudflare_gemma_4": {
        "provider": "cloudflare", "model": "@cf/google/gemma-4-26b-a4b-it",
        "capabilities": ("text", "chat", "vision", "ocr"), "role": "general", "cost_class": "free_allocation",
    },
    "cloudflare_nemotron_3": {
        "provider": "cloudflare", "model": "@cf/nvidia/nemotron-3-120b-a12b",
        "capabilities": ("text", "chat", "reasoning"), "role": "reasoning", "cost_class": "free_allocation",
    },
    "cloudflare_llama_vision": {
        "provider": "cloudflare", "model": "@cf/meta/llama-3.2-11b-vision-instruct",
        "capabilities": ("vision", "ocr"), "role": "vision_fallback", "cost_class": "free_allocation",
    },
    "bluesminds_glm_5_1": {
        "provider": "bluesminds", "model": "z-ai/glm-5.1",
        "capabilities": ("text", "chat", "reasoning"), "role": "secondary", "cost_class": "limited_free_credit",
    },
    "bluesminds_deepseek_r1": {
        "provider": "bluesminds", "model": "deepseek-r1",
        "capabilities": ("text", "chat", "reasoning"), "role": "reasoning_fallback", "cost_class": "limited_free_credit",
    },
    "bluesminds_deepseek_v3": {
        "provider": "bluesminds", "model": "deepseek-v3",
        "capabilities": ("text", "chat"), "role": "general_fallback", "cost_class": "limited_free_credit",
    },
    "text": {
        "provider": TEXT_PRIMARY_PROVIDER,
        "model": TEXT_MODEL,
        "capabilities": ("text", "chat", "context"),
        "role": "active",
    },
    "text_fallback": {
        "provider": TEXT_FALLBACK_PROVIDER,
        "model": TEXT_FALLBACK_MODEL,
        "capabilities": ("text", "chat"),
        "role": "fallback",
    },
    "vision_primary": {
        "provider": VISION_PRIMARY_PROVIDER,
        "model": VISION_PRIMARY_MODEL,
        "capabilities": tuple(sorted(VISION_PRIMARY_CAPABILITIES)),
        "role": "active",
    },
    "vision_fallback": {
        "provider": VISION_FALLBACK_PROVIDER,
        "model": VISION_FALLBACK_MODEL,
        "capabilities": tuple(sorted(VISION_FALLBACK_CAPABILITIES)),
        "role": "fallback",
    },
}


def _configured(value):
    return bool(value and str(value).strip())


def provider_capabilities():
    router = _MODEL_ROUTER
    return {
        "openrouter": {
            "configured": _configured(OPENROUTER_API_KEY),
            "supports": ["text", "chat"],
        },
        "nvidia": {
            "configured": _configured(NVIDIA_API_KEY),
            "supports": ["vision", "ocr", "text"],
        },
        "gemini": {
            "configured": _configured(GEMINI_API_KEY),
            "supports": ["text", "chat"],
        },
        "cloudflare": {
            "configured": router.provider_configured("cloudflare"),
            "enabled_for_routing": router.provider_routing_enabled("cloudflare"),
            "supports": ["text", "chat", "vision", "ocr", "image_generation"],
        },
        "bluesminds": {
            "configured": router.provider_configured("bluesminds"),
            "enabled_for_routing": router.provider_routing_enabled("bluesminds"),
            "supports": ["text", "chat"],
        },
        "bytez": {
            "configured": router.provider_configured("bytez"),
            "enabled_for_routing": router.provider_routing_enabled("bytez"),
            "supports": [],
        },
    }


def get_active_ai_config():
    """Safe metadata only — never includes secrets."""
    caps = provider_capabilities()
    return {
        "text_provider": TEXT_PRIMARY_PROVIDER,
        "text_model": TEXT_MODEL,
        "text_fallback_provider": TEXT_FALLBACK_PROVIDER,
        "text_fallback_model": TEXT_FALLBACK_MODEL,
        "max_tokens": MAX_TOKENS,
        "vision_primary_provider": VISION_PRIMARY_PROVIDER,
        "vision_primary_model": VISION_PRIMARY_MODEL,
        "vision_primary_capabilities": sorted(VISION_PRIMARY_CAPABILITIES),
        "vision_fallback_provider": VISION_FALLBACK_PROVIDER,
        "vision_fallback_model": VISION_FALLBACK_MODEL,
        "vision_fallback_capabilities": sorted(VISION_FALLBACK_CAPABILITIES),
        "openrouter": "PRESENT" if caps["openrouter"]["configured"] else "MISSING",
        "nvidia": "PRESENT" if caps["nvidia"]["configured"] else "MISSING",
        "gemini": "PRESENT" if caps["gemini"]["configured"] else "MISSING",
        "cloudflare": "PRESENT" if caps["cloudflare"]["configured"] else "MISSING",
        "cloudflare_routing": "ENABLED" if caps["cloudflare"]["enabled_for_routing"] else "DISABLED",
        "bluesminds": "PRESENT" if caps["bluesminds"]["configured"] else "MISSING",
        "bytez": "PRESENT" if caps["bytez"]["configured"] else "MISSING",
        "model_routes": _MODEL_ROUTER.catalog(),
        "nvidia_models": nvidia_model_catalog(),
    }


def _response_status_code(error):
    status_code = getattr(getattr(error, "response", None), "status_code", 0)
    return status_code if isinstance(status_code, int) else 0


def _retry_after_seconds(error_or_response):
    """Compatibility wrapper for shared safe Retry-After parsing."""
    return retry_after_seconds(error_or_response)


def _log_provider_failure(
    provider,
    stage,
    status_code,
    error,
    *,
    model=None,
    fallback_attempted=False,
    fallback_provider=None,
    normalized_response_present=False,
    output_safety_result="not_checked",
):
    """Emit bounded diagnostics without raw provider or user content."""
    print(
        "AI PROVIDER FAILURE:",
        f"provider={provider}",
        f"model={model or 'unknown'}",
        f"stage={stage}",
        f"status={status_code}",
        f"provider_http_status={status_code}",
        f"error={type(error).__name__}",
        f"internal_error_class={type(error).__name__}",
        f"transport_error_category={getattr(error, 'transport_error_category', None) or 'none'}",
        f"fallback_attempted={bool(fallback_attempted)}",
        f"fallback_provider={fallback_provider or 'none'}",
        f"normalized_response_present={bool(normalized_response_present)}",
        f"output_safety_result={output_safety_result}",
    )


def _raise_normalized_provider_error(provider, stage, response):
    """Compatibility wrapper for shared safe HTTP normalization."""
    return raise_normalized_provider_error(provider, stage, response)


def _openrouter_completion(stage, **request_kwargs):
    """Run exactly one OpenRouter request; the router owns failover."""
    if openrouter_client is None:
        raise ProviderUnavailableError("openrouter", stage)
    request_kwargs.setdefault("timeout", OPENROUTER_TIMEOUT_SECONDS)
    try:
        return openrouter_client.chat.completions.create(**request_kwargs)
    except RateLimitError as error:
        status_code = _response_status_code(error)
        retry_after = _retry_after_seconds(error)
        _log_provider_failure("openrouter", stage, status_code, error)
        raise ProviderRateLimitError(
            "openrouter", stage, status_code=status_code, retry_after=retry_after,
        ) from None
    except APIStatusError as error:
        response = getattr(error, "response", None)
        status_code = _response_status_code(error)
        _log_provider_failure("openrouter", stage, status_code, error)
        if response is not None:
            raise_normalized_provider_error("openrouter", stage, response)
        raise ProviderUnavailableError("openrouter", stage, status_code or 503) from None
    except (APITimeoutError, APIConnectionError) as error:
        _log_provider_failure("openrouter", stage, 0, error)
        raise ProviderUnavailableError("openrouter", stage) from None


def _cloudflare_text_configured():
    return _MODEL_ROUTER.provider_configured("cloudflare")


def _cloudflare_text_reply(result):
    """Extract final text from Workers AI's verified response variants."""
    payload = result.get("result") if isinstance(result, dict) else None
    if not isinstance(payload, dict):
        raise ValueError("Cloudflare text response is malformed.")

    response = payload.get("response")
    if isinstance(response, str) and response.strip():
        return response

    # Nemotron currently returns the OpenAI-compatible `choices` shape from
    # Workers AI. Read final message content only; do not inspect reasoning or
    # other auxiliary response fields.
    choices = payload.get("choices")
    if isinstance(choices, list) and choices:
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, str) and content.strip():
            return content

    raise ValueError("Cloudflare text response has no final answer.")


def _cloudflare_text_messages(messages):
    """Add the fallback-only safety instruction without changing history."""
    return build_cloudflare_text_payload(messages, 0, 0)["messages"]


def cloudflare_text(
    messages,
    temperature,
    max_tokens,
    model=None,
    stage="text_fallback",
):
    """One Workers AI text attempt; no retry is performed at this fallback."""
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{CLOUDFLARE_ACCOUNT_ID}/ai/run/{model or TEXT_FALLBACK_MODEL}"
    )
    headers = {
        "Authorization": f"Bearer {CLOUDFLARE_API_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = build_cloudflare_text_payload(messages, temperature, max_tokens)

    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=CLOUDFLARE_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        _log_provider_failure("cloudflare", stage, 0, error)
        raise ProviderUnavailableError("cloudflare", stage) from None

    status_code = response.status_code
    if status_code != 200:
        error = requests.HTTPError()
        _log_provider_failure(
            "cloudflare",
            stage,
            status_code,
            error,
        )
        _raise_normalized_provider_error("cloudflare", stage, response)

    try:
        reply = _cloudflare_text_reply(response.json())
        return normalized_text_result("cloudflare", model or TEXT_FALLBACK_MODEL, reply, stage)
    except (AttributeError, TypeError, ValueError) as error:
        _log_provider_failure("cloudflare", stage, status_code, error)
        raise ProviderResponseFormatError("cloudflare", stage, status_code=status_code) from None


def _translate_to_hindi(vision_reply):
    """Use the configured text chain; do not pin translation to a provider."""
    return complete_text(
        [
            {
                "role": "system",
                "content": (
                    "Translate the following text into natural Hindi. "
                    "Do not add, remove, or change any information."
                ),
            },
            {"role": "user", "content": vision_reply},
        ],
        temperature=0,
    )


def _final_message_content(message, provider="openrouter", model="", stage="text_primary"):
    """Return final text from message.content without reading auxiliary fields."""
    content = getattr(message, "content", None)

    if isinstance(content, str):
        final_text = content.strip()
    elif isinstance(content, (list, tuple)):
        text_parts = []
        for part in content:
            if isinstance(part, dict):
                part_type = part.get("type")
                text = part.get("text")
            else:
                part_type = getattr(part, "type", None)
                text = getattr(part, "text", None)

            if part_type in {"text", "output_text"} and isinstance(text, str):
                text_parts.append(text)

        final_text = "".join(text_parts).strip()
    else:
        final_text = ""

    return normalized_text_result(provider, model, final_text, stage)


def _verify_text_completion(provider, stage, finish_reason):
    """Classify provider completion metadata safely."""

    if isinstance(finish_reason, str):
        reason = finish_reason.strip().lower()
    else:
        reason = "missing"

    if reason == "stop":
        return

    if reason in {
        "content_filter",
        "safety",
        "blocked",
        "recitation",
        "prohibited_content",
        "blocklist",
        "spii",
        "image_safety",
        "image_prohibited_content",
    }:
        raise ProviderOutputSafetyError(
            provider,
            stage,
        )

    error = ProviderResponseFormatError(
        provider,
        stage,
    )

    error.completion_reason = reason or "missing"

    error.recovery_allowed = reason in {
        "length",
        "max_tokens",
    }

    raise error


def _openrouter_text(messages, temperature, token_limit, model, stage):
    request_kwargs = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": token_limit,
    }
    # `openrouter/free` dynamically selects an upstream free model. Some
    # eligible selections reject OpenRouter's reasoning extension with 400,
    # while the same request succeeds without it. Final-output safety remains
    # enforced below for every provider response.
    if model != "openrouter/free":
        reasoning = {"effort": "none"} if stage == TEXT_FAST else {"exclude": True}
        request_kwargs["extra_body"] = {"reasoning": reasoning}

    response = _openrouter_completion(stage, **request_kwargs)

    choices = getattr(response, "choices", None)

    if not choices:
        raise ProviderResponseFormatError(
            "openrouter",
            stage,
        )

    choice = choices[0]

    finish_reason = str(
        getattr(choice, "finish_reason", None) or "missing"
    ).strip().lower()

    import logging

    logging.getLogger(__name__).warning(
        "AI TEXT COMPLETION: provider=openrouter "
        "model=%s stage=%s finish_reason=%s max_tokens=%s",
        model,
        stage,
        finish_reason,
        token_limit,
    )

    _verify_text_completion(
        "openrouter",
        stage,
        finish_reason,
    )

    return _final_message_content(
        choice.message,
        provider="openrouter",
        model=model,
        stage=stage,
    )


def _openrouter_text_deltas(
    messages, temperature, token_limit, model, stage,
    first_token_timeout_seconds=None,
):
    """Yield only OpenAI-compatible final content deltas.

    Reasoning fields and arbitrary provider metadata are deliberately ignored.
    """
    request_kwargs = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": token_limit,
        "stream": True,
    }
    if first_token_timeout_seconds is not None:
        request_kwargs["timeout"] = first_token_timeout_seconds
    if model != "openrouter/free":
        reasoning = {"effort": "none"} if stage == TEXT_FAST else {"exclude": True}
        request_kwargs["extra_body"] = {"reasoning": reasoning}
    stream = _openrouter_completion(stage, **request_kwargs)
    finish_reason = None
    received_chars = 0

    try:
        for chunk in stream:
            choices = getattr(chunk, "choices", None)

            if not isinstance(choices, (list, tuple)) or not choices:
                continue

            choice = choices[0]
            reason = getattr(choice, "finish_reason", None)

            if reason is not None:
                finish_reason = str(reason).strip().lower()

            delta = getattr(choice, "delta", None)
            content = getattr(delta, "content", None)

            if isinstance(content, str) and content:
                received_chars += len(content)
                yield content

            elif isinstance(content, (list, tuple)):
                for part in content:
                    part_type = (
                        part.get("type")
                        if isinstance(part, dict)
                        else getattr(part, "type", None)
                    )

                    text = (
                        part.get("text")
                        if isinstance(part, dict)
                        else getattr(part, "text", None)
                    )

                    if (
                        part_type in {"text", "output_text"}
                        and isinstance(text, str)
                        and text
                    ):
                        received_chars += len(text)
                        yield text

        import logging

        logging.getLogger(__name__).warning(
            "AI STREAM COMPLETION: provider=openrouter "
            "model=%s stage=%s finish_reason=%s "
            "received_chars=%s max_tokens=%s",
            model,
            stage,
            finish_reason or "missing",
            received_chars,
            token_limit,
        )

        _verify_text_completion(
            "openrouter",
            stage,
            finish_reason,
        )

        if received_chars == 0:
            raise ProviderResponseFormatError(
                "openrouter",
                stage,
            )
    except RateLimitError as error:
        raise ProviderRateLimitError(
            "openrouter", stage, _response_status_code(error), _retry_after_seconds(error),
        ) from None
    except APIStatusError as error:
        response = getattr(error, "response", None)
        if response is not None:
            _raise_normalized_provider_error("openrouter", stage, response)
        raise ProviderUnavailableError("openrouter", stage, _response_status_code(error) or 503) from None
    except (APITimeoutError, APIConnectionError):
        raise ProviderUnavailableError("openrouter", stage) from None
    finally:
        close = getattr(stream, "close", None)
        if callable(close):
            close()


def _gemini_message_text(message):
    """Extract only textual Veyro message content for Gemini."""
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return content
    if isinstance(content, (list, tuple)):
        parts = []
        for part in content:
            text = part.get("text") if isinstance(part, dict) else getattr(part, "text", None)
            if isinstance(text, str):
                parts.append(text)
        if parts:
            return "".join(parts)
    raise ValueError("Gemini text messages must contain text.")


def _gemini_text_payload(messages, temperature, max_tokens, model="", stage=None):
    """Map Veyro's system/user/assistant history to Gemini's text schema."""
    system_parts = []
    contents = []
    for message in messages:
        role = message.get("role") if isinstance(message, dict) else None
        text = _gemini_message_text(message)
        if role == "system":
            system_parts.append({"text": text})
        elif role == "assistant":
            contents.append({"role": "model", "parts": [{"text": text}]})
        elif role == "user":
            contents.append({"role": "user", "parts": [{"text": text}]})
        else:
            raise ValueError("Gemini text messages must use system, user, or assistant roles.")

    payload = {
        "contents": contents,
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
        },
    }
    if system_parts:
        payload["systemInstruction"] = {"parts": system_parts}
    if model == DEFAULT_GEMINI_CHAT_MODEL and stage in {TEXT_GENERAL, TEXT_REASONING}:
        payload["generationConfig"]["thinkingConfig"] = {
            "thinkingLevel": "LOW" if stage == TEXT_REASONING else "MINIMAL",
        }
    return payload


def _gemini_final_text(payload):
    candidates = payload.get("candidates") if isinstance(payload, dict) else None
    if not isinstance(candidates, list) or not candidates:
        raise ValueError("Gemini text response has no candidates.")
    content = candidates[0].get("content") if isinstance(candidates[0], dict) else None
    parts = content.get("parts") if isinstance(content, dict) else None
    if not isinstance(parts, list):
        raise ValueError("Gemini text response has no final content.")
    text_parts = [
        part.get("text") for part in parts
        if isinstance(part, dict) and part.get("thought") is not True
        and isinstance(part.get("text"), str)
    ]
    final_text = "".join(text_parts)
    if not final_text.strip():
        raise ValueError("Gemini text response is empty.")
    return final_text


def gemini_text(messages, temperature, max_tokens, model, stage):
    """One bounded Gemini text completion; routing owns all failover."""
    if not _configured(GEMINI_API_KEY):
        raise ProviderUnavailableError("gemini", stage)
    model_id = str(model or "").removeprefix("models/")
    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent",
            headers={
                "x-goog-api-key": GEMINI_API_KEY,
                "Content-Type": "application/json",
            },
            json=_gemini_text_payload(messages, temperature, max_tokens, model_id, stage),
            timeout=GEMINI_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        _log_provider_failure("gemini", stage, 0, error)
        raise ProviderUnavailableError("gemini", stage) from None

    if response.status_code != 200:
        _log_provider_failure("gemini", stage, response.status_code, requests.HTTPError())
        _raise_normalized_provider_error("gemini", stage, response)
    try:
        payload = response.json()
        candidates = payload.get("candidates", [])

        if not candidates or not isinstance(candidates[0], dict):
            raise ValueError("Gemini response has no valid candidate.")

        finish_reason = str(
            candidates[0].get("finishReason") or "missing"
        ).strip().upper()

        import logging

        logging.getLogger(__name__).warning(
            "AI TEXT COMPLETION: provider=gemini "
            "model=%s stage=%s finish_reason=%s max_tokens=%s",
            model,
            stage,
            finish_reason,
            max_tokens,
        )

        _verify_text_completion(
            "gemini",
            stage,
            finish_reason,
        )

        return normalized_text_result(
            "gemini", model, _gemini_final_text(payload), stage,
        )
    except (AttributeError, TypeError, ValueError) as error:
        _log_provider_failure("gemini", stage, response.status_code, error)
        raise ProviderResponseFormatError("gemini", stage, response.status_code) from None


def _gemini_text_deltas(
    messages, temperature, max_tokens, model, stage,
    first_token_timeout_seconds=None,
):
    """Yield Gemini SSE final-content parts while excluding thought parts."""
    if not _configured(GEMINI_API_KEY):
        raise ProviderUnavailableError("gemini", stage)
    model_id = str(model or "").removeprefix("models/")
    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model_id}:streamGenerateContent?alt=sse",
            headers={
                "x-goog-api-key": GEMINI_API_KEY,
                "Content-Type": "application/json",
                "Accept": "text/event-stream",
            },
            json=_gemini_text_payload(messages, temperature, max_tokens, model_id, stage),
            stream=True,
            timeout=(
                min(5, first_token_timeout_seconds),
                first_token_timeout_seconds,
            ) if first_token_timeout_seconds is not None else (5, GEMINI_TIMEOUT_SECONDS),
        )
    except requests.RequestException:
        raise ProviderUnavailableError("gemini", stage) from None
    try:
        if response.status_code != 200:
            _raise_normalized_provider_error("gemini", stage, response)
        # Server-sent events use UTF-8 even without a charset parameter.
        response.encoding = "utf-8"
        finish_reason = None
        received_chars = 0
        # The requests default buffers 512 bytes. A tiny Voice answer can end
        # before that threshold, hiding valid SSE deltas until completion.
        for line in response.iter_lines(chunk_size=1, decode_unicode=True):
            if not isinstance(line, str) or not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if not data or data == "[DONE]":
                continue
            try:
                payload = json.loads(data)
            except (TypeError, ValueError):
                raise ProviderResponseFormatError("gemini", stage, response.status_code) from None
            candidates = payload.get("candidates") if isinstance(payload, dict) else None
            if not isinstance(candidates, list) or not candidates:
                continue

            candidate = candidates[0]

            if not isinstance(candidate, dict):
                continue

            reason = candidate.get("finishReason")

            if reason is not None:
                finish_reason = str(reason).strip().upper()

            content = candidate.get("content")
            parts = content.get("parts") if isinstance(content, dict) else None
            if not isinstance(parts, list):
                continue
            for part in parts:
                if not isinstance(part, dict) or part.get("thought") is True:
                    continue
                text = part.get("text")
                if isinstance(text, str) and text:
                    received_chars += len(text)
                    yield text

        import logging

        logging.getLogger(__name__).warning(
            "AI STREAM COMPLETION: provider=gemini "
            "model=%s stage=%s finish_reason=%s "
            "received_chars=%s max_tokens=%s",
            model,
            stage,
            finish_reason or "missing",
            received_chars,
            max_tokens,
        )

        _verify_text_completion(
            "gemini",
            stage,
            finish_reason,
        )

        if received_chars == 0:
            raise ProviderResponseFormatError(
                "gemini",
                stage,
            )

    except requests.RequestException:
        raise ProviderUnavailableError("gemini", stage) from None
    finally:
        response.close()


def bluesminds_text(messages, temperature, max_tokens, model, stage):
    """OpenAI-compatible BluesMinds adapter, used only when explicitly keyed."""
    if not _configured(BLUESMINDS_API_KEY):
        raise ProviderUnavailableError("bluesminds", stage)
    try:
        response = requests.post(
            f"{BLUESMINDS_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {BLUESMINDS_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": False,
            },
            timeout=CLOUDFLARE_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        _log_provider_failure("bluesminds", stage, 0, error)
        raise ProviderUnavailableError("bluesminds", stage) from None
    if response.status_code != 200:
        _log_provider_failure("bluesminds", stage, response.status_code, requests.HTTPError())
        _raise_normalized_provider_error("bluesminds", stage, response)
    try:
        payload = response.json()
        choice = (payload.get("choices") or [])[0]
        content = (choice.get("message") or {}).get("content")
        return normalized_text_result(
            "bluesminds", model, content, stage,
            finish_reason=choice.get("finish_reason"), usage=payload.get("usage"),
        )
    except (AttributeError, IndexError, TypeError, ValueError) as error:
        _log_provider_failure("bluesminds", stage, response.status_code, error)
        raise ProviderResponseFormatError("bluesminds", stage, response.status_code) from None


def nvidia_text(messages, temperature, max_tokens, model, stage):
    """One NVIDIA OpenAI-compatible text attempt; routing owns failover."""
    provider = NvidiaChatProvider(NVIDIA_API_KEY, NVIDIA_TIMEOUT_SECONDS)
    return provider.complete(
        build_nvidia_text_payload(model, messages, temperature, max_tokens),
        stage,
        reasoning=NvidiaReasoningOptions(enabled=stage == TEXT_REASONING),
    )
def _run_text_provider(provider, model, messages, temperature, token_limit, stage):
    """Dispatch only centrally configured supported text adapters."""
    def call_adapter():
        if provider == "gemini":
            return gemini_text(messages, temperature, token_limit, model, stage)
        if provider == "openrouter":
            return _openrouter_text(messages, temperature, token_limit, model, stage)
        if provider == "cloudflare":
            if not _cloudflare_text_configured():
                raise ProviderUnavailableError("cloudflare", stage)
            return cloudflare_text(
                messages,
                temperature,
                token_limit,
                model=model,
                stage=stage,
            )
        if provider == "bluesminds":
            return bluesminds_text(messages, temperature, token_limit, model, stage)
        if provider == "nvidia":
            return nvidia_text(messages, temperature, token_limit, model, stage)
        raise ProviderUnavailableError(provider or "configured", stage)

    result = observed_provider_call(provider, model, stage, call_adapter)
    with latency_stage("normalization"):
        if not isinstance(result, ProviderTextResult):
            raise ProviderResponseFormatError(provider, stage)
    # Output safety sees only canonical provider-neutral final text. Raw
    # choices/candidates/reasoning/transport responses cannot reach here.
    with latency_stage("output_safety"):
        return _final_user_facing_text(result.final_text, result.provider, stage)


_LAST_RESULT_METADATA = None


def last_result_metadata():
    """Safe internal metadata for diagnostics; never returned by Flask routes."""
    return _LAST_RESULT_METADATA.copy() if _LAST_RESULT_METADATA else None


def _complete_text_route(messages, temperature, token_limit, task):
    global _LAST_RESULT_METADATA
    router = _MODEL_ROUTER
    candidates = tuple(router.route(task))
    registered_candidates = (
        tuple(router.candidates(task))
        if callable(getattr(router, "candidates", None))
        else candidates
    )
    cooling_down = tuple(
        candidate
        for candidate in registered_candidates
        if candidate.available
        and not router.cooldown.is_available(candidate.provider, candidate.model)
    )
    print(
        "AI TEXT ROUTE:",
        f"request_class={task}",
        "candidates=" + (
            ",".join(f"{item.provider}/{item.model}" for item in candidates) or "none"
        ),
        "cooldown=" + (
            ",".join(f"{item.provider}/{item.model}" for item in cooling_down) or "none"
        ),
        f"no_candidates_available={not bool(candidates)}",
    )
    attempted = False
    last_retryable = None
    attempted_candidates = set()
    blocked_providers = set()
    for candidate_index, candidate in enumerate(candidates):
        if candidate.provider in blocked_providers:
            continue
        candidate_key = (candidate.provider, candidate.model)
        if candidate_key in attempted_candidates:
            continue
        attempted_candidates.add(candidate_key)
        attempted = True
        started = time.monotonic()
        try:
            result = _run_text_provider(
                candidate.provider, candidate.model, messages, temperature,
                token_limit, task,
            )
            router.cooldown.record_success(candidate.provider, candidate.model)
            _LAST_RESULT_METADATA = {
                "provider": candidate.provider, "model": candidate.model,
                "latency_ms": round((time.monotonic() - started) * 1000),
                "fallback_used": last_retryable is not None,
                "routing_stage": task,
                "normalized_response_present": True,
                "output_safety_result": "passed",
            }
            return result
        except ProviderOutputSafetyError as error:
            _log_provider_failure(
                candidate.provider, task, error.status_code, error, model=candidate.model,
                fallback_attempted=last_retryable is not None,
                normalized_response_present=True, output_safety_result="blocked",
            )
            raise
        except ProviderInvalidRequestError:
            raise
        except (
            ProviderAuthenticationError,
            ProviderRateLimitError,
            ProviderUnavailableError,
            ProviderResponseFormatError,
        ) as error:
            if not provider_failure_allows_fallback(error):
                raise
            if isinstance(error, ProviderAuthenticationError):
                router.cooldown.record_authentication_failure(candidate.provider)
                blocked_providers.add(candidate.provider)
            elif isinstance(error, ProviderRateLimitError):
                router.cooldown.record_rate_limit(candidate.provider, candidate.model, error.retry_after, error.quota_category)
            else:
                router.cooldown.record_transient_failure(candidate.provider, candidate.model)
            if isinstance(error, ProviderRateLimitError) and candidate.provider == "openrouter":
                # A free-tier OpenRouter 429 can represent account-wide
                # throttling, so do not spend this request on another alias.
                blocked_providers.add("openrouter")
            last_retryable = error
            next_candidate = next((
                item
                for item in candidates[candidate_index + 1:]
                if item.provider not in blocked_providers
                and (item.provider, item.model) not in attempted_candidates
            ), None)
            _log_provider_failure(
                candidate.provider, task, error.status_code, error, model=candidate.model,
                fallback_attempted=bool(candidate_index or next_candidate),
                fallback_provider=next_candidate.provider if next_candidate else None,
                normalized_response_present=False,
            )
    if last_retryable:
        if isinstance(last_retryable, ProviderAuthenticationError):
            raise last_retryable
        if isinstance(last_retryable, ProviderRateLimitError):
            raise last_retryable
        if isinstance(last_retryable, ProviderResponseFormatError):
            raise last_retryable
        raise ProviderUnavailableError(
            last_retryable.provider,
            task,
            last_retryable.status_code,
            transport_error_category=getattr(last_retryable, "transport_error_category", None),
        )
    raise ProviderUnavailableError("configured", task, 503 if not attempted else 502)


VOICE_AI_FIRST_TOKEN_TIMEOUT_SECONDS = 1.8
VOICE_AI_FALLBACK_TTFT_TIMEOUT_SECONDS = 0.9
VOICE_AI_MAX_STREAM_ATTEMPTS = 2


def stream_text(
    messages, temperature=0.3, max_tokens=None, request_class=None,
    voice_latency_budget=False, allow_provider_fallback=False,
):
    """Return one additive provider-neutral final-text content stream.

    Voice keeps its latency-bounded behavior by default. Typed chat may opt in
    to the normal ordered provider fallback chain before any content is emitted.
    Unsupported providers deliberately raise before network output so callers
    can retain the established full-completion route.
    """
    stage = request_class if request_class in {TEXT_FAST, TEXT_GENERAL, TEXT_REASONING} else TEXT_GENERAL
    token_limit = MAX_TOKENS if max_tokens is None else max_tokens

    if load_test_provider.enabled():
        result = load_test_provider.complete(messages, stage)
        text = _final_user_facing_text(result.final_text, result.provider, stage)

        def load_deltas():
            midpoint = max(1, len(text) // 2)
            yield text[:midpoint]
            if text[midpoint:]:
                yield text[midpoint:]

        return ProviderTextStream("load_test", "deterministic-v1", load_deltas())

    candidates = _MODEL_ROUTER.route(stage)
    if not candidates:
        raise ProviderUnavailableError("configured", stage, 503)
    primary = candidates[0]
    streaming_candidates = [primary]
    if allow_provider_fallback:
        streaming_candidates.extend(
            candidate
            for candidate in candidates[1:]
            if candidate.provider in {"gemini", "openrouter"}
        )
    elif voice_latency_budget:
        fallback = next((
            candidate for candidate in candidates[1:]
            if candidate.provider in {"gemini", "openrouter"}
            and not (candidate.provider == "openrouter" and candidate.model == "openrouter/free")
        ), None)
        if fallback is not None:
            streaming_candidates.append(fallback)
    if voice_latency_budget:
        streaming_candidates = streaming_candidates[:VOICE_AI_MAX_STREAM_ATTEMPTS]
    if primary.provider not in {"openrouter", "gemini"}:
        raise ProviderStreamingUnsupported(primary.provider)
    metadata = {
        "attempts": 0,
        "provider": primary.provider,
        "model": primary.model,
        "fallback_used": False,
    }

    def candidate_deltas(candidate, timeout_seconds):
        if candidate.provider == "openrouter":
            return _openrouter_text_deltas(
                messages, temperature, token_limit, candidate.model, stage,
                first_token_timeout_seconds=timeout_seconds,
            )
        if candidate.provider == "gemini":
            return _gemini_text_deltas(
                messages, temperature, token_limit, candidate.model, stage,
                first_token_timeout_seconds=timeout_seconds,
            )
        raise ProviderStreamingUnsupported(candidate.provider)

    def normalized_deltas():
        emitted = False
        last_candidate = primary
        last_error = None
        blocked_providers = set()
        for attempt_index, candidate in enumerate(streaming_candidates):
            if candidate.provider in blocked_providers:
                continue
            last_candidate = candidate
            metadata.update({
                "attempts": attempt_index + 1,
                "provider": candidate.provider,
                "model": candidate.model,
                "fallback_used": attempt_index > 0,
            })
            timeout_seconds = (
                VOICE_AI_FIRST_TOKEN_TIMEOUT_SECONDS
                if attempt_index == 0
                else VOICE_AI_FALLBACK_TTFT_TIMEOUT_SECONDS
            ) if voice_latency_budget else None
            try:
                for delta in candidate_deltas(candidate, timeout_seconds):
                    if not isinstance(delta, str) or not delta:
                        continue
                    emitted = True
                    yield delta
                if not emitted:
                    raise ProviderResponseFormatError(candidate.provider, stage)
                _MODEL_ROUTER.cooldown.record_success(candidate.provider, candidate.model)
                return
            except (
                ProviderAuthenticationError,
                ProviderRateLimitError,
                ProviderUnavailableError,
                ProviderResponseFormatError,
            ) as error:
                last_error = error
                if isinstance(error, ProviderAuthenticationError):
                    _MODEL_ROUTER.cooldown.record_authentication_failure(candidate.provider)
                    blocked_providers.add(candidate.provider)
                elif isinstance(error, ProviderRateLimitError):
                    _MODEL_ROUTER.cooldown.record_rate_limit(candidate.provider, candidate.model, error.retry_after, error.quota_category)
                else:
                    _MODEL_ROUTER.cooldown.record_transient_failure(candidate.provider, candidate.model)
                if (
                    allow_provider_fallback
                    and isinstance(error, ProviderRateLimitError)
                    and candidate.provider == "openrouter"
                ):
                    blocked_providers.add("openrouter")
                next_candidate = next((
                    item
                    for item in streaming_candidates[attempt_index + 1:]
                    if item.provider not in blocked_providers
                ), None)
                _log_provider_failure(
                    candidate.provider,
                    stage,
                    getattr(error, "status_code", 0),
                    error,
                    model=candidate.model,
                    fallback_attempted=bool(attempt_index or next_candidate),
                    fallback_provider=next_candidate.provider if next_candidate else None,
                    normalized_response_present=emitted,
                )
                if emitted:
                    # Once visible content has left a provider, never switch to
                    # another model: that can duplicate or splice answers.
                    raise
                if isinstance(error, ProviderAuthenticationError) and next_candidate is None:
                    raise
                if next_candidate is not None:
                    continue
                if voice_latency_budget:
                    raise VoiceStreamingDeadlineError(
                        attempt_index + 1, candidate.provider, candidate.model,
                    ) from None
                raise
        if voice_latency_budget:
            raise VoiceStreamingDeadlineError(
                metadata["attempts"], last_candidate.provider, last_candidate.model,
            )
        if last_error is not None:
            raise last_error

    return ProviderTextStream(primary.provider, primary.model, normalized_deltas(), metadata)


def complete_text(messages, temperature=0.3, max_tokens=None, request_class=None):
    """Complete text through the centralized fast/general/reasoning routes."""
    token_limit = MAX_TOKENS if max_tokens is None else max_tokens
    if load_test_provider.enabled():
        stage = request_class or "text_primary"

        def call_mock_provider():
            return load_test_provider.complete(messages, stage)

        result = observed_provider_call(
            "load_test", "deterministic-v1", stage, call_mock_provider,
        )
        with latency_stage("normalization"):
            if not isinstance(result, ProviderTextResult):
                raise ProviderResponseFormatError("load_test", stage)
        with latency_stage("output_safety"):
            return _final_user_facing_text(result.final_text, result.provider, stage)
    if request_class in {TEXT_FAST, TEXT_GENERAL, TEXT_REASONING}:
        return _complete_text_route(messages, temperature, token_limit, request_class)

    # Compatibility for callers that provided an unsupported legacy class.
    try:
        return _run_text_provider(
            TEXT_PRIMARY_PROVIDER,
            TEXT_MODEL,
            messages,
            temperature,
            token_limit,
            "text_primary",
        )
    except ProviderOutputSafetyError as error:
        _log_provider_failure(TEXT_PRIMARY_PROVIDER, "text_primary", 200, error)
        raise
    except (ProviderRateLimitError, ProviderUnavailableError, ProviderResponseFormatError) as primary_error:
        if not provider_failure_allows_fallback(primary_error) or TEXT_FALLBACK_PROVIDER == TEXT_PRIMARY_PROVIDER:
            raise

        try:
            return _run_text_provider(
                TEXT_FALLBACK_PROVIDER,
                TEXT_FALLBACK_MODEL,
                messages,
                temperature,
                token_limit,
                "text_fallback",
            )
        except (ProviderRateLimitError, ProviderUnavailableError, ProviderResponseFormatError) as fallback_error:
            if isinstance(fallback_error, ProviderRateLimitError):
                retry_after = fallback_error.retry_after
                if retry_after is None:
                    retry_after = primary_error.retry_after
                raise ProviderRateLimitError(
                    TEXT_FALLBACK_PROVIDER,
                    "text_fallback",
                    status_code=fallback_error.status_code,
                    retry_after=retry_after,
                ) from None
            raise fallback_error

def _openrouter_vision_request(prompt, images, model):
    """Run OpenRouter multimodal vision using Veyro's existing vision payload."""
    payload = build_nvidia_vision_payload(model, prompt, images)

    # Vision should answer directly instead of spending tokens on hidden reasoning.
    payload["extra_body"] = {
        "reasoning": {
            "effort": "none",
        }
    }

    response = _openrouter_completion(
        VISION,
        **payload,
    )

    result = _final_message_content(
        response.choices[0].message,
        provider="openrouter",
        model=model,
        stage=VISION,
    )
    return _final_user_facing_text(result.final_text, result.provider, VISION)


def openrouter_vision_many(prompt, images, model):
    return _openrouter_vision_request(prompt, images, model)


def _vision_result_in_requested_language(prompt, vision_reply):
    if bool(re.search(r"[\u0900-\u097F]", prompt)):
        return _translate_to_hindi(vision_reply)
    return vision_reply


def _nvidia_vision_request(prompt, images, model):
    """Run NVIDIA with a provider-adapter payload for ordered image inputs."""
    provider = NvidiaChatProvider(NVIDIA_API_KEY, NVIDIA_TIMEOUT_SECONDS)
    result = provider.complete(build_nvidia_vision_payload(model, prompt, images), "vision")
    if not isinstance(result, ProviderTextResult):
        raise ProviderResponseFormatError("nvidia", "vision")
    return _vision_result_in_requested_language(
        prompt,
        _final_user_facing_text(result.final_text, result.provider, "vision"),
    )


def nvidia_vision(prompt, image_base64, mime_type):
    """Legacy single-image NVIDIA adapter entry point."""
    return _nvidia_vision_request(
        prompt,
        [{"image_base64": image_base64, "mime_type": mime_type}],
        VISION_PRIMARY_MODEL,
    )


def nvidia_vision_many(prompt, images, model=VISION_PRIMARY_MODEL):
    return _nvidia_vision_request(prompt, images, model)


def _cloudflare_vision_payload(prompt, image_base64, mime_type):
    """Compatibility wrapper for the former single-image payload helper."""
    return build_cloudflare_vision_payload(
        prompt,
        [{"image_base64": image_base64, "mime_type": mime_type}],
    )


def _cloudflare_vision_reply(result):
    return cloudflare_vision_final_text(result)


def _cloudflare_vision_request(prompt, images, model):
    """Run Workers AI with a provider-adapter payload for ordered images."""
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{CLOUDFLARE_ACCOUNT_ID}/ai/run/{model}"
    )
    try:
        response = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {CLOUDFLARE_API_TOKEN}",
                "Content-Type": "application/json",
            },
            json=build_cloudflare_vision_payload(prompt, images),
            timeout=CLOUDFLARE_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        _log_provider_failure("cloudflare", "vision", 0, error)
        raise ProviderUnavailableError("cloudflare", "vision") from None
    if response.status_code != 200:
        _raise_normalized_provider_error("cloudflare", "vision", response)
    try:
        vision_reply = cloudflare_vision_final_text(response.json())
    except (AttributeError, TypeError, ValueError):
        raise ProviderUnavailableError("cloudflare", "vision", response.status_code) from None
    if not vision_reply:
        raise ValueError("Cloudflare Vision returned an empty response.")
    return _vision_result_in_requested_language(prompt, vision_reply)


def cloudflare_vision(prompt, image_base64, mime_type):
    """Legacy single-image Cloudflare adapter entry point."""
    return _cloudflare_vision_request(
        prompt,
        [{"image_base64": image_base64, "mime_type": mime_type}],
        VISION_FALLBACK_MODEL,
    )


def cloudflare_vision_many(prompt, images, model=VISION_FALLBACK_MODEL):
    return _cloudflare_vision_request(prompt, images, model)


def _run_vision_provider(provider, model, prompt, images, stage):
    """Dispatch configured providers without exposing their payloads to routes."""
    def call_adapter():
        if provider == "gemini":
            payload = _gemini_text_payload([
                {"role": "system", "content": VEYRO_VISION_GUIDANCE},
                {"role": "user", "content": prompt},
            ], 0.2, 4096, model, stage)
            payload['contents'][-1]['parts'].extend([
                {'inline_data': {'mime_type': item['mime_type'], 'data': item['image_base64']}}
                for item in images
            ])
            try:
                response = requests.post(
                    f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
                    headers={'x-goog-api-key': GEMINI_API_KEY, 'Content-Type': 'application/json'},
                    json=payload, timeout=GEMINI_TIMEOUT_SECONDS,
                )
            except requests.RequestException:
                raise ProviderUnavailableError('gemini', stage) from None
            if response.status_code != 200:
                _raise_normalized_provider_error('gemini', stage, response)
            try:
                return _gemini_final_text(response.json())
            except (ValueError, TypeError, AttributeError):
                raise ProviderResponseFormatError('gemini', stage) from None
        if provider == "openrouter":
            return openrouter_vision_many(prompt, images, model)
        if provider == "nvidia":
            if stage == "vision_primary" and len(images) == 1:
                image = images[0]
                return nvidia_vision(prompt, image["image_base64"], image["mime_type"])
            return nvidia_vision_many(prompt, images, model)
        if provider == "cloudflare":
            if not _cloudflare_text_configured():
                raise ProviderUnavailableError("cloudflare", stage)
            if stage == "vision_fallback" and len(images) == 1:
                image = images[0]
                return cloudflare_vision(prompt, image["image_base64"], image["mime_type"])
            return cloudflare_vision_many(prompt, images, model)
        raise ValueError("Configured vision provider is unavailable.")

    return observed_provider_call(provider, model, stage, call_adapter)


def _complete_vision_images(prompt, images, fallback_images=None):
    """Try the centralized Gemma, licensed Llama, then existing vision route."""
    global _LAST_RESULT_METADATA
    last_error = None
    for candidate in _MODEL_ROUTER.route(VISION):
        started = time.monotonic()
        try:
            reply = _run_vision_provider(candidate.provider, candidate.model, prompt, images, VISION)
            result = _final_user_facing_text(reply, candidate.provider, VISION)
            _MODEL_ROUTER.cooldown.record_success(candidate.provider, candidate.model)
            _LAST_RESULT_METADATA = {
                "provider": candidate.provider, "model": candidate.model,
                "latency_ms": round((time.monotonic() - started) * 1000),
                "fallback_used": last_error is not None,
            }
            return result
        except ProviderOutputSafetyError:
            raise
        except ProviderInvalidRequestError:
            raise
        except (ProviderAuthenticationError, ProviderRateLimitError, ProviderUnavailableError, requests.RequestException) as error:
            if isinstance(error, ProviderAuthenticationError):
                _MODEL_ROUTER.cooldown.record_authentication_failure(candidate.provider)
            elif isinstance(error, ProviderRateLimitError):
                _MODEL_ROUTER.cooldown.record_rate_limit(candidate.provider, candidate.model, error.retry_after, error.quota_category)
            elif getattr(error, 'status_code', None) == 410:
                _MODEL_ROUTER.cooldown.record_unavailable_model(candidate.provider, candidate.model)
            else:
                _MODEL_ROUTER.cooldown.record_transient_failure(candidate.provider, candidate.model)
            _log_provider_failure(
                candidate.provider,
                VISION,
                getattr(error, "status_code", 0),
                error,
                model=candidate.model,
                fallback_attempted=last_error is not None,
                fallback_provider=(
                    candidate.provider if last_error is not None else None
                ),
            )
            last_error = error

        except Exception as error:
            # Retain provider recovery without exposing internal exceptions.
            _log_provider_failure(
                candidate.provider,
                VISION,
                _response_status_code(error),
                error,
                model=candidate.model,
                fallback_attempted=last_error is not None,
                fallback_provider=(
                    candidate.provider if last_error is not None else None
                ),
            )
            last_error = error
    if isinstance(last_error, (ProviderAuthenticationError, ProviderRateLimitError)):
        raise last_error
    raise ProviderUnavailableError(getattr(last_error, "provider", "configured"), VISION) from None


def _complete_vision_images_legacy(prompt, images, fallback_images=None):
    """Pre-router compatibility chain for integrations calling this API directly."""
    try:
        reply = _run_vision_provider(VISION_PRIMARY_PROVIDER, VISION_PRIMARY_MODEL, prompt, images, "vision_primary")
        return _final_user_facing_text(reply, VISION_PRIMARY_PROVIDER, "vision_primary")
    except ProviderOutputSafetyError:
        raise
    except Exception as error:
        _log_provider_failure(VISION_PRIMARY_PROVIDER, "vision_primary", _response_status_code(error), error)
    try:
        reply = _run_vision_provider(VISION_FALLBACK_PROVIDER, VISION_FALLBACK_MODEL, prompt, fallback_images or images, "vision_fallback")
        return _final_user_facing_text(reply, VISION_FALLBACK_PROVIDER, "vision_fallback")
    except ProviderOutputSafetyError:
        raise
    except Exception as error:
        _log_provider_failure(VISION_FALLBACK_PROVIDER, "vision_fallback", _response_status_code(error), error)
        raise ProviderUnavailableError(VISION_FALLBACK_PROVIDER, "vision_fallback") from None


def complete_vision(prompt, image_base64, mime_type, fallback_mime_type=None, request_class=None):
    """Single-image wrapper; the application opts into the central router."""
    primary_images = [{
        "image_base64": image_base64,
        "mime_type": mime_type,
    }]
    fallback_images = [{
        "image_base64": image_base64,
        "mime_type": fallback_mime_type or mime_type,
    }]
    if request_class == VISION:
        return _complete_vision_images(prompt, primary_images, fallback_images)
    return _complete_vision_images_legacy(prompt, primary_images, fallback_images)


def complete_vision_batch(prompt, images):
    """Describe one ordered image batch through the same safe provider chain."""
    if not images:
        raise ValueError("At least one image is required.")
    return _complete_vision_images(prompt, images)


def vision_chain_supports(capability):
    """A capability is usable only when both configured attempts support it."""
    normalized = str(capability or "").strip().lower()
    return bool(normalized) and (
        normalized in VISION_PRIMARY_CAPABILITIES
        and normalized in VISION_FALLBACK_CAPABILITIES
    )


def describe_images(prompt, attachments):
    """Return provider-neutral final descriptions in the original upload order.

    Multi-image batching is driven by declared configured capabilities, never
    a hardcoded provider or model-name allowlist.  If either configured link
    lacks the capability, each image keeps an independent primary/fallback
    pass so fallback behavior remains predictable.
    """
    images = [
        {
            "position": attachment.position,
            "display_name": attachment.display_name,
            "image_base64": attachment.image_base64,
            "mime_type": attachment.image_mime_type,
        }
        for attachment in attachments
        if attachment.kind == "image"
    ]
    if not images:
        return []

    if load_test_provider.enabled():
        # Attachment persistence/read paths can be measured without invoking a
        # vision provider.  The content is deliberately fixed and does not
        # inspect or retain the uploaded image.
        return [{
            "positions": (image["position"],),
            "display_name": image["display_name"],
            "text": "Load-test image description.",
        } for image in images]

    request_prompt = prompt or "Describe the attached image."
    if len(images) > 1 and vision_chain_supports("multi_image"):
        reply = complete_vision_batch(request_prompt, images)
        return [{
            "positions": tuple(image["position"] for image in images),
            "display_name": ", ".join(image["display_name"] for image in images),
            "text": reply,
        }]

    return [
        {
            "positions": (image["position"],),
            "display_name": image["display_name"],
            "text": complete_vision(
                request_prompt,
                image["image_base64"],
                image["mime_type"],
                request_class=VISION,
            ),
        }
        for image in images
    ]


def log_active_ai_config():
    config = get_active_ai_config()
    print("===== ACTIVE AI CONFIG =====")
    for key, value in config.items():
        if key == "model_routes":
            continue
        print(f"{key}: {value}")
    print("============================")
