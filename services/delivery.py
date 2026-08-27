"""Deterministic, presentation-level delivery choices for assistant replies."""

from __future__ import annotations

import re

from services.pdf_generation import detect_pdf_intent


_COPY_REQUEST = re.compile(
    r"\b(?:copy(?:able)?|copy\s*(?:kar|kr|paste)|reusable|template|final\s+prompt|"
    r"exact\s+command|message\s+(?:likh|draft)|email\s+draft|copy\s+karne)\b",
    re.IGNORECASE,
)
_LINK_REQUEST = re.compile(
    r"\b(?:link|url|website|web\s*site|official\s+(?:site|website|documentation)|"
    r"documentation|download\s+page|source\s+link)\b",
    re.IGNORECASE,
)
_PROCESSING_QUESTION = re.compile(
    r"\b(?:ocr|vision\s+pipeline|provider|model\s+router|fallback|how\s+(?:did|do)\s+you\s+"
    r"(?:read|process|analyse|analyze))\b",
    re.IGNORECASE,
)
_UNSOLICITED_PROCESSING_SENTENCE = re.compile(
    r"(?is)(?:^|(?<=[.!?])\s+)(?:"
    r"(?:i\s+)?(?:used|did\s+not\s+use|didn't\s+use|did\s+not\s+need|didn't\s+need)\s+ocr"
    r"|ocr\s+(?:was|wasn't|was\s+not)\s+(?:needed|required)"
    r"|(?:the\s+)?vision\s+pipeline[^.!?]*"
    r"|(?:the\s+)?(?:provider|model\s+router|fallback\s+chain)[^.!?]*"
    r")[^.!?]*(?:[.!?]+|$)"
)


def response_delivery_intents(message):
    """Return stable, composable delivery intents in presentation priority order."""
    text = str(message or "")
    intents = []
    if detect_pdf_intent(text):
        intents.append("pdf")
    if _COPY_REQUEST.search(text):
        intents.append("copy")
    if _LINK_REQUEST.search(text):
        intents.append("link")
    return tuple(intents) or ("normal",)


def delivery_instruction(intents):
    """Provider-neutral formatting instruction for the current user request."""
    intents = set(intents or ())
    rules = []
    if "copy" in intents:
        rules.append(
            "The user requested reusable copyable content. Start it with `## Copyable`, "
            "then use concise Markdown headings, paragraphs, or lists where useful. "
            "Do not put prose, prompts, templates, or notes inside a fenced code block; "
            "use fences only for actual source code or commands."
        )
    if "link" in intents:
        rules.append(
            "The user requested a web destination. Include a Markdown link only when the "
            "exact URL is known or verified; never invent a URL."
        )
    return "\n".join(rules)


def suppress_unsolicited_processing_commentary(reply, user_message):
    """Remove implementation narration unless the user explicitly asks for it."""
    text = str(reply or "").strip()
    if not text or _PROCESSING_QUESTION.search(str(user_message or "")):
        return text
    cleaned = _UNSOLICITED_PROCESSING_SENTENCE.sub(" ", text)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned or text
