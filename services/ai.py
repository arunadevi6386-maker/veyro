"""
Day 3: AI provider abstraction / router.

Application routes call complete_text / complete_vision.
Provider SDKs and fallback stay here so /ask does not need rewriting
when a future model is evaluated.

Active path (unchanged from pre-Day-3 behavior):
- text: OpenRouter TEXT_MODEL
- vision: NVIDIA primary, Cloudflare fallback
"""

from __future__ import annotations

import base64
import io
import os
import re

import requests
from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image, ImageOps, UnidentifiedImageError

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
CLOUDFLARE_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
CLOUDFLARE_API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")
CLOUDFLARE_VISION_MODEL = "@cf/meta/llama-4-scout-17b-16e-instruct"

TEXT_MODEL = os.getenv(
    "TEXT_MODEL",
    "openrouter/free",
)
MAX_TOKENS = int(os.getenv("OPENROUTER_MAX_TOKENS", "512"))
VISION_MODEL = "qwen/qwen2.5-vl-72b-instruct"
NVIDIA_VISION_MODEL = "meta/llama-3.2-90b-vision-instruct"
# Procfile is `web: gunicorn app:app` with no --timeout, so Gunicorn
# uses its default worker timeout of 30 seconds. Provider waits must
# fit sequentially (NVIDIA then Cloudflare) with leftover margin for
# image prep and response handling.
GUNICORN_WORKER_TIMEOUT_SECONDS = 30
NVIDIA_TIMEOUT_SECONDS = 12
CLOUDFLARE_TIMEOUT_SECONDS = 12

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
        "provider": "openrouter",
        "model": TEXT_MODEL,
        "capabilities": ("text", "chat", "context"),
        "role": "active",
    },
    "vision_primary": {
        "provider": "nvidia",
        "model": NVIDIA_VISION_MODEL,
        "capabilities": ("vision", "ocr"),
        "role": "active",
    },
    "vision_fallback": {
        "provider": "cloudflare",
        "model": CLOUDFLARE_VISION_MODEL,
        "capabilities": ("vision",),
        "role": "fallback",
    },
    "vision_openrouter_unused": {
        "provider": "openrouter",
        "model": VISION_MODEL,
        "capabilities": ("vision",),
        "role": "registered_unused",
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
            "supports": ["vision"],
        },
    }


def get_active_ai_config():
    """Safe metadata only — never includes secrets."""
    caps = provider_capabilities()
    return {
        "text_provider": "openrouter",
        "text_model": TEXT_MODEL,
        "max_tokens": MAX_TOKENS,
        "vision_primary_provider": "nvidia",
        "vision_primary_model": NVIDIA_VISION_MODEL,
        "vision_fallback_provider": "cloudflare",
        "vision_fallback_model": CLOUDFLARE_VISION_MODEL,
        "openrouter": "PRESENT" if caps["openrouter"]["configured"] else "MISSING",
        "nvidia": "PRESENT" if caps["nvidia"]["configured"] else "MISSING",
        "cloudflare": "PRESENT" if caps["cloudflare"]["configured"] else "MISSING",
    }


def _translate_to_hindi(vision_reply):
    translate_response = openrouter_client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "Translate the following text into natural Hindi. "
                    "Do not add, remove, or change any information."
                ),
            },
            {
                "role": "user",
                "content": vision_reply,
            },
        ],
        temperature=0,
        extra_body={"reasoning": {"exclude": True}},
    )
    return _final_message_content(translate_response.choices[0].message)


def _final_message_content(message):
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

    if not final_text:
        raise ValueError("OpenRouter returned an empty final response.")

    return final_text


def complete_text(messages, temperature=0.3, max_tokens=None):
    response = openrouter_client.chat.completions.create(
        model=TEXT_MODEL,
        messages=messages,
        temperature=temperature,
        max_tokens=MAX_TOKENS if max_tokens is None else max_tokens,
        extra_body={"reasoning": {"exclude": True}},
    )
    return _final_message_content(response.choices[0].message)


