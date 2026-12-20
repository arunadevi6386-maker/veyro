"""Incremental-safe sentence buffering for Voice Mode AI replies.

Provider deltas remain server-side.  This module emits only bounded,
presentation-clean speech segments after the accumulated provider content has
passed Veyro's existing final-answer safety boundary.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from services.ai import ensure_final_user_facing_text
from services.delivery import suppress_unsolicited_processing_commentary
from services.speech_synthesis import (
    SPEECH_FIRST_CHUNK_MAX_CHARS,
    SpeechSynthesisError,
    prepare_speech_text,
)


# One incremental speakable event must map to one TTS response. Keeping this
# boundary identical to the synthesis planner's first-unit ceiling prevents a
# long sentence from silently becoming two server chunks while the browser is
# waiting for exactly one scheduled buffer.
VOICE_SPEAKABLE_MAX_CHARS = SPEECH_FIRST_CHUNK_MAX_CHARS
_STRONG_TERMINATORS = frozenset("!?\u0964\uff01\uff1f")
_CLOSING_PUNCTUATION = frozenset('"\'\u2019\u201d)]}')
_COMMON_ABBREVIATIONS = frozenset({
    "mr.", "mrs.", "ms.", "dr.", "prof.", "sr.", "jr.", "vs.", "etc.",
    "e.g.", "i.e.", "a.m.", "p.m.", "st.", "no.", "fig.", "inc.",
})
_MEANINGLESS_OPENERS = frozenset({
    "sure.", "certainly.", "absolutely.", "of course.", "great question.",
})


class IncrementalSpeechSafetyError(Exception):
    """The accumulated stream cannot safely be exposed before completion."""


@dataclass(frozen=True)
class SpeakableSegment:
    sequence: int
    text: str


def assert_incremental_user_facing(text):
    """Require the partial stream to be directly safe, without recovery.

    ``ensure_final_user_facing_text`` may recover a trailing ``Final answer``
    section from a completed response that included private reasoning.  That
    recovery is valid for Option B, but the prefix must never be streamed to
    speech, so an incremental candidate must pass unchanged.
    """
    candidate = str(text or "").strip()
    if not candidate:
        return
    try:
        safe = ensure_final_user_facing_text(candidate)
    except Exception as error:
        raise IncrementalSpeechSafetyError() from error
    if safe != candidate:
        raise IncrementalSpeechSafetyError()


def _period_is_sentence_end(text, index, *, final):
    previous = text[index - 1] if index else ""
    following = text[index + 1] if index + 1 < len(text) else ""
    if previous.isdigit() and following.isdigit():
        return False

    prefix = text[:index + 1]
    token_match = re.search(r"(?:[A-Za-z]\.){1,3}$|[A-Za-z]+\.$", prefix)
    token = token_match.group(0).lower() if token_match else ""
    if token in _COMMON_ABBREVIATIONS or re.fullmatch(r"[a-z]\.", token):
        return False

    cursor = index + 1
    while cursor < len(text) and text[cursor] in _CLOSING_PUNCTUATION:
        cursor += 1
    if cursor == len(text):
        return True
    if not text[cursor].isspace():
        return False
    return True


def _natural_boundaries(text, *, final):
    boundaries = []
    in_code_fence = False
    index = 0
    while index < len(text):
        if text.startswith("```", index):
            in_code_fence = not in_code_fence
            index += 3
            continue
        char = text[index]
        if not in_code_fence:
            is_boundary = char in _STRONG_TERMINATORS
            if char == ".":
                is_boundary = _period_is_sentence_end(text, index, final=final)
            if is_boundary:
                end = index + 1
                while end < len(text) and (
                    text[end] in _STRONG_TERMINATORS
                    or text[end] == "."
                    or text[end] in _CLOSING_PUNCTUATION
                ):
                    end += 1
                boundaries.append(end)
                index = end
                continue
        index += 1
    return boundaries


def _bounded_semantic_cut(text, max_chars):
    if len(text) <= max_chars:
        return None
    prefix = text[:max_chars]
    fence_index = prefix.rfind("```")
    if fence_index >= 0 and prefix.count("```") % 2:
        return None
    for pattern in (r"[;:\u2014,]\s+", r"\s+"):
        matches = list(re.finditer(pattern, prefix))
        if matches:
            cut = matches[-1].end()
            if cut >= max(40, max_chars // 2):
                return cut
    # Hold an unfinished exceptional token instead of cutting through a word or
    # mixed-script phonetic unit. ``finish`` will emit it intact.
    return None


def _speech_clean(raw, user_message):
    cleaned = suppress_unsolicited_processing_commentary(raw, user_message)
    if not cleaned:
        return ""
    try:
        return prepare_speech_text(cleaned)
    except SpeechSynthesisError:
        return ""


class SpeakableSentenceBuffer:
    """Turn fragmented provider content into ordered bounded speech segments."""

    def __init__(self, user_message="", max_chars=VOICE_SPEAKABLE_MAX_CHARS):
        self.user_message = str(user_message or "")
        self.max_chars = max(80, min(int(max_chars), VOICE_SPEAKABLE_MAX_CHARS))
        self._all_text = ""
        self._pending = ""
        self._next_sequence = 0

    @property
    def full_text(self):
        return self._all_text

    @property
    def emitted_count(self):
        return self._next_sequence

    def feed(self, delta):
        if not isinstance(delta, str) or not delta:
            return ()
        self._all_text += delta
        assert_incremental_user_facing(self._all_text)
        self._pending += delta
        return self._drain(final=False)

    def finish(self):
        assert_incremental_user_facing(self._all_text)
        return self._drain(final=True)

    def _drain(self, *, final):
        emitted = []
        while self._pending:
            # Do not release an opening comma-delimited fragment as its own TTS
            # request. Waiting for the natural sentence boundary avoids a
            # provider prosody reset in the middle of one spoken thought.
            cut = None
            for boundary in _natural_boundaries(self._pending, final=final):
                if cut is not None:
                    break
                prepared = _speech_clean(self._pending[:boundary], self.user_message)
                if len(prepared) >= 4 and not re.fullmatch(r"\d+[.)]?", prepared):
                    cut = boundary
                    break
            if cut is None:
                cut = _bounded_semantic_cut(self._pending, self.max_chars)
            if cut is None and final:
                cut = len(self._pending)
            if cut is None:
                break

            raw = self._pending[:cut]
            self._pending = self._pending[cut:].lstrip()
            prepared = _speech_clean(raw, self.user_message)
            if not prepared:
                continue
            if self._next_sequence == 0 and prepared.lower() in _MEANINGLESS_OPENERS:
                continue
            if len(prepared) > self.max_chars:
                # The raw boundary can contain markdown that expands to a code
                # description. Keep provider input bounded without truncation.
                words = prepared.split()
                current = ""
                pieces = []
                for word in words:
                    candidate = f"{current} {word}".strip()
                    if current and len(candidate) > self.max_chars:
                        pieces.append(current)
                        current = word
                    else:
                        current = candidate
                if current:
                    pieces.append(current)
            else:
                pieces = [prepared]
            for piece in pieces:
                emitted.append(SpeakableSegment(self._next_sequence, piece))
                self._next_sequence += 1
        return tuple(emitted)
