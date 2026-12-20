"""Focused safety, provider, route, and frontend contracts for Voice Mode streaming."""

import json
from pathlib import Path
from types import SimpleNamespace
import uuid
from unittest.mock import Mock, patch

import pytest

import services.ai as ai
import app as app_module
from app import app
from database import create_conversation, create_user, delete_user, get_user_by_email, load_messages
from services.ai import ProviderStreamingUnsupported, ProviderTextStream
from services.provider_errors import ProviderUnavailableError
from services.speech_synthesis import split_speech_text
from services.voice_streaming import (
    IncrementalSpeechSafetyError,
    SpeakableSentenceBuffer,
    VOICE_SPEAKABLE_MAX_CHARS,
)
ROOT = Path(__file__).resolve().parents[1]
COMPOSER = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
VOICE = (ROOT / "static" / "voice_mode.js").read_text(encoding="utf-8")


def segment_text(deltas):
    buffer = SpeakableSentenceBuffer(user_message="Explain this")
    segments = []
    for delta in deltas:
        segments.extend(buffer.feed(delta))
    segments.extend(buffer.finish())
    return [segment.text for segment in segments]


def parse_ndjson(response):
    return [json.loads(line) for line in response.get_data(as_text=True).splitlines() if line]


def test_fragmented_deltas_emit_only_complete_ordered_sentences():
    buffer = SpeakableSentenceBuffer()
    assert buffer.feed("The first sen") == ()
    first = buffer.feed("tence is ready. The second")
    assert [(item.sequence, item.text) for item in first] == [(0, "The first sentence is ready.")]
    assert [(item.sequence, item.text) for item in buffer.finish()] == [(1, "The second")]


@pytest.mark.parametrize("reply", [
    "Hi! How can I help you?",
    "Hello.",
    "Yes, I can help with that.",
    "Namaste! Main aapki madad kar sakta hoon.",
])
def test_normal_short_replies_always_emit_sequence_zero(reply):
    buffer = SpeakableSentenceBuffer(user_message="Hi")
    segments = [*buffer.feed(reply), *buffer.finish()]
    assert segments
    assert segments[0].sequence == 0
    assert " ".join(segment.text for segment in segments)


def test_unicode_boundaries_and_common_abbreviations_are_semantic():
    assert segment_text(["Ask Dr.", " Rao tomorrow. Then leave!"]) == [
        "Ask Dr. Rao tomorrow.",
        "Then leave!",
    ]
    assert segment_text(["पहला वाक्य। दूसरा वाक्य！ तीसरा？"]) == [
        "पहला वाक्य।",
        "दूसरा वाक्य！",
        "तीसरा？",
    ]


def test_markdown_and_code_fences_are_prepared_for_speech():
    spoken = segment_text(["**Important:** read [the guide](https://example.com). ",
                           "```python\nprint('secret.')\n```\nDone."])
    joined = " ".join(spoken)
    assert "**" not in joined
    assert "[" not in joined and "](" not in joined
    assert "```" not in joined
    assert "print(" not in joined
    assert "Important" in joined and "Done" in joined


@pytest.mark.parametrize("unsafe", [
    "Analysis: hidden chain of thought.",
    "<think>private reasoning</think> Final answer: safe",
    "System prompt instructions are private.",
])
def test_unsafe_incremental_content_never_becomes_speakable(unsafe):
    with pytest.raises(IncrementalSpeechSafetyError):
        SpeakableSentenceBuffer().feed(unsafe)


def test_segments_are_bounded_without_truncating_the_answer():
    text = ("A long but safe clause, " * 30) + "complete."
    spoken = segment_text([text])
    assert all(0 < len(item) <= VOICE_SPEAKABLE_MAX_CHARS for item in spoken)
    assert "complete." in " ".join(spoken)


@pytest.mark.parametrize("text", [
    ("This deliberately long English sentence keeps every streamed segment aligned " * 8).strip() + ".",
    ("यह लंबा हिंदी वाक्य स्वाभाविक बोलने के लिए सही सीमा में रहता है और " * 8).strip() + "।",
    ("Veyro ka long Hinglish response technical vocabulary ko preserve karke natural flow rakhta hai aur " * 8).strip() + ".",
])
def test_each_incremental_segment_maps_to_one_tts_chunk(text):
    spoken = segment_text([text])
    assert len(spoken) > 1
    assert all(len(split_speech_text(segment).chunks) == 1 for segment in spoken)


def test_first_sentence_keeps_its_clause_context_for_one_natural_tts_request():
    text = (
        "AI learns patterns from examples and feedback, then applies those patterns to make "
        "useful predictions in new situations without exposing internal reasoning."
    )
    buffer = SpeakableSentenceBuffer()
    emitted = [*buffer.feed(text), *buffer.finish()]
    assert [(item.sequence, item.text) for item in emitted] == [(0, text)]


def test_opening_clause_waits_for_its_sentence_terminator_to_preserve_prosody():
    buffer = SpeakableSentenceBuffer()
    early = buffer.feed(
        "Python checks the active environment before importing a package, "
    )
    assert early == ()
    assert [(item.sequence, item.text) for item in buffer.feed(
        "so verify the interpreter and reinstall the missing module."
    )] == [(0, (
        "Python checks the active environment before importing a package, "
        "so verify the interpreter and reinstall the missing module."
    ))]


