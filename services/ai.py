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
import math
import os
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests
from dotenv import load_dotenv
from openai import APIConnectionError, APITimeoutError, OpenAI, RateLimitError
from PIL import Image, ImageOps, UnidentifiedImageError

from services.provider_adapters import (
    CLOUDFLARE_FINAL_ANSWER_SYSTEM_MESSAGE,
    build_cloudflare_text_payload,
    build_cloudflare_vision_payload,
    build_nvidia_vision_payload,
    cloudflare_vision_final_text,
)
from services.operational_metrics import observed_provider_call

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
CLOUDFLARE_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
CLOUDFLARE_API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")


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
MAX_TOKENS = int(os.getenv("OPENROUTER_MAX_TOKENS", "512"))
# Procfile is `web: gunicorn app:app` with no --timeout, so Gunicorn
# uses its default worker timeout of 30 seconds. Provider waits must
# fit sequentially (NVIDIA then Cloudflare) with leftover margin for
# image prep and response handling.
GUNICORN_WORKER_TIMEOUT_SECONDS = 30
# OpenRouter can make one short 429 retry before Cloudflare is used.  The
# combined worst case stays below Gunicorn's 30 second default timeout.
OPENROUTER_TIMEOUT_SECONDS = 8
NVIDIA_TIMEOUT_SECONDS = 12
CLOUDFLARE_TIMEOUT_SECONDS = 8
MAX_RATE_LIMIT_RETRY_DELAY_SECONDS = 1
DEFAULT_RATE_LIMIT_RETRY_DELAY_SECONDS = 0.25
MAX_SAFE_RETRY_AFTER_SECONDS = 60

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


class ProviderRateLimitError(Exception):
    """Safe, provider-neutral representation of an upstream HTTP 429."""

    def __init__(self, provider, stage, status_code=429, retry_after=None):
        super().__init__("Upstream AI provider rate limit")
        self.provider = provider
        self.stage = stage
        self.status_code = status_code
        self.retry_after = retry_after


class ProviderOutputSafetyError(Exception):
    """A provider returned text that is unsafe to show or persist."""

    def __init__(self, provider, stage, status_code=200):
        super().__init__("Unsafe upstream AI provider output")
        self.provider = provider
        self.stage = stage
        self.status_code = status_code
        self.retry_after = None


class ProviderUnavailableError(RuntimeError):
    """Safe provider-neutral transport/timeout failure for retryable JSON."""

    def __init__(self, provider, stage, status_code=503):
        super().__init__("Upstream AI provider is unavailable")
        self.provider = provider
        self.stage = stage
        self.status_code = status_code
        self.retry_after = None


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
    candidate = text.strip() if isinstance(text, str) else ""
    if not candidate:
        raise ValueError(f"{provider} returned an empty final response.")

    # A clearly separated final answer is the only allowed recovery from a
    # response that also contains reasoning/scratchpad material.
    final_section = _FINAL_ANSWER_SECTION_RE.search(candidate)
    if final_section:
        candidate = final_section.group("answer").strip()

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
        image.load()
    except (UnidentifiedImageError, OSError, ValueError):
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
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
)