def nvidia_vision(prompt, image_base64, mime_type):
    print("######## NVIDIA FUNCTION ENTERED ########")

    url = "https://integrate.api.nvidia.com/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {NVIDIA_API_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    payload = {
        "model": NVIDIA_VISION_MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an advanced vision AI assistant. "
                    "Understand both the user's question and the uploaded image. "
                    "If the user asks about the image, answer normally. "
                    "If the user asks to read text, perform OCR accurately. "
                    "If the user asks about objects, logos, products or designs, explain them and their uses. "
                    "Never invent information. "
                    "Reply in the same language as the user's question."
                ),
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            f"User question: {prompt}\n\n"
                            "Answer the user's question about the image.\n"
                            "If the user asks what the image is, explain it.\n"
                            "If the user asks for its uses, explain its uses.\n"
                            "If the user asks about the purpose or uses of an object, logo, product or design, answer that question directly.\n"
                            "Do not only describe the image.\n"
                            "Give practical uses as bullet points whenever the user asks for uses.\n"
                            "If the user asks to read text, extract the text exactly.\n"
                            "If the image contains code, documents or screenshots, perform OCR accurately.\n"
                            "Do not make assumptions beyond what is visible in the image.\n"
                            "If any text is a placeholder (such as 'xyz', 'sample', or 'lorem ipsum'), clearly mention that it is placeholder text.\n"
                            "Only infer information that is directly supported by the image.\n"
                            "Do not invent information.\n"
                            "Reply only in the same language as the user's question."
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{image_base64}"
                        },
                    },
                ],
            },
        ],
        "max_tokens": 2048,
        "temperature": 0.2,
        "top_p": 0.8,
        "stream": False,
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=NVIDIA_TIMEOUT_SECONDS,
    )

    print("STATUS CODE:", response.status_code)
    print("========== NVIDIA RESPONSE ==========")
    print("bytes:", len(response.content or b""))
    print("=====================================")

    response.raise_for_status()

    result = response.json()
    vision_reply = result["choices"][0]["message"]["content"]

    is_hindi = bool(re.search(r"[\u0900-\u097F]", prompt))

    if is_hindi:
        return _translate_to_hindi(vision_reply)

    return vision_reply


def _cloudflare_vision_payload(prompt, image_base64, mime_type):
    """Workers AI Llama 4 Scout accepts image_url, not Anthropic image.source."""
    return {
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": f"""
User question:
{prompt}

Instructions:
- Answer only in the same language as the user's question.
- If the user asks in Hindi, answer only in Hindi.
- Analyze the image carefully.
- Read any visible text exactly.
- If you are unsure, say you are unsure instead of guessing.
""",
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{image_base64}",
                        },
                    },
                ],
            }
        ]
    }


def _cloudflare_vision_reply(result):
    payload = result.get("result") or {}
    reply = payload.get("response")
    if reply:
        return reply
    choices = payload.get("choices") or []
    if choices:
        message = (choices[0] or {}).get("message") or {}
        return message.get("content") or ""
    return ""


def cloudflare_vision(prompt, image_base64, mime_type):
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{CLOUDFLARE_ACCOUNT_ID}/ai/run/{CLOUDFLARE_VISION_MODEL}"
    )

    headers = {
        "Authorization": f"Bearer {CLOUDFLARE_API_TOKEN}",
        "Content-Type": "application/json",
    }

    payload = _cloudflare_vision_payload(prompt, image_base64, mime_type)

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=CLOUDFLARE_TIMEOUT_SECONDS,
    )

    print("STATUS CODE:", response.status_code)
    print("========== CLOUDFLARE VISION RESPONSE ==========")
    print("bytes:", len(response.content or b""))
    print("body_trunc:", (response.text or "")[:500])
    print("=================================================")

    response.raise_for_status()

    result = response.json()

    vision_reply = _cloudflare_vision_reply(result)

    if not vision_reply:
        raise ValueError("Cloudflare Vision returned an empty response.")

    is_hindi = bool(re.search(r"[\u0900-\u097F]", prompt))

    if is_hindi:
        return _translate_to_hindi(vision_reply)

    return vision_reply


def complete_vision(prompt, image_base64, mime_type, fallback_mime_type=None):
    """NVIDIA primary, Cloudflare fallback. Same order as the previous /ask path."""
    try:
        return nvidia_vision(prompt, image_base64, mime_type)
    except Exception as vision_error:
        print("========== NVIDIA VISION FAILED ==========")
        print("ERROR TYPE:", type(vision_error).__name__)
        print("==========================================")
        print("######## TRYING CLOUDFLARE VISION ########")
        reply = cloudflare_vision(
            prompt,
            image_base64,
            fallback_mime_type or mime_type,
        )
        print("######## CLOUDFLARE VISION SUCCESS ########")
        return reply


def log_active_ai_config():
    config = get_active_ai_config()
    print("===== ACTIVE AI CONFIG =====")
    for key, value in config.items():
        print(f"{key}: {value}")
    print("============================")