@pytest.mark.parametrize("text", [
    "यह जवाब स्वाभाविक रूप से पूरा बोला जाएगा, फिर अगला वाक्य शुरू होगा।",
    "Aaj हम Hindi aur English ko एक ही natural sentence में बोलेंगे।",
])
def test_hindi_and_hinglish_sentence_boundaries_are_not_split_at_commas(text):
    assert segment_text([text[:18], text[18:]]) == [text]


def test_exceptional_long_token_is_never_cut_mid_word():
    token = "अ" * (VOICE_SPEAKABLE_MAX_CHARS + 25)
    assert segment_text([token]) == [token]


def test_tiny_opening_clause_waits_for_more_context():
    buffer = SpeakableSentenceBuffer()
    assert buffer.feed("Yes, ") == ()
    emitted = buffer.feed("the environment is using a different Python interpreter.")
    assert emitted[0].sequence == 0
    assert emitted[0].text == "Yes, the environment is using a different Python interpreter."


def test_opening_clause_never_cuts_inside_a_code_fence():
    buffer = SpeakableSentenceBuffer()
    assert buffer.feed("```python\nvalue = function(alpha, beta)\n") == ()


def test_meaningless_voice_opener_is_not_spoken_as_sequence_zero():
    spoken = segment_text(["Sure. AI learns patterns from examples."])
    assert spoken == ["AI learns patterns from examples."]


def test_openrouter_stream_exposes_content_but_not_reasoning_metadata(monkeypatch):
    chunks = [
        SimpleNamespace(choices=[SimpleNamespace(finish_reason=None, delta=SimpleNamespace(
            content="Safe answer. ", reasoning="private",
        ))]),
        SimpleNamespace(choices=[SimpleNamespace(finish_reason=None, delta=SimpleNamespace(
            content=[{"type": "output_text", "text": "More."}], reasoning="private",
        ))]),
    ]
    chunks.append(SimpleNamespace(choices=[SimpleNamespace(
        finish_reason="stop", delta=SimpleNamespace(content=None),
    )]))
    stream = iter(chunks)
    monkeypatch.setattr(ai, "_openrouter_completion", lambda *_args, **_kwargs: stream)
    assert list(ai._openrouter_text_deltas([], 0.3, 50, "openrouter/free", "text_general")) == [
        "Safe answer. ", "More.",
    ]


