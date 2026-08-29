"""Task-aware prompt enhancement for the composer.

This module owns prompt-generation validation and instructions only.  Model
selection remains in :mod:`services.model_router` and network calls remain in
``services.ai`` so the browser never learns provider details.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from services.input_protection import MAX_MESSAGE_CHARS
from services.prompts import (
    VEYRO_CHILD_SAFETY,
    VEYRO_SAFETY_POLICY,
    VEYRO_SEXUAL_SAFETY,
)


MAX_PROMPT_GENERATION_CHARS = MAX_MESSAGE_CHARS
MIN_MEANINGFUL_WORDS = 3
MIN_MEANINGFUL_CHARS = 12

# These are intent signals, not an exhaustive blocklist.  The word-count and
# useful-token checks below keep this small set from rejecting normal work.
_CASUAL_PHRASES = frozenset({
    "hello", "hi", "hey", "hi bro", "hello bro", "ok", "okay", "yes",
    "no", "thanks", "thank you", "thx", "bye", "good morning",
    "good night", "how are you", "kya haal hai", "kaise ho", "bye bhai",
    "ok thanks", "theek hai", "haan", "nahi",
})
_WORD_RE = re.compile(r"[^\W_]+", re.UNICODE)
_SPACE_RE = re.compile(r"\s+")


class PromptGenerationValidationError(ValueError):
    """A safe validation failure which must not call an AI provider."""

    code = "invalid_prompt_input"
    message = "Add a little more detail to generate a useful prompt."

    def __init__(self, message=None, code=None):
        super().__init__(message or self.message)
        self.message = message or self.message
        self.code = code or self.code


@dataclass(frozen=True)
class PromptGenerationRequest:
    text: str
    task_family: str
    mode: str
    response_mode: str


def _normalise_text(value):
    if not isinstance(value, str):
        raise PromptGenerationValidationError("Enter a prompt idea first.")
    # Keep Unicode language content while rejecting control characters that
    # cannot contribute to a useful composer prompt.
    return _SPACE_RE.sub(" ", "".join(
        character for character in value if character.isprintable() or character.isspace()
    )).strip()


def _casual_key(text):
    return re.sub(r"[^\w\s]", "", text.casefold(), flags=re.UNICODE).strip()


def validate_prompt_generation_input(value):
    """Return bounded useful input or raise before an expensive model call."""
    text = _normalise_text(value)
    if not text:
        raise PromptGenerationValidationError("Enter a prompt idea first.")
    if len(text) > MAX_PROMPT_GENERATION_CHARS:
        raise PromptGenerationValidationError(
            "That prompt idea is too long. Please keep it under 8,000 characters.",
            "prompt_input_too_long",
        )

    words = _WORD_RE.findall(text)
    if (
        _casual_key(text) in _CASUAL_PHRASES
        or len(words) < MIN_MEANINGFUL_WORDS
        # Spaces can be meaningful separators in a short task.  This retains
        # the deliberately valid baseline "fix login bug" (13 characters).
        or len(text) < MIN_MEANINGFUL_CHARS
    ):
        raise PromptGenerationValidationError()
    return text


def detect_task_family(text, mode="", response_mode=""):
    """Classify only enough to select helpful, non-invented prompt guidance."""
    selected_mode = str(mode or "").strip().casefold()
    selected_response_mode = str(response_mode or "").strip().casefold()
    if selected_mode in {"image", "generate_image", "image_generation"}:
        return "image"
    if selected_mode in {"video", "video_with_voice", "generate_video", "video_generation"}:
        return "video"
    if selected_mode in {"think", "reasoning", "deep_reasoning"} or selected_response_mode == "smart":
        return "reasoning"
    if selected_mode in {"deep_research", "research"}:
        return "research"

    lowered = text.casefold()
    if re.search(r"\b(research|compare|sources?|citations?|latest|evidence|study|studies)\b", lowered):
        return "research"
    if re.search(r"\b(code|coding|bug|debug|api|app|website|webpage|login|database|python|javascript|react|css|html)\b", lowered):
        return "coding"
    if re.search(r"\b(write|draft|email|article|blog|caption|copy|rewrite|letter|script)\b", lowered):
        return "writing"
    return "general"


_FAMILY_GUIDANCE = {
    "coding": "Organize relevant project context, objective, preservation requirements, UI/UX, responsive behavior, edge cases, tests, and expected implementation output. Never assume a framework or technology that was not supplied.",
    "reasoning": "Organize the actual problem, context, constraints, assumptions to verify, alternatives or tradeoffs, and desired conclusion. Request a concise reasoning summary, never hidden chain-of-thought.",
    "research": "Organize research objective, scope, any user-provided timeframe, evidence needs, reliable-source cross-checking, uncertainty/conflicts, citations, and structured findings. Do not invent a timeframe.",
    "image": "Organize the supplied visual intent into subject, environment, composition, framing, lighting, mood, style, perspective, and any supplied aspect ratio. Do not invent brands, people, places, or style references.",
    "video": "Organize the supplied scene into subject, action, motion, camera movement, pacing, environment, lighting, continuity, and only user-supplied duration or audio details.",
    "writing": "Organize purpose, audience, tone, format, supplied length, key points, and constraints without adding unsupported facts.",
    "general": "Organize objective, relevant context, constraints, and the expected result. Keep simple requests concise.",
}


def build_prompt_generation_messages(text, mode="", response_mode=""):
    """Build provider-neutral messages for a faithful, task-aware enhancement."""
    clean_text = validate_prompt_generation_input(text)
    family = detect_task_family(clean_text, mode, response_mode)
    system = f"""You improve a user's rough request into one strong, usable prompt.
Return only the improved prompt, with no preamble, explanation, markdown fence, or hidden reasoning.
Task family: {family}.
{_FAMILY_GUIDANCE[family]}
Preserve every supplied name, number, language, technology, dimension, date, limit, tone, platform, and exact requirement. Do not invent important facts or turn a disallowed harmful request into a more effective one. Keep the user's intended language when practical; do not blindly translate Hinglish or Roman Hindi. If the request is already detailed, improve only what helps and avoid generic filler, duplicated requirements, and needless headings.

Apply Veyro's existing safety rules while generating the prompt:
{VEYRO_SAFETY_POLICY.strip()}
{VEYRO_CHILD_SAFETY.strip()}
{VEYRO_SEXUAL_SAFETY.strip()}"""
    return PromptGenerationRequest(
        text=clean_text,
        task_family=family,
        mode=str(mode or "").strip()[:40],
        response_mode=str(response_mode or "").strip()[:40],
    ), [
        {"role": "system", "content": system},
        {"role": "user", "content": clean_text},
    ]