MODEL_REGISTRY = {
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
    return {
        "openrouter": {
            "configured": _configured(OPENROUTER_API_KEY),
            "supports": ["text", "chat"],
        },
        "nvidia": {
            "configured": _configured(NVIDIA_API_KEY),
            "supports": ["vision", "ocr"],
        },
        "cloudflare": {
            "configured": _configured(CLOUDFLARE_ACCOUNT_ID)
            and _configured(CLOUDFLARE_API_TOKEN),
            "supports": ["text", "chat", "vision"],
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
        "cloudflare": "PRESENT" if caps["cloudflare"]["configured"] else "MISSING",
    }


def _response_status_code(error):
    status_code = getattr(getattr(error, "response", None), "status_code", 0)
    return status_code if isinstance(status_code, int) else 0


def _retry_after_seconds(error_or_response):
    """Return a bounded retry-after value without exposing provider headers."""
    response = error_or_response
    headers = getattr(response, "headers", None)
    if headers is None:
        response = getattr(error_or_response, "response", None)
        headers = getattr(response, "headers", None)
    if not headers:
        return None

    try:
        raw_value = headers.get("retry-after") or headers.get("Retry-After")
    except (AttributeError, TypeError):
        return None

    if not raw_value:
        return None

    try:
        seconds = math.ceil(float(raw_value))
    except (TypeError, ValueError):
        try:
            retry_at = parsedate_to_datetime(str(raw_value))
            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=timezone.utc)
            seconds = math.ceil(
                (retry_at - datetime.now(timezone.utc)).total_seconds()
            )
        except (TypeError, ValueError, IndexError, OverflowError):
            return None

    if seconds < 0 or seconds > MAX_SAFE_RETRY_AFTER_SECONDS:
        return None

    return seconds


def _log_provider_failure(provider, stage, status_code, error):
    print(
        "AI PROVIDER FAILURE:",
        f"provider={provider}",
        f"stage={stage}",
        f"status={status_code}",
        f"error={type(error).__name__}",
    )


def _openrouter_completion(stage, **request_kwargs):
    """Run one OpenRouter request with no more than one short 429 retry."""
    request_kwargs.setdefault("timeout", OPENROUTER_TIMEOUT_SECONDS)
    for attempt in range(2):
        try:
            return openrouter_client.chat.completions.create(**request_kwargs)
        except RateLimitError as error:
            status_code = _response_status_code(error)
            retry_after = _retry_after_seconds(error)
            _log_provider_failure(
                "openrouter",
                stage,
                status_code,
                error,
            )

            retry_delay = (
                retry_after
                if retry_after is not None
                else DEFAULT_RATE_LIMIT_RETRY_DELAY_SECONDS
            )
            if (
                attempt == 0
                and retry_delay <= MAX_RATE_LIMIT_RETRY_DELAY_SECONDS
            ):
                time.sleep(retry_delay)
                continue

            raise ProviderRateLimitError(
                "openrouter",
                stage,
                status_code=status_code,
                retry_after=retry_after,
            ) from None
        except (APITimeoutError, APIConnectionError) as error:
            _log_provider_failure("openrouter", stage, 0, error)
            raise ProviderUnavailableError("openrouter", stage) from None


def _cloudflare_text_configured():
    return _configured(CLOUDFLARE_ACCOUNT_ID) and _configured(
        CLOUDFLARE_API_TOKEN
    )


def _cloudflare_text_reply(result):
    """Extract Workers AI's documented final text response field only."""
    payload = result.get("result") if isinstance(result, dict) else None
    if not isinstance(payload, dict):
        raise ValueError("Cloudflare text response is malformed.")

    response = payload.get("response")
    if isinstance(response, str) and response.strip():
        return response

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
        raise ProviderRateLimitError(
            "cloudflare",
            stage,
        ) from None

    status_code = response.status_code
    if status_code != 200:
        error = requests.HTTPError()
        _log_provider_failure(
            "cloudflare",
            stage,
            status_code,
            error,
        )
        raise ProviderRateLimitError(
            "cloudflare",
            stage,
            status_code=status_code,
            retry_after=_retry_after_seconds(response),
        ) from None

    try:
        reply = _cloudflare_text_reply(response.json())
        return _final_user_facing_text(reply, "cloudflare", stage)
    except ProviderOutputSafetyError as error:
        _log_provider_failure("cloudflare", stage, status_code, error)
        raise
    except (AttributeError, TypeError, ValueError) as error:
        _log_provider_failure("cloudflare", stage, status_code, error)
        raise ProviderRateLimitError(
            "cloudflare",
            stage,
            status_code=status_code,
        ) from None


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


def _final_message_content(message, provider="openrouter", stage="text_primary"):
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

    return _final_user_facing_text(final_text, provider, stage)


def _openrouter_text(messages, temperature, token_limit, model, stage):
    response = _openrouter_completion(
        stage,
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=token_limit,
        extra_body={"reasoning": {"exclude": True}},
    )
    return _final_message_content(
        response.choices[0].message,
        provider="openrouter",
        stage=stage,
    )


def _run_text_provider(provider, model, messages, temperature, token_limit, stage):
    """Dispatch only centrally configured supported text adapters."""
    def call_adapter():
        if provider == "openrouter":
            return _openrouter_text(messages, temperature, token_limit, model, stage)
        if provider == "cloudflare":
            if not _cloudflare_text_configured():
                raise ProviderRateLimitError("cloudflare", stage, status_code=503)
            return cloudflare_text(
                messages,
                temperature,
                token_limit,
                model=model,
                stage=stage,
            )
        raise ProviderRateLimitError(provider or "configured", stage, status_code=503)

    return observed_provider_call(provider, model, stage, call_adapter)


def complete_text(messages, temperature=0.3, max_tokens=None):
    token_limit = MAX_TOKENS if max_tokens is None else max_tokens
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
    except ProviderRateLimitError as primary_error:
        if TEXT_FALLBACK_PROVIDER == TEXT_PRIMARY_PROVIDER:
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
        except ProviderRateLimitError as fallback_error:
            retry_after = fallback_error.retry_after
            if retry_after is None:
                retry_after = primary_error.retry_after
            raise ProviderRateLimitError(
                TEXT_FALLBACK_PROVIDER,
                "text_fallback",
                status_code=fallback_error.status_code,
                retry_after=retry_after,
            ) from None


def _vision_result_in_requested_language(prompt, vision_reply):
    if bool(re.search(r"[\u0900-\u097F]", prompt)):
        return _translate_to_hindi(vision_reply)
    return vision_reply


def _nvidia_vision_request(prompt, images, model):
    """Run NVIDIA with a provider-adapter payload for ordered image inputs."""
    response = requests.post(
        "https://integrate.api.nvidia.com/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {NVIDIA_API_KEY}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        json=build_nvidia_vision_payload(model, prompt, images),
        timeout=NVIDIA_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    result = response.json()
    return _vision_result_in_requested_language(
        prompt,
        result["choices"][0]["message"]["content"],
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
    response = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {CLOUDFLARE_API_TOKEN}",
            "Content-Type": "application/json",
        },
        json=build_cloudflare_vision_payload(prompt, images),
        timeout=CLOUDFLARE_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    vision_reply = cloudflare_vision_final_text(response.json())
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
        if provider == "nvidia":
            if stage == "vision_primary" and len(images) == 1:
                image = images[0]
                return nvidia_vision(prompt, image["image_base64"], image["mime_type"])
            return nvidia_vision_many(prompt, images, model)
        if provider == "cloudflare":
            if stage == "vision_fallback" and len(images) == 1:
                image = images[0]
                return cloudflare_vision(prompt, image["image_base64"], image["mime_type"])
            return cloudflare_vision_many(prompt, images, model)
        raise ValueError("Configured vision provider is unavailable.")

    return observed_provider_call(provider, model, stage, call_adapter)


def _complete_vision_images(prompt, images, fallback_images=None):
    """One configured primary attempt followed by one configured fallback."""
    try:
        reply = _run_vision_provider(
            VISION_PRIMARY_PROVIDER,
            VISION_PRIMARY_MODEL,
            prompt,
            images,
            "vision_primary",
        )
        return _final_user_facing_text(
            reply,
            VISION_PRIMARY_PROVIDER,
            "vision_primary",
        )
    except ProviderOutputSafetyError as error:
        _log_provider_failure(VISION_PRIMARY_PROVIDER, "vision_primary", 200, error)
        raise
    except Exception as primary_error:
        _log_provider_failure(
            VISION_PRIMARY_PROVIDER,
            "vision_primary",
            _response_status_code(primary_error),
            primary_error,
        )

    try:
        reply = _run_vision_provider(
            VISION_FALLBACK_PROVIDER,
            VISION_FALLBACK_MODEL,
            prompt,
            fallback_images or images,
            "vision_fallback",
        )
        return _final_user_facing_text(
            reply,
            VISION_FALLBACK_PROVIDER,
            "vision_fallback",
        )
    except ProviderOutputSafetyError as error:
        _log_provider_failure(VISION_FALLBACK_PROVIDER, "vision_fallback", 200, error)
        raise
    except Exception as error:
        _log_provider_failure(
            VISION_FALLBACK_PROVIDER,
            "vision_fallback",
            _response_status_code(error),
            error,
        )
        raise ProviderUnavailableError(
            VISION_FALLBACK_PROVIDER,
            "vision_fallback",
        ) from None


def complete_vision(prompt, image_base64, mime_type, fallback_mime_type=None):
    """Compatibility single-image wrapper around the configured vision chain."""
    primary_images = [{
        "image_base64": image_base64,
        "mime_type": mime_type,
    }]
    fallback_images = [{
        "image_base64": image_base64,
        "mime_type": fallback_mime_type or mime_type,
    }]
    return _complete_vision_images(prompt, primary_images, fallback_images)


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
            ),
        }
        for image in images
    ]


def log_active_ai_config():
    config = get_active_ai_config()
    print("===== ACTIVE AI CONFIG =====")
    for key, value in config.items():
        print(f"{key}: {value}")
    print("============================")