def test_gemini_stream_excludes_thought_parts(monkeypatch):
    class FakeResponse:
        status_code = 200

        def iter_lines(self, chunk_size=None, decode_unicode=False):
            assert chunk_size == 1
            assert decode_unicode is True
            yield 'data: {"candidates":[{"finishReason":"STOP","content":{"parts":[{"thought":true,"text":"private"},{"text":"Visible."}]}}]}'

        def close(self):
            self.closed = True

    response = FakeResponse()
    monkeypatch.setattr(ai, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(ai.requests, "post", lambda *_args, **_kwargs: response)
    assert list(ai._gemini_text_deltas([], 0.3, 50, "gemini-test", "text_general")) == ["Visible."]
    assert response.closed is True


def test_stream_text_keeps_unverified_providers_on_option_b(monkeypatch):
    monkeypatch.setattr(ai._MODEL_ROUTER, "route", lambda _stage: [
        SimpleNamespace(provider="cloudflare", model="model"),
    ])
    with pytest.raises(ProviderStreamingUnsupported):
        ai.stream_text([{"role": "user", "content": "hello"}])


def test_latency_budget_skips_dynamic_alias_and_uses_one_fixed_fallback(monkeypatch):
    candidates = [
        SimpleNamespace(provider="gemini", model="primary-fast"),
        SimpleNamespace(provider="openrouter", model="openrouter/free"),
        SimpleNamespace(provider="openrouter", model="fixed-fast"),
    ]
    monkeypatch.setattr(ai._MODEL_ROUTER, "route", lambda _stage: candidates)
    monkeypatch.setattr(ai._MODEL_ROUTER.cooldown, "record_transient_failure", lambda *_args: None)
    monkeypatch.setattr(ai._MODEL_ROUTER.cooldown, "record_success", lambda *_args: None)
    calls = []

    def gemini(*_args, **kwargs):
        calls.append(("gemini", kwargs["first_token_timeout_seconds"]))
        raise ProviderUnavailableError("gemini", ai.TEXT_FAST)

    def openrouter(*args, **kwargs):
        calls.append((args[3], kwargs["first_token_timeout_seconds"]))
        return iter(["Fallback answer."])

    monkeypatch.setattr(ai, "_gemini_text_deltas", gemini)
    monkeypatch.setattr(ai, "_openrouter_text_deltas", openrouter)
    stream = ai.stream_text(
        [{"role": "user", "content": "hello"}],
        request_class=ai.TEXT_FAST,
        voice_latency_budget=True,
    )
    assert list(stream.deltas) == ["Fallback answer."]
    assert calls == [
        ("gemini", ai.VOICE_AI_FIRST_TOKEN_TIMEOUT_SECONDS),
        ("fixed-fast", ai.VOICE_AI_FALLBACK_TTFT_TIMEOUT_SECONDS),
    ]
    assert stream.metadata == {
        "attempts": 2,
        "provider": "openrouter",
        "model": "fixed-fast",
        "fallback_used": True,
    }


def test_latency_budget_never_switches_provider_after_content(monkeypatch):
    candidates = [
        SimpleNamespace(provider="gemini", model="primary-fast"),
        SimpleNamespace(provider="openrouter", model="fixed-fast"),
    ]
    monkeypatch.setattr(ai._MODEL_ROUTER, "route", lambda _stage: candidates)
    monkeypatch.setattr(ai._MODEL_ROUTER.cooldown, "record_transient_failure", lambda *_args: None)
    fallback = Mock()

    def partial(*_args, **_kwargs):
        yield "Partial content"
        raise ProviderUnavailableError("gemini", ai.TEXT_FAST)

    monkeypatch.setattr(ai, "_gemini_text_deltas", partial)
    monkeypatch.setattr(ai, "_openrouter_text_deltas", fallback)
    stream = ai.stream_text(
        [{"role": "user", "content": "hello"}],
        request_class=ai.TEXT_FAST,
        voice_latency_budget=True,
    )
    with pytest.raises(ProviderUnavailableError):
        list(stream.deltas)
    fallback.assert_not_called()


def test_fast_voice_prompt_is_compact_without_mutating_typed_messages():
    original = [{"role": "system", "content": "x" * 10_000}, {"role": "user", "content": "Hi"}]
    styled = app_module._voice_styled_messages(original, compact=True)
    assert styled[0]["content"] == app_module._VOICE_FAST_SYSTEM_PROMPT
    assert len(styled[0]["content"]) < 500
    assert original[0]["content"] == "x" * 10_000


@pytest.fixture
def voice_client():
    client = app.test_client()
    suffix = uuid.uuid4().hex[:12]
    email = f"voice-stream-{suffix}@example.com"
    create_user(f"voice{suffix}", email, "test-pass-123")
    user = get_user_by_email(email)
    conversation_id = create_conversation(user["id"], "Voice stream")
    with client.session_transaction() as session:
        session["user_id"] = user["id"]
        session["role"] = "user"
        session["conversation_id"] = conversation_id
    try:
        yield client, conversation_id
    finally:
        delete_user(user["id"])


def test_voice_route_streams_speakable_before_final_and_persists_exactly_once(voice_client):
    client, conversation_id = voice_client

    def deltas():
        yield "First safe sentence. "
        yield "Second safe sentence."

    with patch("app.stream_text", return_value=ProviderTextStream("test", "test", deltas())):
        response = client.post("/ask", data={"message": "Explain dependency injection", "voice_stream": "true"})
        events = parse_ndjson(response)

    assert response.status_code == 200
    assert response.content_type.startswith("application/x-ndjson")
    types = [event["type"] for event in events]
    assert types[0] == "accepted"
    assert types.count("content_started") == 1
    assert types.count("speakable") == 2
    assert types.count("final") == 1
    assert types.index("speakable") < types.index("final")
    assert [event["sequence"] for event in events if event["type"] == "speakable"] == [0, 1]
    assert "provider" not in json.dumps(events)
    assert events[-1]["voice_streamed_speech"] is True
    rows = load_messages(conversation_id)
    assert [(row[0], row[1]) for row in rows] == [
        ("user", "Explain dependency injection"),
        ("assistant", "First safe sentence. Second safe sentence."),
    ]


def test_voice_debug_opt_in_exposes_provider_timing_without_changing_answer(voice_client):
    client, _conversation_id = voice_client
    provider_stream = ProviderTextStream(
        "gemini", "fast-model", iter(["Debug answer."]),
        {"attempts": 1, "provider": "gemini", "model": "fast-model", "fallback_used": False},
    )
    with patch("app.stream_text", return_value=provider_stream):
        events = parse_ndjson(client.post("/ask", data={
            "message": "Debug this turn",
            "voice_stream": "true",
            "voice_debug": "true",
            "voice_correlation_id": "voice-stream-correlation-12345678",
        }))
    assert events[0]["correlation_id"] == "voice-stream-correlation-12345678"
    assert [event["type"] for event in events].count("provider_started") == 1
    content = next(event for event in events if event["type"] == "content_started")
    assert content["provider"] == "gemini"
    assert content["model"] == "fast-model"
    assert content["provider_attempts"] == 1
    assert isinstance(content["ai_ttft_ms"], int)


def test_voice_stream_rejects_invalid_correlation_without_provider_call(voice_client):
    client, _conversation_id = voice_client
    with patch("app.stream_text") as stream:
        response = client.post("/ask", data={
            "message": "Do not route this",
            "voice_stream": "true",
            "voice_correlation_id": "invalid correlation value",
        })
    assert response.status_code == 400
    assert response.get_json()["error_code"] == "invalid_voice_correlation"
    stream.assert_not_called()


def test_ordinary_voice_uses_fast_route_while_typed_normal_stays_general(voice_client):
    client, _conversation_id = voice_client

    with patch("app.stream_text", return_value=ProviderTextStream("test", "test", iter(["Fast answer."]))) as stream:
        response = client.post("/ask", data={
            "message": "Voice route",
            "voice_stream": "true",
            "response_mode": "normal",
        })
        parse_ndjson(response)
    assert stream.call_args.kwargs["request_class"] == ai.TEXT_FAST

    with patch("app.complete_text", return_value="Typed answer.") as complete:
        response = client.post("/ask", data={
            "message": "Typed route",
            "response_mode": "normal",
        })
    assert response.is_json
    assert complete.call_args.kwargs["request_class"] == ai.TEXT_GENERAL


def test_smart_voice_request_keeps_reasoning_route(voice_client):
    client, _conversation_id = voice_client
    with patch("app.stream_text", return_value=ProviderTextStream("test", "test", iter(["Smart answer."]))) as stream:
        response = client.post("/ask", data={
            "message": "Complex voice route",
            "voice_stream": "true",
            "response_mode": "smart",
        })
        parse_ndjson(response)
    assert stream.call_args.kwargs["request_class"] == ai.TEXT_REASONING


def test_failure_before_first_speakable_falls_back_once_without_second_ask(voice_client):
    client, conversation_id = voice_client

    def broken():
        raise ProviderUnavailableError("test", "text_general")
        yield  # pragma: no cover

    with patch("app.stream_text", return_value=ProviderTextStream("test", "test", broken())):
        with patch("app.complete_text", return_value="Fallback answer.") as complete:
            response = client.post("/ask", data={"message": "Explain adapters", "voice_stream": "true"})
            events = parse_ndjson(response)

    assert [event["type"] for event in events] == ["accepted", "final"]
    assert events[-1]["voice_streamed_speech"] is False
    assert events[-1]["voice_stream_fallback"] == "stream_failed_before_speech"
    complete.assert_called_once()
    assert [row[0] for row in load_messages(conversation_id)] == ["user", "assistant"]


def test_voice_ttft_deadline_uses_one_safe_complete_fallback(voice_client):
    client, conversation_id = voice_client

    def expired():
        raise ai.VoiceStreamingDeadlineError(2, "openrouter", "fixed-fast")
        yield  # pragma: no cover

    with patch("app.stream_text", return_value=ProviderTextStream("gemini", "fast", expired())):
        with patch("app.complete_text", return_value="Bounded fallback answer.") as complete:
            events = parse_ndjson(client.post(
                "/ask", data={"message": "Keep this bounded", "voice_stream": "true"}
            ))

    assert [event["type"] for event in events] == ["accepted", "final"]
    assert events[-1]["reply"] == "Bounded fallback answer."
    assert events[-1]["voice_stream_fallback"] == "first_content_deadline"
    assert events[-1]["voice_streamed_speech"] is False
    assert "provider" not in events[-1]
    complete.assert_called_once()
    assert [row[0] for row in load_messages(conversation_id)] == ["user", "assistant"]


def test_failure_after_speakable_never_restarts_provider_or_persists_partial_assistant(voice_client):
    client, conversation_id = voice_client

    def broken_after_speech():
        yield "Already spoken. "
        raise ProviderUnavailableError("test", "text_general")

    with patch("app.stream_text", return_value=ProviderTextStream("test", "test", broken_after_speech())):
        with patch("app.complete_text") as complete:
            response = client.post("/ask", data={"message": "Explain queues", "voice_stream": "true"})
            events = parse_ndjson(response)

    assert [event["type"] for event in events][-2:] == ["speakable", "error"]
    assert events[-1]["after_speakable"] is True
    complete.assert_not_called()
    assert [row[0] for row in load_messages(conversation_id)] == ["user"]


def test_incremental_safety_uncertainty_sends_no_speakable_and_uses_safe_final(voice_client):
    client, conversation_id = voice_client

    def recovered_final():
        yield "Analysis: private scratchpad.\n"
        yield "Final answer: Safe visible answer."

    with patch("app.stream_text", return_value=ProviderTextStream("test", "test", recovered_final())):
        response = client.post("/ask", data={"message": "Explain safety", "voice_stream": "true"})
        events = parse_ndjson(response)

    assert "speakable" not in [event["type"] for event in events]
    assert events[-1]["type"] == "final"
    assert events[-1]["reply"] == "Safe visible answer."
    assert events[-1]["voice_streamed_speech"] is False
    assert events[-1]["voice_stream_fallback"] == "incremental_safety"
    assert [(row[0], row[1]) for row in load_messages(conversation_id)] == [
        ("user", "Explain safety"),
        ("assistant", "Safe visible answer."),
    ]


def test_normal_typed_ask_remains_json_and_never_opens_stream(voice_client):
    client, conversation_id = voice_client
    with patch("app.stream_text") as stream:
        with patch("app.complete_text", return_value="Normal JSON answer."):
            response = client.post("/ask", data={"message": "Explain normal chat"})
    assert response.is_json
    assert response.get_json()["reply"] == "Normal JSON answer."
    stream.assert_not_called()
    assert [row[0] for row in load_messages(conversation_id)] == ["user", "assistant"]


def test_frontend_ndjson_parser_handles_split_and_coalesced_frames():
    parser = COMPOSER.split("async function consumeVoiceAskStream", 1)[1].split(
        "async function sendMessage", 1
    )[0]
    assert 'pending += decoder.decode(result.value || new Uint8Array(), { stream: !result.done })' in parser
    assert 'let newline = pending.indexOf("\\n")' in parser
    assert 'while (newline >= 0)' in parser
    assert 'pending = pending.slice(newline + 1)' in parser
    assert 'if (pending.trim()) throw new Error("The voice response stream ended with an incomplete event.")' in parser


def test_dynamic_queue_is_ordered_deduplicated_bounded_and_relistens_only_when_final():
    accept = VOICE.split("function acceptStreamSpeakable", 1)[1].split("async function fetchWavChunk", 1)[0]
    advance = VOICE.split("function maybeAdvanceStreamQueue", 1)[1].split(
        "function handleStreamSegmentEnded", 1
    )[0]
    prefetch = VOICE.split("function prefetchStreamWindow", 1)[1].split(
        "function showStreamPlaybackError", 1
    )[0]
    assert "streamSeenSequences.has(sequence)" in accept
    assert "streamSeenSequences.add(sequence)" in accept
    assert "sequence !== streamNextPlaybackSequence" in VOICE
    assert "streamPlayingSequence !== null" in advance
    assert "if (!streamAiFinal)" in advance
    assert advance.index("if (!streamAiFinal)") < advance.index("scheduleRelisten")
    assert "sequence <= streamNextPlaybackSequence + 1" in prefetch
    assert 'voice_profile: activeVoiceProfile' in VOICE
    assert 'fetch("/api/speech/synthesis"' in VOICE
    assert 'fetch("/ask"' not in VOICE


def test_final_reply_has_a_guaranteed_automatic_speech_path():
    ownership = VOICE.split("function streamOwnsAutomaticSpeech()", 1)[1].split(
        "function startFinalSpeechFallback", 1
    )[0]
    fallback = VOICE.split("function startFinalSpeechFallback(reason)", 1)[1].split(
        "async function fetchWavChunk", 1
    )[0]
    finished = VOICE.split('document.addEventListener("veyro:ask-finished"', 1)[1].split(
        "window.visualViewport", 1
    )[0]
    stream_error = VOICE.split("function showStreamPlaybackError", 1)[1].split(
        "async function playStreamSegment", 1
    )[0]
    assert "streamSeenSequences.has(0)" in ownership
    assert "streamTtsRequestedSequences.has(0)" in ownership
    assert "!streamQueueErrored" in ownership
    assert "streamPlayedSequences.size > 0" in fallback
    assert "requestWavSpeechAudio(reply, thisOperation, 0)" in fallback
    assert 'fetch("/ask"' not in fallback
    assert "streamFinalReceived = true" in finished
    assert "streamFinalReply = reply" in finished
    assert "startFinalSpeechFallback(" in finished
    assert 'startFinalSpeechFallback("stream_tts_error")' in stream_error
    assert "voice_mode.js', v='voice-mode-v17', stream='v6', orb='orb-liquid-v1'" in (
        ROOT / "templates" / "index_v2.html"
    ).read_text(encoding="utf-8")


def test_stop_close_stale_guards_and_retry_do_not_call_ai_again():
    close = VOICE.split("function close()", 1)[1].split("function showError", 1)[0]
    stop = VOICE.split("function stopAudio()", 1)[1].split("function retry()", 1)[0]
    retry = VOICE.split("function retry()", 1)[1].split("recordButton.addEventListener", 1)[0]
    assert 'abortOwnedAsk("close")' in close
    assert 'abortOwnedAsk("stop")' in stop
    assert "activeAskRequestId = null" in stop
    assert "operationId += 1" in close and "operationId += 1" in stop
    assert "releasePlayback()" in close and "releasePlayback()" in stop
    assert 'retryMode === "stream_tts"' in retry
    assert "maybeAdvanceStreamQueue(playbackOperationId)" in retry
    assert 'fetch("/ask"' not in retry
    assert "operationId !== thisOperation" in VOICE


def test_voice_debug_trace_covers_the_complete_automatic_speech_path():
    for event in (
        "transcript-final", "ask-stream-start", "accepted", "first-content",
        "speakable", "tts-request", "tts-ready", "play-request", "playing",
        "stream-final", "playback-ended", "relisten", "speakable-rejected",
        "stream-error", "tts-error", "autoplay-blocked", "stale-event",
    ):
        assert f'voiceTrace("{event}"' in VOICE
    trace = VOICE.split("function voiceTrace", 1)[1].split("function diagnosticSnapshot", 1)[0]
    assert "if (voiceDebug)" in trace
    assert "[VOICE]" in trace


def test_delayed_thinking_acknowledgement_is_single_owner_interruptible_and_never_overlaps_answer():
    schedule = VOICE.split("function scheduleThinkingAcknowledgement", 1)[1].split(
        "function cancelBrowserSpeech", 1
    )[0]
    stream = VOICE.split('if (streamEvent.type === "content_started")', 1)[1].split(
        'if (streamEvent.type === "speakable")', 1
    )[0]
    assert "const THINKING_ACK_DELAY_MS = 1800" in VOICE
    assert '"One moment."' in schedule and '"एक क्षण।"' in schedule
    assert "sessionController?.ownAudio(AUDIO_OWNERS.BROWSER_SPEECH)" in schedule
    assert "activeAskRequestId === null" in schedule
    assert "Number.isFinite(diagnostics.t4)" in schedule
    assert "cancelThinkingAcknowledgement()" in stream
    cancel_browser = VOICE.split("function cancelBrowserSpeech", 1)[1].split("function abortTts", 1)[0]
    release = VOICE.split("function releasePlayback", 1)[1].split("function abortOwnedAsk", 1)[0]
    assert "cancelThinkingAcknowledgement()" in cancel_browser
    assert "cancelBrowserSpeech()" in release
    assert 'abortOwnedAsk("barge-in")' in VOICE


def test_browser_parser_reconstructs_split_and_coalesced_ndjson(ui):
    page, _, errors = ui
    result = page.evaluate(r"""async () => {
        const encoder = new TextEncoder();
        const frames = [
            '{"type":"accepted","conversation_id":10,"user_message_id":11}\n{"type":"content_',
            'started"}\n{"type":"speakable","sequence":0,"text":"Ready."}\n',
            '{"type":"final","reply":"Ready.","conversation_id":10,"user_message_id":11,"assistant_message_id":12}\n'
        ];
        const seen = [];
        const listener = event => seen.push(event.detail.event.type);
        document.addEventListener('veyro:ask-stream-event', listener);
        const response = new Response(new ReadableStream({
            start(controller) {
                frames.forEach(frame => controller.enqueue(encoder.encode(frame)));
                controller.close();
            }
        }), { headers: { 'Content-Type': 'application/x-ndjson' } });
        const requestState = {
            id: 991, timeoutId: null, controller: new AbortController(),
            finished: false, voiceStreamAccepted: false
        };
        const finalPayload = await consumeVoiceAskStream(response, requestState, null);
        clearTimeout(requestState.timeoutId);
        document.removeEventListener('veyro:ask-stream-event', listener);
        return { seen, finalType: finalPayload.type, reply: finalPayload.reply };
    }""")
    assert result == {
        "seen": ["accepted", "content_started", "speakable"],
        "finalType": "final",
        "reply": "Ready.",
    }
    assert not errors


def test_browser_final_without_speakable_automatically_uses_complete_tts(ui):
    page, _, errors = ui
    result = page.evaluate("""async () => {
        const requests = [];
        const plays = [];
        const audio = document.getElementById('voiceModeAudio');
        let audioSource = '';
        Object.defineProperty(audio, 'src', {
            configurable: true,
            get: () => audioSource,
            set: value => { audioSource = value; },
        });
        HTMLMediaElement.prototype.load = function () {};
        HTMLMediaElement.prototype.pause = function () {};
        HTMLMediaElement.prototype.play = function () {
            plays.push(this.src);
            queueMicrotask(() => this.dispatchEvent(new Event('playing')));
            return Promise.resolve();
        };
        URL.createObjectURL = () => 'blob:final-fallback';
        URL.revokeObjectURL = () => {};
        window.VeyroSpeechToText = {
            capabilities: async () => ({ realtime_voice_available: false }),
            state: () => 'listening',
            start: async () => {
                document.dispatchEvent(new CustomEvent('veyro:speech-statechange', { detail: { state: 'listening' } }));
                return true;
            },
            cancel: () => true
        };
        const originalFetch = window.fetch;
        window.fetch = async (url, options) => {
            if (url !== '/api/speech/synthesis') return originalFetch(url, options);
            requests.push(JSON.parse(options.body));
            return {
                ok: true,
                headers: { get(name) {
                    const values = {
                        'content-type': 'audio/wav',
                        'x-veyro-speech-chunk': '0',
                        'x-veyro-speech-chunk-count': '1',
                        'x-veyro-speech-engine': 'test-tts'
                    };
                    return values[name.toLowerCase()] || null;
                } },
                blob: async () => ({ size: 100 })
            };
        };
        VeyroVoiceMode.open();
        await new Promise(resolve => setTimeout(resolve, 0));
        document.dispatchEvent(new CustomEvent('veyro:speech-transcript', {
            detail: { transcript: 'Hi', composerText: 'Hi' }
        }));
        document.dispatchEvent(new CustomEvent('veyro:ask-start', {
            detail: { requestId: 501, message: 'Hi' }
        }));
        document.dispatchEvent(new CustomEvent('veyro:ask-finished', {
            detail: { requestId: 501, success: true, reply: 'Hello!', voiceStreamedSpeech: false }
        }));
        for (let attempt = 0; attempt < 100 && VeyroVoiceMode.state() !== 'speaking'; attempt += 1) {
            await new Promise(resolve => setTimeout(resolve, 10));
        }
        const state = VeyroVoiceMode.state();
        window.fetch = originalFetch;
        VeyroVoiceMode.close();
        return { requests, plays, state };
    }""")
    assert len(result["requests"]) == 1
    assert result["requests"][0]["text"] == "Hello!"
    assert result["requests"][0]["chunk_index"] == 0
    assert result["plays"] == ["blob:final-fallback"]
    assert result["state"] == "speaking", result
    assert not errors


def test_browser_stream_tts_failure_before_play_falls_back_to_final_once(ui):
    page, _, errors = ui
    result = page.evaluate("""async () => {
        const requests = [];
        const plays = [];
        const audio = document.getElementById('voiceModeAudio');
        let audioSource = '';
        Object.defineProperty(audio, 'src', {
            configurable: true,
            get: () => audioSource,
            set: value => { audioSource = value; },
        });
        HTMLMediaElement.prototype.load = function () {};
        HTMLMediaElement.prototype.pause = function () {};
        HTMLMediaElement.prototype.play = function () {
            plays.push(this.src);
            return Promise.resolve();
        };
        URL.createObjectURL = () => 'blob:recovered-final';
        URL.revokeObjectURL = () => {};
        window.VeyroSpeechToText = {
            capabilities: async () => ({ realtime_voice_available: false }),
            state: () => 'listening',
            start: async () => {
                document.dispatchEvent(new CustomEvent('veyro:speech-statechange', { detail: { state: 'listening' } }));
                return true;
            },
            cancel: () => true
        };
        const originalFetch = window.fetch;
        window.fetch = async (url, options) => {
            if (url !== '/api/speech/synthesis') return originalFetch(url, options);
            requests.push(JSON.parse(options.body));
            if (requests.length === 1) {
                return {
                    ok: false,
                    json: async () => ({ error: 'Temporary streamed TTS failure', error_code: 'speech_synthesis_unavailable' })
                };
            }
            return {
                ok: true,
                headers: { get(name) {
                    const values = {
                        'content-type': 'audio/wav',
                        'x-veyro-speech-chunk': '0',
                        'x-veyro-speech-chunk-count': '1',
                        'x-veyro-speech-engine': 'test-tts'
                    };
                    return values[name.toLowerCase()] || null;
                } },
                blob: async () => ({ size: 100 })
            };
        };
        VeyroVoiceMode.open();
        await new Promise(resolve => setTimeout(resolve, 0));
        document.dispatchEvent(new CustomEvent('veyro:speech-transcript', {
            detail: { transcript: 'Hi', composerText: 'Hi' }
        }));
        document.dispatchEvent(new CustomEvent('veyro:ask-start', {
            detail: { requestId: 502, message: 'Hi' }
        }));
        document.dispatchEvent(new CustomEvent('veyro:ask-stream-event', {
            detail: { requestId: 502, event: { type: 'speakable', sequence: 0, text: 'Hello!' } }
        }));
        for (let attempt = 0; attempt < 100 && requests.length < 1; attempt += 1) {
            await new Promise(resolve => setTimeout(resolve, 10));
        }
        document.dispatchEvent(new CustomEvent('veyro:ask-finished', {
            detail: { requestId: 502, success: true, reply: 'Hello!', voiceStreamedSpeech: true }
        }));
        for (let attempt = 0; attempt < 100 && VeyroVoiceMode.state() !== 'speaking'; attempt += 1) {
            await new Promise(resolve => setTimeout(resolve, 10));
        }
        const state = VeyroVoiceMode.state();
        window.fetch = originalFetch;
        VeyroVoiceMode.close();
        return { requests, plays, state };
    }""")
    assert [request["text"] for request in result["requests"]] == ["Hello!", "Hello!"]
    assert result["plays"] == ["blob:recovered-final"]
    assert result["state"] == "speaking"
    assert not errors


def test_browser_dynamic_tts_fetches_once_and_plays_in_sequence_before_relisten(ui):
    page, _, errors = ui
    result = page.evaluate("""async () => {
        const audio = document.getElementById('voiceModeAudio');
        const playSources = [];
        const ttsBodies = [];
        let audioSource = '';
        Object.defineProperty(audio, 'src', {
            configurable: true,
            get: () => audioSource,
            set: value => { audioSource = value; },
        });
        let speechStarts = 0;
        HTMLMediaElement.prototype.load = function () {};
        HTMLMediaElement.prototype.pause = function () {};
        HTMLMediaElement.prototype.play = function () {
            playSources.push(this.src);
            queueMicrotask(() => this.dispatchEvent(new Event('playing')));
            return Promise.resolve();
        };
        URL.createObjectURL = blob => `blob:veyro-${blob.sequence}`;
        URL.revokeObjectURL = () => {};
        window.VeyroSpeechToText = {
            capabilities: async () => ({ realtime_voice_available: false }),
            state: () => 'listening',
            start: async () => {
                speechStarts += 1;
                document.dispatchEvent(new CustomEvent('veyro:speech-statechange', { detail: { state: 'listening' } }));
                return true;
            },
            cancel: () => true
        };
        userPreferences.voice_profile = 'female';
        const originalFetch = window.fetch;
        window.fetch = async (url, options) => {
            if (url !== '/api/speech/synthesis') return originalFetch(url, options);
            const body = JSON.parse(options.body);
            const sequence = body.text.startsWith('First') ? 0 : 1;
            ttsBodies.push({ sequence, voice: body.voice_profile });
            await new Promise(resolve => setTimeout(resolve, sequence === 0 ? 60 : 0));
            return {
                ok: true,
                headers: { get(name) {
                    const key = name.toLowerCase();
                    if (key === 'content-type') return 'audio/wav';
                    if (key === 'x-veyro-speech-chunk') return '0';
                    if (key === 'x-veyro-speech-chunk-count') return '1';
                    if (key === 'x-veyro-speech-engine') return 'test-tts';
                    return null;
                } },
                blob: async () => ({ size: 100, sequence })
            };
        };
        VeyroVoiceMode.open();
        await new Promise(resolve => setTimeout(resolve, 0));
        document.dispatchEvent(new CustomEvent('veyro:speech-transcript', {
            detail: { transcript: 'Queue test', composerText: 'Queue test' }
        }));
        document.dispatchEvent(new CustomEvent('veyro:ask-start', {
            detail: { requestId: 77, message: 'Queue test' }
        }));
        const streamEvent = event => document.dispatchEvent(new CustomEvent('veyro:ask-stream-event', {
            detail: { requestId: 77, event }
        }));
        streamEvent({ type: 'speakable', sequence: 0, text: 'First sentence.' });
        userPreferences.voice_profile = 'male';
        streamEvent({ type: 'speakable', sequence: 1, text: 'Second sentence.' });
        streamEvent({ type: 'speakable', sequence: 1, text: 'Second sentence.' });
        document.dispatchEvent(new CustomEvent('veyro:ask-finished', {
            detail: { requestId: 77, success: true, reply: 'First sentence. Second sentence.', voiceStreamedSpeech: true }
        }));
        for (let attempt = 0; attempt < 100 && VeyroVoiceMode.state() !== 'speaking'; attempt += 1) {
            await new Promise(resolve => setTimeout(resolve, 10));
        }
        const beforeFirstEnd = { state: VeyroVoiceMode.state(), speechStarts, playSources: [...playSources] };
        audio.dispatchEvent(new Event('ended'));
        await new Promise(resolve => setTimeout(resolve, 10));
        const beforeFinalEnd = { state: VeyroVoiceMode.state(), speechStarts, playSources: [...playSources] };
        audio.dispatchEvent(new Event('ended'));
        await new Promise(resolve => setTimeout(resolve, 500));
        window.fetch = originalFetch;
        VeyroVoiceMode.close();
        return { beforeFirstEnd, beforeFinalEnd, finalSpeechStarts: speechStarts, ttsBodies };
    }""")
    assert result["beforeFirstEnd"]["state"] == "speaking"
    assert result["beforeFirstEnd"]["speechStarts"] == 1
    assert result["beforeFirstEnd"]["playSources"] == ["blob:veyro-0"]
    assert result["beforeFinalEnd"]["playSources"] == ["blob:veyro-0", "blob:veyro-1"]
    assert result["beforeFinalEnd"]["speechStarts"] == 1
    assert result["finalSpeechStarts"] == 2
    assert result["ttsBodies"] == [
        {"sequence": 0, "voice": "female"},
        {"sequence": 1, "voice": "female"},
    ]
    assert not errors


def test_browser_confident_speech_barges_in_and_stale_audio_cannot_restart(ui):
    page, _, errors = ui
    result = page.evaluate("""async () => {
        const audio = document.getElementById('voiceModeAudio');
        const aborts = [];
        const ttsRequests = [];
        let audioSource = '';
        Object.defineProperty(audio, 'src', {
            configurable: true,
            get: () => audioSource,
            set: value => { audioSource = value; },
        });
        let speechStarts = 0;
        let pauses = 0;
        HTMLMediaElement.prototype.load = function () {};
        HTMLMediaElement.prototype.pause = function () { pauses += 1; };
        HTMLMediaElement.prototype.play = function () {
            queueMicrotask(() => this.dispatchEvent(new Event('playing')));
            return Promise.resolve();
        };
        URL.createObjectURL = () => 'blob:barge-in';
        URL.revokeObjectURL = () => {};
        window.VeyroSpeechToText = {
            capabilities: async () => ({ realtime_voice_available: false }),
            state: () => 'idle',
            start: async () => {
                speechStarts += 1;
                document.dispatchEvent(new CustomEvent('veyro:speech-statechange', {
                    detail: { state: 'listening' }
                }));
                return true;
            },
            monitorLevels: () => true,
            setMuted: () => false,
            hasRetainedMicrophone: () => true,
            cancel: () => true
        };
        document.addEventListener('veyro:voice-abort-request', event => aborts.push(event.detail));
        const originalFetch = window.fetch;
        window.fetch = async (url, options) => {
            if (url !== '/api/speech/synthesis') return originalFetch(url, options);
            ttsRequests.push(JSON.parse(options.body));
            return {
                ok: true,
                headers: { get(name) {
                    const values = {
                        'content-type': 'audio/wav',
                        'x-veyro-speech-chunk': '0',
                        'x-veyro-speech-chunk-count': '1',
                        'x-veyro-speech-engine': 'test-tts'
                    };
                    return values[name.toLowerCase()] || null;
                } },
                blob: async () => ({ size: 100 })
            };
        };

        VeyroVoiceMode.open();
        await new Promise(resolve => setTimeout(resolve, 0));
        document.dispatchEvent(new CustomEvent('veyro:speech-transcript', {
            detail: { transcript: 'First turn', composerText: 'First turn' }
        }));
        document.dispatchEvent(new CustomEvent('veyro:ask-start', {
            detail: { requestId: 880, message: 'First turn' }
        }));
        document.dispatchEvent(new CustomEvent('veyro:ask-stream-event', {
            detail: { requestId: 880, event: { type: 'speakable', sequence: 0, text: 'Long reply.' } }
        }));
        for (let attempt = 0; attempt < 100 && VeyroVoiceMode.state() !== 'speaking'; attempt += 1) {
            await new Promise(resolve => setTimeout(resolve, 10));
        }
        const speakingBefore = VeyroVoiceMode.state();
        for (let sample = 0; sample < 5 && VeyroVoiceMode.state() === 'speaking'; sample += 1) {
            await new Promise(resolve => setTimeout(resolve, 150));
            document.dispatchEvent(new CustomEvent('veyro:speech-level', {
                detail: { rms: 0.09, timestamp: performance.now(), monitoring: true, muted: false }
            }));
        }
        await new Promise(resolve => setTimeout(resolve, 20));
        document.dispatchEvent(new CustomEvent('veyro:ask-stream-event', {
            detail: { requestId: 880, event: { type: 'speakable', sequence: 1, text: 'Stale reply.' } }
        }));
        await new Promise(resolve => setTimeout(resolve, 10));
        const output = {
            speakingBefore,
            stateAfter: VeyroVoiceMode.state(),
            speechStarts,
            pauses,
            aborts,
            ttsTexts: ttsRequests.map(request => request.text),
            interruptionLatencyMs: VeyroVoiceDiagnostics.snapshot().metrics.interruptionLatencyMs,
        };
        window.fetch = originalFetch;
        VeyroVoiceMode.close();
        return output;
    }""")
    assert result["speakingBefore"] == "speaking"
    assert result["stateAfter"] == "listening"
    assert result["speechStarts"] == 2
    assert result["pauses"] >= 1
    assert result["aborts"] == [{"requestId": 880, "reason": "barge-in"}]
    assert result["ttsTexts"] == ["Long reply."]
    assert result["interruptionLatencyMs"] is not None
    assert result["interruptionLatencyMs"] >= 0
    assert not errors
