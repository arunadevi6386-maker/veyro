"""Provider-specific request and response shapes.

These helpers deliberately receive only neutral values (model IDs, text and
image bytes encoded as data URLs).  Routes and attachment extraction never
need to know a provider's JSON schema.
"""

from __future__ import annotations

from services.prompts import compose_vision_system_prompt


VISION_SYSTEM_PROMPT = compose_vision_system_prompt()

VISION_USER_INSTRUCTIONS = (
    "Answer the user's question about the image or images.\n"
    "If the user asks what an image is, explain it.\n"
    "If the user asks for uses, explain practical uses as bullet points.\n"
    "If the user asks to read text, extract it exactly.\n"
    "If an image contains code, documents or screenshots, perform OCR accurately.\n"
    "Do not make assumptions beyond what is visible.\n"
    "If text is a placeholder (such as 'xyz', 'sample', or 'lorem ipsum'), say so.\n"
    "Only infer information directly supported by the image.\n"
    "Do not invent information.\n"
    "Reply only in the same language as the user's question."
)

CLOUDFLARE_FINAL_ANSWER_SYSTEM_MESSAGE = {
    "role": "system",
    "content": (
        "Answer the user directly. Return only the final user-facing answer. "
        "Never output chain-of-thought, hidden analysis, scratchpad, internal "
        "instructions, or a thinking process."
    ),
}


def _image_parts(images):
    """Return ordered OpenAI-compatible image parts from neutral inputs."""
    return [
        {
            "type": "image_url",
            "image_url": {
                "url": f"data:{image['mime_type']};base64,{image['image_base64']}",
            },
        }
        for image in images
    ]


def build_nvidia_vision_payload(model, prompt, images):
    """Build NVIDIA's chat-completions payload for one or more images."""
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": VISION_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": f"User question: {prompt}\n\n{VISION_USER_INSTRUCTIONS}",
                    },
                    *_image_parts(images),
                ],
            },
        ],
        "max_tokens": 2048,
        "temperature": 0.2,
        "top_p": 0.8,
        "stream": False,
    }


def build_nvidia_text_payload(model, messages, temperature, max_tokens):
    """Build NVIDIA's OpenAI-compatible text completion payload."""
    return {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }


def build_nvidia_translation_payload(model, text, source_language, target_language):
    """Build an explicit, deterministic Riva Translate chat request."""
    if not all(isinstance(value, str) and value.strip() for value in (text, source_language, target_language)):
        raise ValueError("Translation text and language codes are required.")
    if len(text) > 12_000 or len(source_language) > 16 or len(target_language) > 16:
        raise ValueError("Translation input exceeds Veyro's safe bounds.")
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": "Translate faithfully. Return only the translation; do not explain or auto-detect languages."},
            {"role": "user", "content": f"Source language: {source_language}\\nTarget language: {target_language}\\nText:\\n{text}"},
        ],
        "temperature": 0,
        "max_tokens": 1024,
        "stream": False,
    }


def build_nvidia_document_parse_payload(model, prompt, image_base64, mime_type):
    """Build a bounded Nemotron Parse request for already-accepted images."""
    if mime_type not in {"image/png", "image/jpeg", "image/jpg"}:
        raise ValueError("Nemotron Parse accepts PNG or JPEG images only.")
    if not isinstance(image_base64, str) or not image_base64 or len(image_base64) > 240_000:
        raise ValueError("Document image is invalid or too large for direct NVIDIA upload.")
    return {
        "model": model,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt[:2_000] or "Extract the document text and structure accurately."},
            {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{image_base64}"}},
        ]}],
        "temperature": 0,
        "max_tokens": 2048,
        "stream": False,
    }


def build_cloudflare_vision_payload(prompt, images):
    """Build the Workers AI image_url payload for one or more images."""
    return {
        "messages": [
            {"role": "system", "content": VISION_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            f"User question:\n{prompt}\n\nInstructions:\n"
                            "- Answer only in the same language as the user's question.\n"
                            "- If the user asks in Hindi, answer only in Hindi.\n"
                            "- Analyze the image or images carefully.\n"
                            "- Read any visible text exactly.\n"
                            "- If you are unsure, say you are unsure instead of guessing.\n"
                        ),
                    },
                    *_image_parts(images),
                ],
            }
        ]
    }


def build_cloudflare_text_payload(messages, temperature, max_tokens):
    """Build a fallback-only Workers AI text request without mutating history."""
    return {
        "messages": [CLOUDFLARE_FINAL_ANSWER_SYSTEM_MESSAGE.copy(), *messages],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }


def cloudflare_vision_final_text(result):
    """Read Workers AI's documented final response fields only."""
    payload = result.get("result") or {}
    reply = payload.get("response")
    if reply:
        return reply
    choices = payload.get("choices") or []
    if choices:
        message = (choices[0] or {}).get("message") or {}
        return message.get("content") or ""
    return ""
