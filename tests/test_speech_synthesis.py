"""Server-side Gemini TTS and Voice Mode audio route contracts."""

import base64
import io
from pathlib import Path
import threading
import time
import unittest
import unicodedata
import uuid
import wave
from unittest.mock import Mock, patch

from tests._database_isolation import activate_test_database


activate_test_database()

import app as app_module
from database import create_conversation, create_user, delete_user, get_user_by_email
from services import speech_synthesis as speech_service
from services.speech_synthesis import (
    MAX_SPEECH_SYNTHESIS_TEXT_CHARS,
    SpeechSynthesisError,
    pcm_to_wav,
    prepare_speech_text,
    split_speech_text,
    stream_speech_events,
    synthesize_speech,
    synthesize_speech_chunk,
    normalize_speaking_style,
)


ROOT = Path(__file__).resolve().parents[1]


class SpeechSynthesisServiceTests(unittest.TestCase):
    def test_visible_formatting_is_sanitized_without_translating_language(self):
        mixed = "## जवाब\n**Aaj** GitHub खोलो और [docs](https://example.com) देखो. [1]"
        prepared = prepare_speech_text(mixed)
        self.assertEqual(prepared, "जवाब Aaj GitHub खोलो और docs देखो.")

    def test_mixed_script_text_is_nfc_normalized_without_transliteration(self):
        source = "Cafe\u0301 में Aaj API response देखें।"
        prepared = prepare_speech_text(source)
        self.assertEqual(prepared, unicodedata.normalize("NFC", source))
        self.assertIn("Aaj API", prepared)

    def test_exceptional_long_token_is_not_split_mid_word(self):
        token = "अ" * (speech_service.SPEECH_FIRST_CHUNK_MAX_CHARS + 10)
        plan = split_speech_text(token)
        self.assertEqual(plan.chunks, (token,))

    def test_code_blocks_and_urls_are_spoken_as_bounded_descriptions(self):
        prepared = prepare_speech_text(
            "Try this:\n```python\nprint('secret formatting')\n```\nThen visit https://example.com/x."
        )
        self.assertEqual(
            prepared,
            "Try this: A code example is included in the visible response. Then visit link",
        )
        self.assertNotIn("print", prepared)

    def test_empty_and_oversized_text_are_rejected_before_provider_use(self):
        with self.assertRaises(SpeechSynthesisError) as empty:
            prepare_speech_text("  ")
        self.assertEqual(empty.exception.code, "empty_speech_text")
        with self.assertRaises(SpeechSynthesisError) as large:
            prepare_speech_text("x" * (MAX_SPEECH_SYNTHESIS_TEXT_CHARS + 1))
        self.assertEqual(large.exception.status, 413)

    def test_long_text_is_naturally_chunked_without_truncation_in_all_languages(self):
        cases = (
            "English starts here. This is another complete sentence. " * 30,
            "यह हिंदी वाक्य है। अगला वाक्य भी पूरा बोला जाएगा। " * 30,
            "Aaj Hindi और English दोनों बोलेंगे। Then Veyro continues in order. " * 30,
        )
        for text in cases:
            with self.subTest(text=text[:20]):
                plan = split_speech_text(text)
                self.assertGreater(len(plan.chunks), 1)
                self.assertEqual(" ".join(plan.chunks), prepare_speech_text(text))
                self.assertTrue(all(len(chunk) <= speech_service.SPEECH_CHUNK_MAX_CHARS for chunk in plan.chunks))

    def test_first_chunk_is_shorter_than_later_chunks_and_keeps_order(self):
        text = " ".join(f"Sentence {index} has a natural ending." for index in range(80))
        plan = split_speech_text(text)
        self.assertGreater(len(plan.chunks), 2)
        self.assertLessEqual(len(plan.chunks[0]), speech_service.SPEECH_FIRST_CHUNK_MAX_CHARS)
        self.assertLess(len(plan.chunks[0]), len(plan.chunks[1]))
        self.assertEqual(" ".join(plan.chunks), prepare_speech_text(text))

    def test_paragraph_and_clause_boundaries_remain_spoken_boundaries(self):
        prepared = prepare_speech_text(
            "First paragraph ends without punctuation\n\nSecond paragraph continues naturally."
        )
        self.assertEqual(
            prepared,
            "First paragraph ends without punctuation. Second paragraph continues naturally.",
        )
        clause = "This opening is intentionally long, but the clause boundary should remain intact, "
        clause += "and the remaining words continue after that boundary."
        chunks = speech_service._split_oversized_speech_unit(clause, 80)
        self.assertEqual(" ".join(chunks), clause)
        self.assertTrue(chunks[0].endswith(","))

    def test_speaking_style_is_provider_neutral_and_humming_stays_off(self):
        default = normalize_speaking_style()
        self.assertEqual(default.contract, "veyro.speaking-style.v1")
        self.assertFalse(default.humming)
        self.assertFalse(default.provider_controls_applied)
        hinted = normalize_speaking_style({
            "contract": "veyro.speaking-style.v1",
            "pace_hint": "quick",
            "expressiveness_hint": "adaptive",
            "language_hint": "hinglish",
            "humming": False,
        })
        self.assertEqual(hinted.pace_hint, "quick")
        self.assertFalse(hinted.provider_controls_applied)
        with self.assertRaises(SpeechSynthesisError):
            normalize_speaking_style({"humming": True})

    def test_documented_speech_metadata_guides_english_hindi_and_hinglish(self):
        cases = (
            ("Natural English with API caching.", "english", "English"),
            ("यह स्वाभाविक हिंदी है।", "hindi", "Hindi"),
            ("API caching कैसे काम करती है।", "hinglish", "Hinglish"),
        )
        for text, expected_language, style_word in cases:
            provider_input, language = speech_service.provider_speech_input(text)
            self.assertEqual(language, expected_language)
            content = provider_input[0]["content"][0]
            self.assertEqual(content["text"], text)
            self.assertEqual(content["annotations"][0]["type"], "speech_metadata")
            self.assertIn(style_word, content["annotations"][0]["style"])

    def test_pcm_is_wrapped_as_valid_browser_playable_wav(self):
        wav_bytes = pcm_to_wav(b"\x00\x00" * 240, sample_rate=24_000)
        self.assertEqual(wav_bytes[:4], b"RIFF")
        self.assertEqual(wav_bytes[8:12], b"WAVE")
        with wave.open(io.BytesIO(wav_bytes), "rb") as wav_file:
            self.assertEqual(wav_file.getnchannels(), 1)
            self.assertEqual(wav_file.getsampwidth(), 2)
            self.assertEqual(wav_file.getframerate(), 24_000)
            self.assertEqual(wav_file.getnframes(), 240)

    def test_invalid_pcm_alignment_is_rejected(self):
        with self.assertRaises(SpeechSynthesisError) as raised:
            pcm_to_wav(b"odd")
        self.assertEqual(raised.exception.code, "invalid_speech_audio")

    @patch("services.speech_synthesis.genai.Client")
    def test_current_flash_tts_model_and_voice_return_real_wav_bytes(self, client_type):
        pcm = b"\x01\x00" * 120
        interaction = Mock()
        interaction.output_audio = {
            "data": base64.b64encode(pcm).decode("ascii"),
            "mime_type": "audio/l16",
            "sample_rate": 24_000,
            "channels": 1,
        }
        client_type.return_value.interactions.create.return_value = interaction
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"):
            result = synthesize_speech("Hello दुनिया")

        client_options = client_type.call_args.kwargs
        self.assertEqual(client_options["api_key"], "server-secret")
        self.assertEqual(client_options["http_options"].api_version, "v1beta")
        self.assertEqual(client_options["http_options"].retry_options.attempts, 1)
        request = client_type.return_value.interactions.create.call_args.kwargs
        self.assertEqual(request["model"], speech_service.SPEECH_SYNTHESIS_MODEL)
        self.assertEqual(request["response_format"], {"type": "audio"})
        self.assertEqual(
            request["generation_config"],
            {"speech_config": [{"voice": speech_service.SPEECH_SYNTHESIS_VOICE}]},
        )
        content = request["input"][0]["content"][0]
        self.assertEqual(content["text"], "Hello दुनिया")
        self.assertEqual(content["annotations"][0]["type"], "speech_metadata")
        self.assertIn("Hinglish", content["annotations"][0]["style"])
        self.assertEqual(result.mime_type, "audio/wav")
        self.assertTrue(result.audio_bytes.startswith(b"RIFF"))
        self.assertEqual(result.language_hint, "hinglish")
        self.assertTrue(result.provider_style_applied)

    @patch("services.speech_synthesis.genai.Client")
    def test_male_profile_maps_to_configured_supported_provider_voice(self, client_type):
        interaction = Mock(output_audio={
            "data": base64.b64encode(b"\x01\x00" * 120).decode("ascii"),
            "mime_type": "audio/l16", "sample_rate": 24_000, "channels": 1,
        })
        client_type.return_value.interactions.create.return_value = interaction
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"):
            result = synthesize_speech("Hello", voice_profile="male")
        request = client_type.return_value.interactions.create.call_args.kwargs
        self.assertEqual(
            request["generation_config"],
            {"speech_config": [{"voice": speech_service.SPEECH_SYNTHESIS_MALE_VOICE}]},
        )
        self.assertEqual(result.voice_profile, "male")

    @patch("services.speech_synthesis.genai.Client")
    def test_application_deadline_bounds_a_stalled_sdk_interaction(self, client_type):
        release = threading.Event()
        client_type.return_value.interactions.create.side_effect = lambda **_kwargs: release.wait(2)
        started = time.perf_counter()
        try:
            with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"):
                with self.assertRaises(SpeechSynthesisError) as raised:
                    synthesize_speech("Bound this call.", timeout_seconds=0.03)
        finally:
            release.set()
        self.assertEqual(raised.exception.code, "speech_synthesis_timeout")
        self.assertLess(time.perf_counter() - started, 0.5)

    def test_voice_profile_defaults_and_validation_are_safe(self):
        self.assertEqual(speech_service.normalize_voice_profile("female"), "female")
        self.assertEqual(speech_service.normalize_voice_profile("male"), "male")
        with self.assertRaises(SpeechSynthesisError) as raised:
            speech_service.normalize_voice_profile("invented")
        self.assertEqual(raised.exception.code, "invalid_voice_profile")

    @patch("services.speech_synthesis.genai.Client")
    def test_streaming_tts_preserves_chunk_and_pcm_order(self, client_type):
        def audio_event(data):
            event = Mock(event_type="step.delta")
            event.delta = Mock(type="audio", data=base64.b64encode(data).decode("ascii"))
            return event

        plan = split_speech_text("First sentence. Second sentence.", target_chars=15)
        streams = [iter([audio_event(b"\x01\x00"), audio_event(b"\x02\x00")]) for _ in plan.chunks]
        client_type.return_value.interactions.create.side_effect = streams
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"):
            events = list(stream_speech_events(plan))
        audio = [event for event in events if event["type"] == "audio"]
        self.assertEqual([event["chunk"] for event in audio], sorted(event["chunk"] for event in audio))
        self.assertEqual(base64.b64decode(audio[0]["data"]), b"\x01\x00")
        self.assertEqual(base64.b64decode(audio[1]["data"]), b"\x02\x00")
        self.assertEqual(events[-1]["type"], "done")
        for call in client_type.return_value.interactions.create.call_args_list:
            self.assertTrue(call.kwargs["stream"])

    @patch("services.speech_synthesis.genai.Client")
    def test_transient_stream_failure_retries_once_before_audio_only(self, client_type):
        class ProviderFailure(RuntimeError):
            status_code = 500

        event = Mock(event_type="step.delta")
        event.delta = Mock(type="audio", data=base64.b64encode(b"\x01\x00").decode("ascii"))
        client_type.return_value.interactions.create.side_effect = [ProviderFailure("temporary"), iter([event])]
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"):
            events = list(stream_speech_events(split_speech_text("Retry this chunk.")))
        self.assertEqual(client_type.return_value.interactions.create.call_count, 2)
        self.assertEqual(sum(item["type"] == "retry" for item in events), 1)
        self.assertEqual(sum(item["type"] == "audio" for item in events), 1)
        self.assertEqual(events[-1]["type"], "done")

    @patch("services.speech_synthesis.genai.Client")
    def test_quota_stream_event_is_classified_and_not_immediately_retried(self, client_type):
        event = Mock(event_type="error")
        event.error = Mock(
            code="quota_exceeded",
            message="Quota exceeded. Please retry in 12.4s.",
        )
        client_type.return_value.interactions.create.return_value = iter([event])
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"):
            events = list(stream_speech_events(split_speech_text("Capacity check.")))
        self.assertEqual(client_type.return_value.interactions.create.call_count, 1)
        self.assertEqual(events[-1]["type"], "error")
        self.assertEqual(events[-1]["error_code"], "speech_synthesis_busy")
        self.assertEqual(events[-1]["retry_after"], 13)
        self.assertTrue(events[-1]["retryable"])

    @patch("services.speech_synthesis.genai.Client")
    def test_failed_later_chunk_retries_without_replaying_completed_chunk(self, client_type):
        class ProviderFailure(RuntimeError):
            status_code = 500

        def audio_event(value):
            event = Mock(event_type="step.delta")
            event.delta = Mock(type="audio", data=base64.b64encode(value).decode("ascii"))
            return event

        text = ("First completed unit. " * 45) + ("Second retry unit. " * 45)
        plan = split_speech_text(text)
        self.assertGreaterEqual(len(plan.chunks), 2)
        streams = []
        for index in range(len(plan.chunks)):
            if index == 1:
                streams.extend([ProviderFailure("temporary"), iter([audio_event(b"\x02\x00")])])
            else:
                streams.append(iter([audio_event(bytes([index + 1, 0]))]))
        client_type.return_value.interactions.create.side_effect = streams
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"):
            events = list(stream_speech_events(plan))
        audio_indices = [event["chunk"] for event in events if event["type"] == "audio"]
        self.assertEqual(audio_indices.count(0), 1)
        self.assertEqual(audio_indices.count(1), 1)
        self.assertEqual(events[-1]["type"], "done")

    @patch("services.speech_synthesis.genai.Client")
    def test_first_audio_event_precedes_generation_of_every_later_chunk(self, client_type):
        def audio_event(value):
            event = Mock(event_type="step.delta")
            event.delta = Mock(type="audio", data=base64.b64encode(value).decode("ascii"))
            return event

        plan = split_speech_text("A complete sentence. " * 160)
        self.assertGreater(len(plan.chunks), 1)
        client_type.return_value.interactions.create.side_effect = [
            iter([audio_event(bytes([index + 1, 0]))])
            for index in range(len(plan.chunks))
        ]
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"):
            events = list(stream_speech_events(plan))
        first_audio_position = next(index for index, event in enumerate(events) if event["type"] == "audio")
        last_chunk_start = max(index for index, event in enumerate(events) if event["type"] == "chunk_start")
        self.assertLess(first_audio_position, last_chunk_start)
        self.assertEqual(events[-1]["type"], "done")

    @patch("services.speech_synthesis.genai.Client")
    def test_nonretryable_stream_failure_does_not_loop(self, client_type):
        class ProviderFailure(RuntimeError):
            status_code = 400

        client_type.return_value.interactions.create.side_effect = ProviderFailure("bad request")
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"):
            events = list(stream_speech_events(split_speech_text("Do not loop.")))
        self.assertEqual(client_type.return_value.interactions.create.call_count, 1)
        self.assertEqual(events[-1]["type"], "error")
        self.assertFalse(events[-1]["retryable"])

    @patch("services.speech_synthesis.synthesize_speech")
    def test_secondary_model_fallback_retries_only_its_failed_pending_chunk(self, synthesize):
        plan = split_speech_text("First sentence. " * 90)
        self.assertGreater(len(plan.chunks), 1)
        transient = SpeechSynthesisError(
            "speech_synthesis_unavailable", "Temporarily unavailable.", 503, True
        )
        good = speech_service.SpeechSynthesisResult(
            audio_bytes=pcm_to_wav(b"\x01\x00" * 120),
            mime_type="audio/wav",
            prepared_text=plan.chunks[1],
            model="test-model",
        )
        synthesize.side_effect = [transient, good]
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"):
            result = synthesize_speech_chunk(plan, 1)
        self.assertEqual(synthesize.call_count, 2)
        self.assertEqual([call.args[0] for call in synthesize.call_args_list], [plan.chunks[1], plan.chunks[1]])
        self.assertEqual(
            [call.kwargs["model"] for call in synthesize.call_args_list],
            [speech_service.SPEECH_SYNTHESIS_PRIMARY_MODEL, speech_service.SPEECH_SYNTHESIS_FALLBACK_MODEL],
        )
        self.assertTrue(result.audio_bytes.startswith(b"RIFF"))
        self.assertEqual(result.prepared_text, plan.prepared_text)

    @patch("services.speech_synthesis.synthesize_speech")
    def test_primary_success_never_invokes_secondary(self, synthesize):
        plan = split_speech_text("Primary voice succeeds.")
        synthesize.return_value = speech_service.SpeechSynthesisResult(
            audio_bytes=pcm_to_wav(b"\x01\x00" * 120),
            mime_type="audio/wav",
            prepared_text=plan.chunks[0],
            model=speech_service.SPEECH_SYNTHESIS_PRIMARY_MODEL,
        )
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"):
            result = synthesize_speech_chunk(plan, 0)
        synthesize.assert_called_once_with(
            plan.chunks[0], model=speech_service.SPEECH_SYNTHESIS_PRIMARY_MODEL,
            voice_profile="female",
            timeout_seconds=speech_service.SPEECH_FIRST_CHUNK_TIMEOUT_SECONDS,
        )
        self.assertEqual(result.model, speech_service.SPEECH_SYNTHESIS_PRIMARY_MODEL)

    @patch("services.speech_synthesis.synthesize_speech")
    def test_primary_429_uses_secondary_and_secondary_success_ends_chain(self, synthesize):
        plan = split_speech_text("Fallback voice succeeds. " * 90)
        self.assertGreater(len(plan.chunks), 1)
        busy = SpeechSynthesisError(
            "speech_synthesis_busy", "Primary capacity.", 429, True, 12
        )
        fallback = speech_service.SpeechSynthesisResult(
            audio_bytes=pcm_to_wav(b"\x02\x00" * 120),
            mime_type="audio/wav",
            prepared_text=plan.chunks[1],
            model=speech_service.SPEECH_SYNTHESIS_FALLBACK_MODEL,
        )
        synthesize.side_effect = [busy, fallback]
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"):
            result = synthesize_speech_chunk(plan, 1)
        self.assertEqual(synthesize.call_count, 2)
        self.assertEqual(result.model, speech_service.SPEECH_SYNTHESIS_FALLBACK_MODEL)

    @patch("services.speech_synthesis.synthesize_speech")
    def test_later_chunk_stays_on_preferred_engine_without_timbre_switch(self, synthesize):
        plan = split_speech_text("Stable voice sentence. " * 90)
        preferred = speech_service.SPEECH_SYNTHESIS_FALLBACK_MODEL
        synthesize.return_value = speech_service.SpeechSynthesisResult(
            pcm_to_wav(b"\x02\x00" * 120), "audio/wav", plan.chunks[1], preferred,
        )
        result = synthesize_speech_chunk(plan, 1, preferred_model=preferred)
        synthesize.assert_called_once_with(
            plan.chunks[1], model=preferred, voice_profile="female",
            timeout_seconds=speech_service.SPEECH_SYNTHESIS_TIMEOUT_SECONDS,
        )
        self.assertEqual(result.model, preferred)

    @patch("services.speech_synthesis.synthesize_speech")
    def test_locked_engine_failure_does_not_switch_provider_mid_response(self, synthesize):
        plan = split_speech_text("Stable voice sentence. " * 90)
        preferred = speech_service.SPEECH_SYNTHESIS_PRIMARY_MODEL
        synthesize.side_effect = SpeechSynthesisError(
            "speech_synthesis_busy", "Capacity.", 429, True
        )
        with self.assertRaises(SpeechSynthesisError) as raised:
            synthesize_speech_chunk(plan, 1, preferred_model=preferred)
        self.assertEqual(synthesize.call_count, 1)
        self.assertEqual(raised.exception.fallback_reasons, ("locked_429",))

    def test_unknown_preferred_engine_is_rejected_before_provider_use(self):
        plan = split_speech_text("Reject an unknown engine safely.")
        with self.assertRaises(SpeechSynthesisError) as raised:
            synthesize_speech_chunk(plan, 0, preferred_model="unknown-model")
        self.assertEqual(raised.exception.code, "invalid_speech_engine")

    @patch("services.speech_synthesis.synthesize_speech")
    def test_secondary_fallback_preserves_selected_male_profile(self, synthesize):
        plan = split_speech_text("Keep this selected voice. " * 90)
        self.assertGreater(len(plan.chunks), 1)
        synthesize.side_effect = [
            SpeechSynthesisError("speech_synthesis_busy", "Primary capacity.", 429, True),
            speech_service.SpeechSynthesisResult(
                pcm_to_wav(b"\x02\x00" * 120), "audio/wav", plan.chunks[1],
                speech_service.SPEECH_SYNTHESIS_FALLBACK_MODEL, "male",
            ),
        ]
        result = synthesize_speech_chunk(plan, 1, voice_profile="male")
        self.assertEqual([call.kwargs["voice_profile"] for call in synthesize.call_args_list], ["male", "male"])
        self.assertEqual(result.voice_profile, "male")
        self.assertEqual(result.fallback_reasons, ("primary_429",))

    @patch("services.speech_synthesis.synthesize_speech")
    def test_fast_first_chunk_failure_uses_secondary_before_device_speech(self, synthesize):
        plan = split_speech_text("Aaj हिंदी and English remain unchanged.")
        synthesize.side_effect = [
            SpeechSynthesisError("speech_synthesis_busy", "Primary capacity.", 429, True, 8),
            speech_service.SpeechSynthesisResult(
                pcm_to_wav(b"\x02\x00" * 120), "audio/wav", plan.chunks[0],
                speech_service.SPEECH_SYNTHESIS_FALLBACK_MODEL, "female",
                provider_voice="Kore", language_hint="hinglish", provider_style_applied=True,
            ),
        ]
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"):
            result = synthesize_speech_chunk(plan, 0)
        self.assertEqual(synthesize.call_count, 2)
        self.assertEqual(synthesize.call_args_list[0].kwargs["model"], speech_service.SPEECH_SYNTHESIS_PRIMARY_MODEL)
        self.assertEqual(synthesize.call_args_list[1].kwargs["model"], speech_service.SPEECH_SYNTHESIS_FALLBACK_MODEL)
        self.assertLessEqual(
            synthesize.call_args_list[1].kwargs["timeout_seconds"],
            speech_service.SPEECH_FIRST_CHUNK_TIMEOUT_SECONDS,
        )
        self.assertGreater(synthesize.call_args_list[1].kwargs["timeout_seconds"], 0)
        self.assertEqual(result.model, speech_service.SPEECH_SYNTHESIS_FALLBACK_MODEL)
        self.assertEqual(result.fallback_reasons, ("primary_429",))
        self.assertEqual(plan.chunks[0], "Aaj हिंदी and English remain unchanged.")

    def test_missing_cloud_configuration_still_authorizes_device_speech(self):
        plan = split_speech_text("Device speech remains independent.")
        with patch.object(speech_service, "GEMINI_API_KEY", None):
            with self.assertRaises(SpeechSynthesisError) as raised:
                synthesize_speech_chunk(plan, 0)
        self.assertTrue(raised.exception.browser_fallback_allowed)
        self.assertEqual(
            raised.exception.fallback_reasons,
            ("primary_configuration",),
        )

    @patch("services.speech_synthesis.synthesize_speech")
    def test_duplicate_model_configuration_never_retries_the_same_provider(self, synthesize):
        plan = split_speech_text("Do not duplicate one cloud model.")
        synthesize.side_effect = SpeechSynthesisError(
            "speech_synthesis_busy", "Capacity.", 429, True
        )
        model = speech_service.SPEECH_SYNTHESIS_PRIMARY_MODEL
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"), patch.object(
            speech_service, "SPEECH_SYNTHESIS_FALLBACK_MODEL", model
        ):
            with self.assertRaises(SpeechSynthesisError) as raised:
                synthesize_speech_chunk(plan, 0)
        synthesize.assert_called_once_with(
            plan.chunks[0], model=model, voice_profile="female",
            timeout_seconds=speech_service.SPEECH_FIRST_CHUNK_TIMEOUT_SECONDS,
        )
        self.assertTrue(raised.exception.browser_fallback_allowed)

    @patch("services.speech_synthesis.synthesize_speech")
    def test_blank_secondary_configuration_does_not_retry_primary(self, synthesize):
        plan = split_speech_text("A blank fallback model is unavailable.")
        synthesize.side_effect = SpeechSynthesisError(
            "speech_synthesis_busy", "Capacity.", 429, True
        )
        with patch.object(speech_service, "GEMINI_API_KEY", "server-secret"), patch.object(
            speech_service, "SPEECH_SYNTHESIS_FALLBACK_MODEL", " "
        ):
            with self.assertRaises(SpeechSynthesisError) as raised:
                synthesize_speech_chunk(plan, 0)
        synthesize.assert_called_once_with(
            plan.chunks[0], model=speech_service.SPEECH_SYNTHESIS_PRIMARY_MODEL,
            voice_profile="female",
            timeout_seconds=speech_service.SPEECH_FIRST_CHUNK_TIMEOUT_SECONDS,
        )
        self.assertTrue(raised.exception.browser_fallback_allowed)

    def test_unconfigured_and_provider_failures_are_safe(self):
        with patch.object(speech_service, "GEMINI_API_KEY", None):
            with self.assertRaises(SpeechSynthesisError) as unconfigured:
                synthesize_speech("Speak this")
        self.assertEqual(unconfigured.exception.status, 503)
        secret = "do-not-leak-this-key"
        with patch.object(speech_service, "GEMINI_API_KEY", secret), patch(
            "services.speech_synthesis.genai.Client",
            side_effect=RuntimeError(f"provider exploded with {secret}"),
        ), self.assertLogs("veyro.speech_synthesis", level="WARNING") as logs:
            with self.assertRaises(SpeechSynthesisError) as provider:
                synthesize_speech("Speak this")
        self.assertEqual(provider.exception.code, "speech_synthesis_unavailable")
        self.assertNotIn(secret, str(provider.exception))
        self.assertNotIn(secret, "\n".join(logs.output))

    def test_provider_model_404_is_visible_as_model_unavailable(self):
        error = RuntimeError("not found")
        error.status_code = 404
        failure = speech_service._provider_error(error)
        self.assertEqual(failure.code, "speech_synthesis_model_unavailable")
        self.assertEqual(failure.status, 503)
        self.assertFalse(failure.retryable)


class SpeechSynthesisRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app_module.app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email = f"tts-{suffix}@example.com"
        create_user(f"tts{suffix}", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conversation = create_conversation(self.user["id"], "TTS test")
        with self.client.session_transaction() as session:
            session["user_id"] = self.user["id"]
            session["role"] = "user"
            session["conversation_id"] = self.conversation

    def tearDown(self):
        delete_user(self.user["id"])

    def test_route_requires_authentication(self):
        response = app_module.app.test_client().post(
            "/api/speech/synthesis", json={"text": "hello"}
        )
        self.assertEqual(response.status_code, 401)

    @patch("app.enforce_limit", return_value=None)
    @patch("app.synthesize_speech_chunk")
    def test_route_returns_non_cacheable_browser_playable_wav_chunk(self, synthesize_chunk, limited):
        wav_bytes = pcm_to_wav(b"\x00\x00" * 240)
        synthesize_chunk.return_value = speech_service.SpeechSynthesisResult(
            audio_bytes=wav_bytes,
            mime_type="audio/wav",
            prepared_text="नमस्ते Veyro",
            model="test-model",
            voice_profile="female",
            provider_voice="Kore",
            language_hint="hinglish",
            provider_style_applied=True,
        )
        response = self.client.post(
            "/api/speech/synthesis", json={
                "text": "नमस्ते Veyro",
                "chunk_index": 0,
                "voice_engine": "test-model",
                "correlation_id": "voice-correlation-12345678",
            }
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "audio/wav")
        self.assertEqual(response.data, wav_bytes)
        self.assertEqual(response.headers["X-Veyro-Speech-Chunk"], "0")
        self.assertEqual(response.headers["X-Veyro-Speech-Chunk-Count"], "1")
        self.assertEqual(response.headers["X-Veyro-Speech-Engine"], "test-model")
        self.assertEqual(response.headers["X-Veyro-Voice-Profile"], "female")
        self.assertEqual(response.headers["X-Veyro-Provider-Voice"], "Kore")
        self.assertEqual(response.headers["X-Veyro-Speech-Language"], "hinglish")
        self.assertEqual(response.headers["X-Veyro-Speech-Style-Applied"], "true")
        self.assertEqual(response.headers["X-Veyro-TTS-Provider-Ms"], "0")
        self.assertEqual(response.headers["X-Veyro-TTS-Wav-Ms"], "0")
        self.assertGreaterEqual(int(response.headers["X-Veyro-TTS-Flask-Ms"]), 0)
        self.assertEqual(response.headers["X-Veyro-TTS-Attempts"], "1")
        self.assertEqual(
            response.headers["X-Veyro-Voice-Correlation-Id"],
            "voice-correlation-12345678",
        )
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response.headers["Content-Disposition"], "inline")
        limited.assert_called_once_with("speech_synthesis_user", self.user["id"])
        synthesize_chunk.assert_called_once()
        self.assertEqual(synthesize_chunk.call_args.kwargs["preferred_model"], "test-model")
        self.assertEqual(synthesize_chunk.call_args.kwargs["speaking_style"].contract, "veyro.speaking-style.v1")

    @patch("app.enforce_limit", return_value=None)
    @patch("app.synthesize_speech_chunk")
    def test_route_rejects_invalid_correlation_before_provider_call(self, synthesize_chunk, _limited):
        response = self.client.post(
            "/api/speech/synthesis",
            json={"text": "Hello", "correlation_id": "contains private spaces"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "invalid_voice_correlation")
        synthesize_chunk.assert_not_called()

    @patch("app.enforce_limit", return_value=None)
    @patch("app.synthesize_speech_chunk")
    def test_saved_male_profile_reaches_tts_service(self, synthesize_chunk, _limited):
        self.client.patch("/api/settings", json={"voice_profile": "male"})
        synthesize_chunk.return_value = speech_service.SpeechSynthesisResult(
            pcm_to_wav(b"\x00\x00" * 240), "audio/wav", "Hello", "test-model", "male", 12,
        )
        response = self.client.post(
            "/api/speech/synthesis",
            json={"text": "Hello", "chunk_index": 0, "voice_profile": "male"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["X-Veyro-Voice-Profile"], "male")
        self.assertEqual(response.headers["X-Veyro-Speech-Provider"], "primary")
        self.assertEqual(response.headers["Server-Timing"], "tts;dur=12")
        self.assertEqual(synthesize_chunk.call_args.kwargs["voice_profile"], "male")

    @patch("app.enforce_limit", return_value=None)
    @patch("app.synthesize_speech_chunk")
    def test_route_returns_prepared_current_chunk_only_after_cloud_chain_exhaustion(
        self, synthesize_chunk, _limited
    ):
        synthesize_chunk.side_effect = SpeechSynthesisError(
            "speech_synthesis_fallback_exhausted",
            "Cloud voice is temporarily unavailable. Veyro will try device speech.",
            503,
            True,
            9,
            True,
            ("primary_429", "secondary_429"),
        )
        response = self.client.post(
            "/api/speech/synthesis",
            json={"text": "## नमस्ते **Veyro**", "chunk_index": 0},
        )
        self.assertEqual(response.status_code, 503)
        payload = response.get_json()
        self.assertEqual(payload["fallback_reasons"], ["primary_429", "secondary_429"])
        self.assertEqual(payload["tts_attempts"], 2)
        self.assertEqual(payload["voice_fallback_mode"], "browser")
        self.assertEqual(payload["browser_fallback"]["text"], "नमस्ते Veyro")
        self.assertEqual(payload["browser_fallback"]["chunk"], 0)
        self.assertEqual(payload["browser_fallback"]["chunk_count"], 1)

    @patch("app.enforce_limit", return_value=None)
    @patch("app.synthesize_speech_chunk")
    def test_text_only_preference_never_authorizes_browser_speech(
        self, synthesize_chunk, _limited
    ):
        self.client.patch("/api/settings", json={"voice_fallback_mode": "text_only"})
        synthesize_chunk.side_effect = SpeechSynthesisError(
            "speech_synthesis_fallback_exhausted",
            "Cloud voice is temporarily unavailable.",
            503,
            True,
            3,
            True,
            ("primary_503",),
        )
        response = self.client.post(
            "/api/speech/synthesis",
            json={"text": "The complete answer remains in chat.", "chunk_index": 0},
        )
        self.assertEqual(response.status_code, 503)
        payload = response.get_json()
        self.assertEqual(payload["voice_fallback_mode"], "text_only")
        self.assertNotIn("browser_fallback", payload)

    @patch("app.enforce_limit", return_value=None)
    def test_route_rejects_invalid_json_and_exposes_safe_service_errors(self, _limited):
        invalid = self.client.post(
            "/api/speech/synthesis", data="not-json", content_type="application/json"
        )
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(invalid.get_json()["error_code"], "invalid_speech_request")
        with patch(
            "app.split_speech_text",
            side_effect=SpeechSynthesisError(
                "speech_text_too_long", "This response is too long.", 413, False
            ),
        ):
            rejected = self.client.post(
                "/api/speech/synthesis", json={"text": "long response"}
            )
        self.assertEqual(rejected.status_code, 413)
        self.assertEqual(rejected.get_json()["error_code"], "speech_text_too_long")
        self.assertFalse(rejected.get_json()["retryable"])

    @patch("app.enforce_limit")
    def test_route_honors_dedicated_user_rate_limit(self, limited):
        limited.return_value = ({"error": "slow down"}, 429)
        response = self.client.post(
            "/api/speech/synthesis", json={"text": "hello"}
        )
        self.assertEqual(response.status_code, 429)
        limited.assert_called_once_with("speech_synthesis_user", self.user["id"])


class SpeechSynthesisSecretBoundaryTests(unittest.TestCase):
    def test_provider_secret_and_model_configuration_never_enter_public_assets(self):
        public = "\n".join(
            path.read_text(encoding="utf-8")
            for path in (
                ROOT / "templates" / "index_v2.html",
                ROOT / "static" / "voice_mode.js",
                ROOT / "static" / "voice_mode.css",
            )
        )
        self.assertNotIn("GEMINI_API_KEY", public)
        self.assertNotIn("VEYRO_TTS_GEMINI_MODEL", public)
        self.assertNotIn("gemini-3.1-flash-tts-preview", public)
        env_example = (ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertIn("VEYRO_TTS_PRIMARY_MODEL=gemini-3.8-flash-tts", env_example)
        self.assertIn("VEYRO_TTS_FALLBACK_MODEL=gemini-3.8-flash-lite-tts", env_example)
        self.assertIn("VEYRO_TTS_FEMALE_VOICE=Kore", env_example)
        self.assertIn("VEYRO_TTS_MALE_VOICE=Charon", env_example)


if __name__ == "__main__":
    unittest.main()
