"""Small, deterministic request analysis for adaptive response presentation.

The provider still writes the answer and chooses supported response components.
This module only supplies a bounded per-turn policy: language/script, intent,
proportional length, tone, and whether visual consideration is warranted.  It
does not manufacture answers, data, links, images, or interactive controls.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable


_ROMAN_HINDI_MARKERS = {
    "aap", "aaj", "abhi", "acha", "achha", "batao", "bhai", "chahiye",
    "hai", "hoga", "kaise", "kyu", "kyun", "mujhe", "nahi", "nahin",
    "par", "se", "ye", "yeh", "karo", "karna", "samjhao", "samajh",
    "wala", "wali", "mein", "mera", "meri", "hum", "tum", "please",
}
_CASUAL_MARKERS = {
    "bhai", "bro", "hey", "hi", "hello", "lol", "thanks", "thx", "yaar",
    "pls", "please", "acha", "achha", "batao", "kya chal", "how's it going",
}
_PROFESSIONAL_MARKERS = {
    "business", "strategy", "proposal", "executive", "stakeholder", "memo",
    "financial implications", "risk assessment", "roadmap", "requirements",
    "implementation plan", "budget", "contract", "policy", "client",
}
_SHORT_MARKERS = re.compile(
    r"\b(?:short|brief|briefly|concise|quick|quickly|tl;?dr|one[- ]liner|"
    r"in one sentence|only answer|just the answer|no explanation|keep it short)\b",
    re.I,
)
_DETAILED_MARKERS = re.compile(
    r"\b(?:detailed|in detail|comprehensive|thorough|deep dive|step[- ]by[- ]step|"
    r"complete analysis|explain fully|with examples|break it down)\b",
    re.I,
)
_NO_VISUAL_MARKERS = re.compile(
    r"\b(?:text only|no images?|without images?|no visual(?:s)?|plain text)\b",
    re.I,
)
_VISUAL_MARKERS = re.compile(
    r"\b(?:compare|comparison|chart|graph|diagram|table|architecture|geograph|"
    r"map|visual(?:ize|isation|ization)?|identify this|design reference|"
    r"statistics?|trend|plot|flowchart)\b",
    re.I,
)
_FOLLOW_UP_MARKERS = re.compile(
    r"\b(?:that|this|it|they|them|above|earlier|previous|again|instead|why|"
    r"what about|and if|continue|follow[- ]?up)\b",
    re.I,
)


@dataclass(frozen=True)
class PresentationProfile:
    """A compact policy passed to the system prompt for one user turn."""

    language: str
    script: str
    tone: str
    intent: str
    length: str
    structure: str
    visual_guidance: str
    context: str
    explicit_constraints: tuple[str, ...] = ()

    @property
    def is_neutral(self) -> bool:
        """Whether the canonical baseline already says everything needed."""
        return (
            self.language == "English"
            and self.script == "Latin script"
            and self.intent == "direct information or conversation"
            and self.length == "the shortest complete answer"
            and self.structure == "plain conversational text"
            and self.visual_guidance.startswith("prefer text;")
            and (
                self.context.startswith("no prior context")
                or self.context.startswith("use relevant recent context")
            )
            and not self.explicit_constraints
        )

    def as_prompt(self) -> str:
        constraints = "; ".join(self.explicit_constraints) or "none detected"
        return (
            "Adaptive presentation policy (soft guidance; explicit user instructions "
            "always win):\n"
            f"- Language/script: {self.language} ({self.script}); preserve natural code-switching "
            "and do not imitate spelling errors.\n"
            f"- Likely objective: {self.intent}; tone: {self.tone}.\n"
            f"- Proportion: {self.length}; default surface: {self.structure}.\n"
            f"- Visuals/components: {self.visual_guidance}. Use a supported component only "
            "when it materially improves this answer and the evidence exists; otherwise use text.\n"
            f"- Context: {self.context}.\n"
            f"- Explicit constraints detected: {constraints}.\n"
            "Do not mention this policy, do not force a template, and do not ask a "
            "follow-up question unless missing information is genuinely required."
        )


def _words(text: str) -> set[str]:
    return {word.lower() for word in re.findall(r"[A-Za-z][A-Za-z'’-]*", text)}


def _language_profile(message: str) -> tuple[str, str]:
    devanagari = len(re.findall(r"[\u0900-\u097F]", message))
    latin = len(re.findall(r"[A-Za-z]", message))
    words = _words(message)
    roman_hindi = len(words & _ROMAN_HINDI_MARKERS)
    if devanagari >= 3 and devanagari >= latin:
        return "Hindi", "Devanagari"
    if devanagari >= 3 and latin:
        return "Hindi-English mix", "mixed scripts"
    if roman_hindi >= 2 and latin:
        return "Roman Hindi/Hinglish", "Latin script"
    if latin:
        return "English", "Latin script"
    return "the user's language", "preserve the supplied script"


def _intent(message: str) -> str:
    lowered = message.lower()
    if re.search(r"\b(?:how do i|how can i|fix|debug|error|bug|not working|issue|problem)\b", lowered):
        return "troubleshooting or execution"
    if re.search(r"\b(?:compare|versus|vs\.?|difference|better|choose|which)\b", lowered):
        return "comparison or decision support"
    if re.search(r"\b(?:calculate|compute|what is|how much|percentage|percent|sum|average)\b", lowered):
        return "factual or numerical answer"
    if re.search(r"\b(?:write|rewrite|draft|create|make|generate|design|plan)\b", lowered):
        return "creation or transformation"
    if re.search(r"\b(?:explain|teach|meaning|why does|simplify|understand)\b", lowered):
        return "explanation or learning"
    if re.search(r"\b(?:hello|hi|hey|thanks|thank you|good morning|namaste)\b", lowered):
        return "casual conversation"
    return "direct information or conversation"


def _constraints(message: str) -> tuple[str, ...]:
    found: list[str] = []
    lowered = message.lower()
    if _SHORT_MARKERS.search(message):
        found.append("keep it short")
    if _DETAILED_MARKERS.search(message):
        found.append("provide useful detail")
    if _NO_VISUAL_MARKERS.search(message):
        found.append("text only")
    if re.search(r"\b(?:no headings?|without headings?)\b", lowered):
        found.append("avoid headings")
    if re.search(r"\b(?:step by step|numbered steps?)\b", lowered):
        found.append("use ordered steps")
    if re.search(r"\b(?:in a table|as a table)\b", lowered):
        found.append("use a table when accurate")
    return tuple(dict.fromkeys(found))


def infer_presentation_profile(
    message: str,
    *,
    history: Iterable[dict] = (),
    response_style: str = "default",
    response_mode: str = "normal",
    think_enabled: bool = False,
    deep_research_enabled: bool = False,
) -> PresentationProfile:
    """Infer bounded presentation guidance without making a provider call."""
    text = str(message or "").strip()
    words = _words(text)
    language, script = _language_profile(text)
    lowered = text.lower()
    constraints = _constraints(text)

    casual_words = words & _CASUAL_MARKERS
    casual_phrase = any(marker in lowered for marker in ("kya chal", "how's it going"))
    if casual_words or casual_phrase or len(text) < 42:
        tone = "natural and conversational"
    elif any(marker in lowered for marker in _PROFESSIONAL_MARKERS):
        tone = "clear and professional"
    else:
        tone = {
            "friendly": "warm and approachable",
            "professional": "polished and professional",
            "technical": "precise and technical",
            "concise": "direct and compact",
        }.get(str(response_style or "default").lower(), "clear and conversational")

    if any(item == "keep it short" for item in constraints):
        length = "brief, complete, and direct"
    elif any(item == "provide useful detail" for item in constraints):
        length = "detailed enough to satisfy the request"
    elif len(text) > 420 or len(words) > 70 or deep_research_enabled or think_enabled:
        length = "appropriately thorough, without padding"
    else:
        length = "the shortest complete answer"

    intent = _intent(text)
    if any(item in constraints for item in ("use ordered steps", "use a table when accurate")):
        structure = "the explicitly requested structure"
    elif intent in {"troubleshooting or execution", "creation or transformation"}:
        structure = "short paragraphs plus steps or code only where useful"
    elif intent in {"comparison or decision support", "factual or numerical answer"}:
        structure = "plain text first; a compact table or calculation only if it clarifies"
    elif len(text) < 80:
        structure = "plain conversational text"
    else:
        structure = "readable paragraphs with selective headings or bullets"

    if any(item == "text only" for item in constraints):
        visual_guidance = "avoid optional visuals and interactive components"
    elif _VISUAL_MARKERS.search(text):
        visual_guidance = "consider a relevant table, chart, diagram, or authorized image"
    else:
        visual_guidance = "prefer text; add visuals only when they materially improve comprehension"

    history_items = [item for item in history if isinstance(item, dict)]
    if history_items and _FOLLOW_UP_MARKERS.search(text):
        context = "resolve references against the recent conversation before asking for repetition"
    elif history_items:
        context = "use relevant recent context, but do not invent memory"
    else:
        context = "no prior context is required unless the request implies one"

    if deep_research_enabled:
        context += "; distinguish verified evidence, inference, and unknowns"
    if response_mode == "fast":
        length += "; favor speed"
    elif response_mode == "smart":
        length += "; include material trade-offs"

    return PresentationProfile(
        language=language,
        script=script,
        tone=tone,
        intent=intent,
        length=length,
        structure=structure,
        visual_guidance=visual_guidance,
        context=context,
        explicit_constraints=constraints,
    )


def presentation_prompt_block(profile: PresentationProfile | None) -> str:
    """Return a compact prompt block, or an empty string when not applicable."""
    return profile.as_prompt().strip() if profile is not None else ""

