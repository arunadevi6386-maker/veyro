"""Bounded, asynchronous, context-aware conversation title generation."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import logging
import re
import threading
import unicodedata
import uuid

from services.model_router import TEXT_FAST
from database import (
    claim_smart_title_generation,
    complete_smart_title_generation,
    get_smart_title_context,
    release_smart_title_claim,
)


TITLE_MESSAGE_LIMIT = 12
TITLE_CONTEXT_CHAR_LIMIT = 2400
TITLE_MESSAGE_CHAR_LIMIT = 360
TITLE_MAX_GENERATIONS = 3
TITLE_CLAIM_TIMEOUT_SECONDS = 120

_GENERIC_OPENERS = frozenset({
    "hello", "hi", "hey", "hello there", "help", "help me", "please help",
    "can you help me", "namaste", "hii", "hiii", "helo", "hello veyro",
    "ek baat batao", "ek bat batao", "kuch batao", "एक बात बताओ", "मदद करो",
    "नमस्ते", "हेलो", "हाय",
})
_GENERIC_TITLES = frozenset({
    "new chat", "general conversation", "help request", "user question",
    "conversation summary", "chat summary", "general help", "quick question",
    "load test provider response", "test provider response", "mock provider response",
})
_FALLBACK_STOPWORDS = frozenset({
    "about", "after", "also", "and", "are", "because", "can", "could", "did",
    "does", "explain", "for", "from", "getting", "have", "help", "how", "into",
    "issue", "me", "my", "now", "please", "should", "tell", "that", "the",
    "them", "this", "what", "when", "where", "which", "with", "would", "you",
    "batao", "hai", "hain", "help", "ka", "kaise", "karun", "ke", "ki", "kya",
    "mein", "mujhe", "nahi", "par", "raha", "samjhao", "se",
})
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="veyro-smart-title")
_pending_lock = threading.Lock()
_pending_jobs = set()
_logger = logging.getLogger("veyro.smart_titles")


def _normalized_text(value):
    text = " ".join(str(value or "").strip().casefold().split())
    text = re.sub(r"[^\w\s]+", " ", text, flags=re.UNICODE)
    return " ".join(text.split())


def is_meaningful_user_message(value):
    normalized = _normalized_text(value)
    if not normalized or normalized in _GENERIC_OPENERS:
        return False
    return len(re.sub(r"[\W_]+", "", normalized, flags=re.UNICODE)) >= 4


def title_generation_eligibility(context):
    """Return why a bounded context is ready, or None when it should wait."""
    if not context or context.get("source") != "automatic":
        return None
    generation_count = int(context.get("generation_count") or 0)
    if generation_count >= TITLE_MAX_GENERATIONS:
        return None
    messages = context.get("messages") or []
    if not messages or context.get("last_message_id") is None:
        return None

    checkpoint = context.get("last_context_message_id")
    relevant = [
        message for message in messages
        if checkpoint is None or int(message["id"]) > int(checkpoint)
    ]
    meaningful_users = [
        message for message in relevant
        if message.get("role") == "user"
        and is_meaningful_user_message(message.get("message"))
    ]
    assistant_count = sum(
        1 for message in relevant
        if message.get("role") == "assistant" and str(message.get("message") or "").strip()
    )
    # One substantial topic turn plus a completed generic opener already gives
    # enough cross-message context. Requiring two substantial user turns made
    # the common "Hello" -> detailed problem flow wait indefinitely.
    if len(meaningful_users) < 1 or assistant_count < 2:
        return None
    if generation_count == 0:
        return "initial"
    if len(relevant) >= 4:
        return "review"
    return None


def _bounded_transcript(context):
    lines = []
    remaining = TITLE_CONTEXT_CHAR_LIMIT
    for message in context.get("messages") or []:
        role = "User" if message.get("role") == "user" else "Veyro"
        content = " ".join(str(message.get("message") or "").split())
        if not content:
            continue
        content = content[:TITLE_MESSAGE_CHAR_LIMIT]
        line = f"{role}: {content}"
        if len(line) > remaining:
            line = line[:remaining]
        if line:
            lines.append(line)
            remaining -= len(line)
        if remaining <= 0:
            break
    return "\n".join(lines)


def build_title_prompt(context, mode):
    current_title = str(context.get("title") or "New Chat")[:80]
    review_instruction = (
        "The current title is shown below. Return KEEP if it still represents the dominant "
        "topic. Replace it only if the conversation has substantially changed topic.\n"
        f"Current title: {current_title}\n\n"
        if mode == "review" else ""
    )
    return [
        {
            "role": "system",
            "content": (
                "Create one concise chat title from the supplied conversation only. "
                "Use the user's dominant language (Hindi, English, or Hinglish). Prefer 3-7 words. "
                "Ignore greetings and generic requests for help. Do not invent details. "
                "Synthesize the topic across messages; never copy one user message verbatim. "
                "Return plain title text only: no quotes, emoji, markdown, labels, or punctuation. "
                "If this is a title review and the main topic has not substantially changed, return KEEP."
            ),
        },
        {
            "role": "user",
            "content": (
                f"{review_instruction}Conversation:\n{_bounded_transcript(context)}"
            ),
        },
    ]


def sanitize_generated_title(value):
    text = str(value or "").strip()
    if not text:
        return None
    first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
    first_line = re.sub(
        r"^(?:title|chat title|conversation title|शीर्षक)\s*[:\-]\s*",
        "", first_line, flags=re.IGNORECASE,
    )
    first_line = first_line.strip("`*_#\"'“”‘’ ").rstrip(".!?। ")
    first_line = " ".join(first_line.split())
    if not first_line or first_line.casefold() == "keep":
        return None
    if "<" in first_line or ">" in first_line or len(first_line) > 80:
        return None
    normalized_title = _normalized_text(first_line)
    if any(
        normalized_title == _normalized_text(generic_title)
        for generic_title in _GENERIC_TITLES
    ):
        return None
    words = first_line.split()
    if len(words) < 2 or len(words) > 9:
        return None
    if any(unicodedata.category(character) in {"So", "Cs"} for character in first_line):
        return None
    return first_line


def _copies_user_message(title, context):
    normalized_title = _normalized_text(title)
    return any(
        normalized_title == _normalized_text(message.get("message"))
        for message in context.get("messages") or []
        if message.get("role") == "user"
    )


def fallback_title_from_context(context):
    """Build one conservative local title when the provider is unavailable.

    This is deliberately a fallback, not a replacement semantic model. It
    uses only meaningful user text, ignores the generic opener, and composes a
    short keyword title rather than copying a message verbatim.
    """
    meaningful = [
        str(message.get("message") or "").strip()
        for message in context.get("messages") or []
        if message.get("role") == "user"
        and is_meaningful_user_message(message.get("message"))
    ]
    if not meaningful:
        return None

    combined = " ".join(meaningful)
    folded = combined.casefold()
    compact = re.sub(r"[^a-z0-9]+", "", folded)
    python_topic = bool(re.search(r"\bpython\b", folded))
    module_missing = (
        "modulenotfounderror" in compact
        or "nomodulenamed" in compact
        or bool(re.search(r"\bmodule\b.{0,24}\bnot\s+found\b", folded))
    )
    installation_topic = bool(re.search(
        r"\b(?:install|installation|installer|pip|package|setup)\w*\b", folded,
    ))
    if python_topic and module_missing and installation_topic:
        return "Python Installation Error"
    if python_topic and module_missing:
        return "Python Module Not Found"

    tokens = []
    seen = set()
    for value in meaningful[-3:]:
        expanded = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", value)
        for token in re.findall(r"[^\W_]+(?:[+#.-][^\W_]+)*", expanded, re.UNICODE):
            normalized = token.casefold().strip("._-+")
            if (
                len(normalized) < 3
                or normalized in _FALLBACK_STOPWORDS
                or normalized.isdigit()
                or normalized in seen
            ):
                continue
            seen.add(normalized)
            tokens.append(token.strip("._-"))
            if len(tokens) == 6:
                break
        if len(tokens) == 6:
            break
    if not tokens:
        return None
    if len(tokens) == 1:
        tokens.append("Discussion")
    candidate = " ".join(
        token if any(character.isupper() for character in token[1:])
        else token[:1].upper() + token[1:]
        for token in tokens
    )
    sanitized = sanitize_generated_title(candidate)
    if sanitized is None or _copies_user_message(sanitized, context):
        return None
    return sanitized


def run_smart_title_generation(user_id, conversation_id, completion):
    """Synchronously execute one claimed job; tests use this without threads."""
    context = get_smart_title_context(
        user_id, conversation_id, message_limit=TITLE_MESSAGE_LIMIT,
    )
    mode = title_generation_eligibility(context)
    if mode is None:
        return {"status": "waiting"}

    now = datetime.now(timezone.utc)
    claim_token = uuid.uuid4().hex
    last_message_id = int(context["last_message_id"])
    claimed = claim_smart_title_generation(
        user_id,
        conversation_id,
        last_message_id,
        claim_token,
        now.isoformat(),
        (now - timedelta(seconds=TITLE_CLAIM_TIMEOUT_SECONDS)).isoformat(),
    )
    if not claimed:
        return {"status": "duplicate"}

    try:
        raw_title = completion(
            build_title_prompt(context, mode),
            temperature=0.1,
            max_tokens=32,
            request_class=TEXT_FAST,
        )
        title = sanitize_generated_title(raw_title)
    except Exception:
        title = None
        _logger.warning(
            "smart_title_provider_failed conversation_id=%s fallback=local",
            conversation_id,
        )

    if title is not None and _copies_user_message(title, context):
        title = None
    if title is None and mode == "initial":
        title = fallback_title_from_context(context)
    if title is not None and title.casefold() == str(context.get("title") or "").casefold():
        title = None

    try:
        applied = complete_smart_title_generation(
            user_id,
            conversation_id,
            last_message_id,
            claim_token,
            title=title,
        )
        if not applied:
            return {"status": "stale", "title": None}
        return {
            "status": "updated" if title is not None else (
                "kept" if mode == "review" else "invalid"
            ),
            "title": title,
        }
    except Exception:
        release_smart_title_claim(user_id, conversation_id, claim_token)
        _logger.warning(
            "smart_title_generation_failed conversation_id=%s error_type=storage",
            conversation_id,
        )
        return {"status": "failed"}


def should_schedule_smart_title(user_id, conversation_id):
    context = get_smart_title_context(
        user_id, conversation_id, message_limit=TITLE_MESSAGE_LIMIT,
    )
    return title_generation_eligibility(context) is not None


def schedule_smart_title_generation(user_id, conversation_id, completion):
    """Submit one eligible job without waiting for provider or persistence work."""
    if not should_schedule_smart_title(user_id, conversation_id):
        return False
    key = (int(user_id), int(conversation_id))
    with _pending_lock:
        if key in _pending_jobs:
            return True
        _pending_jobs.add(key)

    def execute():
        try:
            return run_smart_title_generation(user_id, conversation_id, completion)
        finally:
            with _pending_lock:
                _pending_jobs.discard(key)

    _executor.submit(execute)
    return True
