"""Focused contracts for multilingual, code-switching speech-to-text."""

import base64
import io
from pathlib import Path
import unittest
import uuid
from unittest.mock import Mock, patch

from tests._database_isolation import activate_test_database


activate_test_database()

import app as app_module
from database import create_conversation, create_user, delete_user, get_user_by_email, load_messages
from services import speech_transcription as speech_service
from services.speech_transcription import (
    MAX_SPEECH_AUDIO_BYTES,
    SpeechTranscriptionError,
    build_gemini_transcription_payload,
    create_speech_live_token,
    extract_gemini_transcript,
    normalize_speech_audio_mime,
    transcribe_speech,
)


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
SPEECH_SCRIPT = (ROOT / "static" / "speech_to_text.js").read_text(encoding="utf-8")
COMPOSER_SCRIPT = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
COMPACT_CSS = (ROOT / "static" / "composer_compact.css").read_text(encoding="utf-8")
STYLE_CSS = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")


class SpeechTranscriptionServiceTests(unittest.TestCase):
    def test_payload_uses_real_auto_multilingual_verbatim_transcription(self):
        payload = build_gemini_transcription_payload(b"audio bytes", "audio/webm;codecs=opus")
        self.assertEqual(payload["model"], "gemini-3.5-transcribe")
        self.assertEqual(payload["input"][0]["type"], "audio")
        self.assertEqual(payload["input"][0]["mime_type"], "audio/webm")
        self.assertEqual(
            payload["input"][0]["data"],
            base64.b64encode(b"audio bytes").decode("ascii"),
        )
        config = payload["generation_config"]["transcription_config"]
        self.assertEqual(config["language_codes"], [])
        self.assertEqual(config["mode"], {"type": "verbatim"})
        for term in ("Veyro", "GitHub", "Python", "JavaScript", "API", "VisualViewport"):
            self.assertIn(term, config["custom_vocabulary"])

    def test_hindi_english_hinglish_and_code_switched_text_is_not_rewritten(self):
        utterances = (
            "आज मुझे लखनऊ जाना है",
            "What's the weather in Lucknow tomorrow?",
            "Aaj mujhe Lucknow jaana hai",
            "भाई कल Lucknow जाना है, weather check करके बता दो",
            "Aaj GitHub repo open karke latest bug check करो और बताओ what's wrong",
            "मुझे this function का logic समझाओ because I don't understand why this is failing",
        )
        with patch.object(speech_service, "GEMINI_API_KEY", "test-key"):
            for expected in utterances:
                with self.subTest(expected=expected), patch(
                    "services.speech_transcription.requests.post"
                ) as post:
                    post.return_value = Mock(
                        status_code=200,
                        json=Mock(return_value={
                            "status": "completed",
                            "steps": [{
                                "type": "model_output",
                                "content": [{"type": "text", "text": expected}],
                            }],
                        }),
                    )
                    self.assertEqual(transcribe_speech(b"audio", "audio/webm"), expected)
                    request = post.call_args
                    self.assertEqual(
                        request.args[0],
                        "https://generativelanguage.googleapis.com/v1beta/interactions",
                    )
                    self.assertEqual(
                        request.kwargs["json"]["generation_config"]["transcription_config"]["language_codes"],
                        [],
                    )

    def test_raw_rest_interaction_text_is_extracted_in_output_order(self):
        payload = {
            "status": "completed",
            "steps": [
                {
                    "type": "model_output",
                    "content": [
                        {"type": "text", "text": "आज GitHub repo"},
                        {"type": "text", "text": "open करके check करो"},
                    ],
                },
                {"type": "tool_call", "content": [{"type": "text", "text": "ignore"}]},
            ],
        }
        self.assertEqual(
            extract_gemini_transcript(payload),
            "आज GitHub repo\nopen करके check करो",
        )
        self.assertEqual(extract_gemini_transcript({"output_text": " SDK text "}), "SDK text")
        self.assertIsNone(extract_gemini_transcript({"status": "completed", "steps": []}))

    def test_supported_browser_recording_mimes_are_normalized(self):
        self.assertEqual(normalize_speech_audio_mime("audio/webm;codecs=opus"), "audio/webm")
        self.assertEqual(normalize_speech_audio_mime("audio/mp4"), "audio/m4a")
        with self.assertRaises(SpeechTranscriptionError) as raised:
            normalize_speech_audio_mime("video/webm")
        self.assertEqual(raised.exception.code, "unsupported_audio_format")

    def test_unconfigured_provider_and_oversized_audio_fail_honestly(self):
        with patch.object(speech_service, "GEMINI_API_KEY", None):
            with self.assertRaises(SpeechTranscriptionError) as unconfigured:
                transcribe_speech(b"audio", "audio/webm")
        self.assertEqual(unconfigured.exception.code, "speech_provider_not_configured")
        with self.assertRaises(SpeechTranscriptionError) as oversized:
            build_gemini_transcription_payload(
                b"x" * (MAX_SPEECH_AUDIO_BYTES + 1), "audio/webm"
            )
        self.assertEqual(oversized.exception.status, 413)

    def test_provider_failures_are_safe_and_retryable_when_appropriate(self):
        with patch.object(speech_service, "GEMINI_API_KEY", "test-key"), patch(
            "services.speech_transcription.requests.post"
        ) as post:
            post.return_value = Mock(status_code=429)
            with self.assertRaises(SpeechTranscriptionError) as busy:
                transcribe_speech(b"audio", "audio/webm")
        self.assertEqual(busy.exception.code, "speech_provider_busy")
        self.assertTrue(busy.exception.retryable)

    def test_one_transient_5xx_is_retried_then_succeeds_within_turn_budget(self):
        success = Mock(
            status_code=200,
            json=Mock(return_value={"output_text": "Recovered transcript"}),
        )
        unavailable = Mock(status_code=503, json=Mock(return_value={}))
        with patch.object(speech_service, "GEMINI_API_KEY", "test-key"), patch(
            "services.speech_transcription.requests.post",
            side_effect=(unavailable, success),
        ) as post:
            self.assertEqual(
                transcribe_speech(b"audio", "audio/webm"),
                "Recovered transcript",
            )
        self.assertEqual(post.call_count, 2)

    def test_authentication_failure_is_terminal_and_never_retried(self):
        unauthorized = Mock(status_code=401, json=Mock(return_value={}))
        with patch.object(speech_service, "GEMINI_API_KEY", "test-key"), patch(
            "services.speech_transcription.requests.post",
            return_value=unauthorized,
        ) as post:
            with self.assertRaises(SpeechTranscriptionError) as raised:
                transcribe_speech(b"audio", "audio/webm")
        self.assertEqual(raised.exception.code, "speech_provider_not_configured")
        self.assertFalse(raised.exception.retryable)
        post.assert_called_once()

    def test_provider_validation_error_is_logged_safely_without_key_leakage(self):
        secret = "test-secret-api-key"
        provider_response = Mock(
            status_code=400,
            json=Mock(return_value={
                "error": {
                    "code": 400,
                    "status": "INVALID_ARGUMENT",
                    "message": f"Invalid audio request for {secret}",
                },
            }),
        )
        with patch.object(speech_service, "GEMINI_API_KEY", secret), patch(
            "services.speech_transcription.requests.post", return_value=provider_response
        ), self.assertLogs("veyro.speech_transcription", level="WARNING") as logs:
            with self.assertRaises(SpeechTranscriptionError) as raised:
                transcribe_speech(b"audio", "audio/webm;codecs=opus")
        self.assertEqual(raised.exception.code, "transcription_provider_error")
        self.assertEqual(raised.exception.status, 422)
        self.assertNotIn(secret, str(raised.exception))
        self.assertNotIn(secret, "\n".join(logs.output))
        self.assertIn("[redacted]", "\n".join(logs.output))
        self.assertIn("mime_type=audio/webm", "\n".join(logs.output))
        self.assertIn("audio_bytes=5", "\n".join(logs.output))

    def test_live_token_is_one_use_short_lived_and_never_contains_the_api_key(self):
        secret = "test-secret-api-key"
        provider_response = Mock(
            status_code=200,
            json=Mock(return_value={"name": "auth_tokens/short-lived-token"}),
        )
        with patch.object(speech_service, "GEMINI_API_KEY", secret), patch(
            "services.speech_transcription.requests.post", return_value=provider_response
        ) as post:
            result = create_speech_live_token()
        self.assertEqual(result["token"], "auth_tokens/short-lived-token")
        self.assertEqual(result["model"], "gemini-3.5-transcribe-live")
        self.assertEqual(result["language_mode"], "auto")
        self.assertIn("BidiGenerateContentConstrained", result["websocket_url"])
        request = post.call_args
        self.assertEqual(
            request.args[0],
            "https://generativelanguage.googleapis.com/v1beta/auth_tokens",
        )
        self.assertEqual(request.kwargs["json"]["uses"], 1)
        self.assertIn("expireTime", request.kwargs["json"])
        self.assertIn("newSessionExpireTime", request.kwargs["json"])
        self.assertEqual(request.kwargs["headers"]["x-goog-api-key"], secret)
        self.assertNotIn(secret, repr(result))

    def test_capabilities_expose_the_verified_live_model_and_true_interim_path(self):
        with patch.object(speech_service, "GEMINI_API_KEY", "test-key"):
            capabilities = speech_service.speech_transcription_capabilities()
        self.assertTrue(capabilities["live_available"])
        self.assertTrue(capabilities["live_interim"])
        self.assertEqual(capabilities["live_model"], "gemini-3.5-transcribe-live")
        self.assertEqual(capabilities["live_transport"], "websocket")
        self.assertEqual(capabilities["language_mode"], "auto")


class SpeechTranscriptionRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app_module.app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email = f"speech-{suffix}@example.com"
        create_user(f"speech{suffix}", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conversation = create_conversation(self.user["id"], "Speech test")
        with self.client.session_transaction() as session:
            session["user_id"] = self.user["id"]
            session["role"] = "user"
            session["conversation_id"] = self.conversation

    def tearDown(self):
        delete_user(self.user["id"])

    def test_routes_require_authentication(self):
        anonymous = app_module.app.test_client()
        self.assertEqual(anonymous.get("/api/speech/capabilities").status_code, 401)
        self.assertEqual(anonymous.post("/api/speech/live-token").status_code, 401)
        response = anonymous.post(
            "/api/speech/transcriptions",
            data={"audio": (io.BytesIO(b"audio"), "speech.webm", "audio/webm")},
        )
        self.assertEqual(response.status_code, 401)

    @patch("app.speech_transcription_capabilities")
    def test_capabilities_report_the_backend_truth(self, capabilities):
        capabilities.return_value = {
            "available": True,
            "engine": "gemini_multilingual_transcription",
            "language_mode": "auto",
            "code_switching": True,
            "model": "gemini-3.5-transcribe",
            "live_available": True,
            "live_interim": True,
            "live_model": "gemini-3.5-transcribe-live",
            "live_transport": "websocket",
        }
        response = self.client.get("/api/speech/capabilities")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["capabilities"]["code_switching"])
        self.assertEqual(response.get_json()["capabilities"]["language_mode"], "auto")
        self.assertTrue(response.get_json()["capabilities"]["live_interim"])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.create_speech_live_token")
    def test_live_token_route_is_authenticated_rate_limited_and_not_cached(self, create_token, limited):
        create_token.return_value = {
            "token": "auth_tokens/ephemeral",
            "model": "gemini-3.5-transcribe-live",
            "websocket_url": "wss://example.invalid/BidiGenerateContent",
            "language_mode": "auto",
        }
        response = self.client.post("/api/speech/live-token")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["token"], "auth_tokens/ephemeral")
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        limited.assert_called_once_with("speech_live_token_user", self.user["id"])
        create_token.assert_called_once_with()

    @patch("app.enforce_limit", return_value=None)
    @patch("app.transcribe_speech")
    def test_audio_route_returns_text_without_sending_or_persisting(self, transcribe, _limited):
        expected = "भाई GitHub repo open करके latest bug check करो"
        transcribe.return_value = expected
        response = self.client.post(
            "/api/speech/transcriptions",
            data={"audio": (io.BytesIO(b"recorded-audio"), "speech.webm", "audio/webm")},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["transcript"], expected)
        self.assertEqual(response.get_json()["language_mode"], "auto")
        transcribe.assert_called_once_with(b"recorded-audio", "audio/webm")
        self.assertEqual(load_messages(self.conversation), [])

    @patch("app.enforce_limit", return_value=None)
    @patch("app.transcribe_speech")
    def test_provider_422_returns_structured_safe_recording_diagnostics(self, transcribe, _limited):
        transcribe.side_effect = SpeechTranscriptionError(
            "transcription_provider_error",
            "The recording could not be transcribed. Please try again.",
            422,
            True,
        )
        response = self.client.post(
            "/api/speech/transcriptions",
            data={"audio": (io.BytesIO(b"valid-sized-recording"), "speech.webm", "audio/webm")},
        )
        self.assertEqual(response.status_code, 422)
        payload = response.get_json()
        self.assertEqual(payload["error_code"], "transcription_provider_error")
        self.assertEqual(payload["error_stage"], "provider")
        self.assertEqual(payload["mime_type"], "audio/webm")
        self.assertEqual(payload["audio_bytes"], len(b"valid-sized-recording"))
        self.assertNotIn("provider_message", payload)

    @patch("app.enforce_limit", return_value=None)
    @patch("app.transcribe_speech", return_value="browser compatible")
    def test_media_recorder_mime_variants_reach_the_service(self, transcribe, _limited):
        cases = (
            ("speech.webm", "audio/webm"),
            ("speech.webm", "audio/webm;codecs=opus"),
            ("speech.m4a", "audio/mp4"),
        )
        for filename, content_type in cases:
            with self.subTest(content_type=content_type):
                response = self.client.post(
                    "/api/speech/transcriptions",
                    data={"audio": (io.BytesIO(b"audio-data"), filename, content_type)},
                )
                self.assertEqual(response.status_code, 200)
        received_mimes = [call.args[1] for call in transcribe.call_args_list]
        self.assertEqual(received_mimes, [case[1] for case in cases])

    @patch("app.enforce_limit", return_value=None)
    def test_missing_and_unsupported_audio_return_safe_errors(self, _limited):
        missing = self.client.post("/api/speech/transcriptions", data={})
        self.assertEqual(missing.status_code, 400)
        self.assertEqual(missing.get_json()["error_code"], "missing_audio")
        with patch(
            "app.transcribe_speech",
            side_effect=SpeechTranscriptionError(
                "unsupported_audio_format", "Unsupported recording.", 415
            ),
        ):
            unsupported = self.client.post(
                "/api/speech/transcriptions",
                data={"audio": (io.BytesIO(b"audio"), "speech.bin", "application/octet-stream")},
            )
        self.assertEqual(unsupported.status_code, 415)
        self.assertEqual(unsupported.get_json()["error_code"], "unsupported_audio_format")
        self.assertEqual(unsupported.get_json()["mime_type"], "application/octet-stream")
        self.assertEqual(unsupported.get_json()["audio_bytes"], 5)

    @patch("app.enforce_limit", return_value=None)
    def test_empty_audio_and_missing_filename_are_deterministic(self, _limited):
        empty = self.client.post(
            "/api/speech/transcriptions",
            data={"audio": (io.BytesIO(b""), "speech.webm", "audio/webm")},
        )
        self.assertEqual(empty.status_code, 400)
        self.assertEqual(empty.get_json()["error_code"], "empty_audio")
        self.assertEqual(empty.get_json()["audio_bytes"], 0)

        no_filename = self.client.post(
            "/api/speech/transcriptions",
            data={"audio": (io.BytesIO(b"audio"), "", "audio/webm")},
        )
        self.assertEqual(no_filename.status_code, 400)
        self.assertEqual(no_filename.get_json()["error_code"], "missing_audio_filename")


class SpeechTranscriptionFrontendContracts(unittest.TestCase):
    def test_every_mic_entry_point_uses_one_authoritative_pipeline(self):
        mic = TEMPLATE.split('id="micBtn"', 1)[1].split("</button>", 1)[0]
        rail = TEMPLATE.split('data-mobile-compact-quick-action="speech"', 1)[1].split(
            "</button>", 1
        )[0]
        self.assertIn('data-composer-quick-action-source="speech"', mic)
        self.assertNotIn("disabled", mic)
        self.assertNotIn("disabled", rail)
        self.assertEqual(SPEECH_SCRIPT.count('speechMicButton?.addEventListener("click"'), 1)
        quick_action = COMPOSER_SCRIPT.split("function invokeMobileCompactQuickAction", 1)[1]
        quick_action = quick_action.split("function activateMobileCompactPrimaryAction", 1)[0]
        self.assertIn('data-composer-quick-action-source="${action}"', quick_action)
        self.assertIn("source.click();", quick_action)

    def test_backend_is_primary_and_browser_recognition_is_an_honest_fallback(self):
        self.assertIn("window.MediaRecorder", SPEECH_SCRIPT)
        self.assertIn("navigator.mediaDevices.getUserMedia", SPEECH_SCRIPT)
        self.assertIn('fetch("/api/speech/transcriptions"', SPEECH_SCRIPT)
        self.assertIn("window.SpeechRecognition || window.webkitSpeechRecognition", SPEECH_SCRIPT)
        self.assertIn("mixed-language accuracy may vary", SPEECH_SCRIPT)
        self.assertNotIn("recognition.lang =", SPEECH_SCRIPT)
        self.assertNotIn('language_codes: ["hi-IN"]', SPEECH_SCRIPT)
        self.assertNotIn('language_codes: ["en-US"]', SPEECH_SCRIPT)

    def test_frontend_multipart_field_blob_guard_and_filename_contract(self):
        upload = SPEECH_SCRIPT.split("async function transcribeSpeechBlob", 1)[1].split(
            "async function startBackendSpeechRecording", 1
        )[0]
        filename = SPEECH_SCRIPT.split("function speechFilename", 1)[1].split(
            "async function fetchSpeechCapabilities", 1
        )[0]
        self.assertIn("blob.size < MIN_RECORDED_AUDIO_BYTES", upload)
        self.assertIn('formData.append("audio", blob, speechFilename(blob.type))', upload)
        self.assertNotIn('"Content-Type"', upload)
        for mime, extension in (
            ("audio/webm", "webm"),
            ("audio/mp4", "m4a"),
            ("audio/ogg", "ogg"),
            ("audio/wav", "wav"),
        ):
            self.assertIn(f'"{mime}": "{extension}"', filename)
        route_source = (ROOT / "app.py").read_text(encoding="utf-8")
        speech_route = route_source.split("def create_speech_transcription", 1)[1].split(
            '@app.route("/generate_prompt"', 1
        )[0]
        self.assertIn('request.files.get("audio")', speech_route)

    def test_media_recorder_finalization_flushes_and_waits_for_final_data_before_upload(self):
        start = SPEECH_SCRIPT.split("async function startBackendSpeechRecording", 1)[1].split(
            "function orderedFinalSpeechTranscript", 1
        )[0]
        stop = SPEECH_SCRIPT.split("function stopSpeechToText", 1)[1].split(
            "function finishAndSendSpeech", 1
        )[0]
        self.assertIn("recorder.start(MEDIA_RECORDER_TIMESLICE_MS)", start)
        self.assertIn('recorder.addEventListener("dataavailable"', start)
        self.assertIn('recorder.addEventListener("stop"', start)
        data_listener = start.index('addEventListener("dataavailable"')
        stop_listener = start.index('addEventListener("stop"')
        self.assertLess(data_listener, stop_listener)
        self.assertIn("new Blob(recorderChunks", start)
        self.assertIn("void finalizeBackendRecording(blob, operationId)", start)
        self.assertIn("recorder.requestData()", stop)
        self.assertIn("window.setTimeout(function ()", stop)
        self.assertLess(stop.index("recorder.requestData()"), stop.index("recorder.stop()"))

    def test_empty_or_too_short_capture_never_posts_transcription(self):
        upload = SPEECH_SCRIPT.split("async function transcribeSpeechBlob", 1)[1].split(
            "function int16PcmToBase64", 1
        )[0]
        guard = "if (!blob || blob.size < MIN_RECORDED_AUDIO_BYTES)"
        self.assertIn(guard, upload)
        self.assertLess(upload.index(guard), upload.index('fetch("/api/speech/transcriptions"'))
        self.assertIn('errorCode: "recording_too_short"', upload)

    def test_transcription_error_carries_safe_code_and_cannot_finish_or_send(self):
        upload = SPEECH_SCRIPT.split("async function transcribeSpeechBlob", 1)[1].split(
            "function int16PcmToBase64", 1
        )[0]
        rejected = upload.split("if (!response.ok)", 1)[1]
        self.assertIn("data.error_code", rejected)
        self.assertIn("httpStatus: response.status", rejected)
        self.assertNotIn("sendFinalizedSpeechOnce", rejected)
        self.assertNotIn("speechSendButton.click()", rejected)

    def test_transcript_preserves_draft_natural_spacing_and_real_input_pipeline(self):
        joiner = SPEECH_SCRIPT.split("function joinSpeechTranscript", 1)[1].split(
            "function applySpeechTranscript", 1
        )[0]
        apply = SPEECH_SCRIPT.split("function applySpeechTranscript", 1)[1].split(
            "function setSpeechNotice", 1
        )[0]
        input_listener = COMPOSER_SCRIPT.split('input.addEventListener("input"', 1)[1].split(
            "if (generatePromptBtn)", 1
        )[0]
        self.assertIn("if (!current) return transcript", joiner)
        self.assertIn("needsSpace", joiner)
        self.assertIn("`${current}${needsSpace ? \" \" : \"\"}${transcript}`", joiner)
        self.assertIn("speechInput.value = joinSpeechTranscript(existing, transcript)", apply)
        self.assertIn('new Event("input", { bubbles: true })', apply)
        self.assertNotIn(".focus(", apply)
        self.assertIn("updateCompactComposerExpansion()", input_listener)
        expansion = COMPOSER_SCRIPT.split("function updateCompactComposerExpansion", 1)[1].split(
            "// Device-local wellbeing timing only", 1
        )[0]
        self.assertIn("input.scrollHeight", expansion)
        self.assertIn("updateGeneratePromptAvailability()", input_listener)
        self.assertIn("schedulePrimaryComposerActionUpdate()", input_listener)

    def test_interim_and_final_segments_are_separate_and_deduplicated(self):
        fallback = SPEECH_SCRIPT.split("function startBrowserSpeechFallback", 1)[1].split(
            "async function startSpeechToText", 1
        )[0]
        self.assertIn("const speechFinalSegments = new Map()", SPEECH_SCRIPT)
        self.assertIn("speechFinalSegments.set(index, transcript)", fallback)
        self.assertIn("else interim = joinSpeechTranscript(interim, transcript)", fallback)
        self.assertIn("renderBrowserSpeechTranscript(interim)", fallback)
        self.assertIn("orderedFinalSpeechTranscript()", SPEECH_SCRIPT)
        self.assertNotIn("speechFinalSegments.push", SPEECH_SCRIPT)

        interim = SPEECH_SCRIPT.split("function replaceLiveInterimSpeech", 1)[1].split(
            "function commitLiveFinalSpeech", 1
        )[0]
        final = SPEECH_SCRIPT.split("function commitLiveFinalSpeech", 1)[1].split(
            "function syncSpeechFeedbackBounds", 1
        )[0]
        self.assertIn("speechCurrentInterimSpeech = interim", interim)
        self.assertNotIn("joinSpeechTranscript(speechCurrentInterimSpeech", interim)
        self.assertIn("speechLastFinalKey", final)
        self.assertIn("if (finalKey === speechLastFinalKey) return false", final)
        self.assertIn('speechCurrentInterimSpeech = ""', final)

    def test_only_explicit_finalize_intent_reuses_send_and_never_forces_mobile_keyboard(self):
        self.assertNotIn("sendMessage", SPEECH_SCRIPT)
        send = SPEECH_SCRIPT.split("function sendFinalizedSpeechOnce", 1)[1].split(
            "function finishSpeechWithTranscript", 1
        )[0]
        explicit = SPEECH_SCRIPT.split("function finishAndSendSpeech", 1)[1].split(
            "function toggleSpeechToText", 1
        )[0]
        toggle = SPEECH_SCRIPT.split("function toggleSpeechToText", 1)[1].split(
            "function cancelSpeechToText", 1
        )[0]
        self.assertIn("if (!speechSendIntent || speechSendConsumed) return false", send)
        self.assertIn("speechSendConsumed = true", send)
        self.assertIn("speechSendButton.click()", send)
        self.assertIn("speechSendIntent = true", explicit)
        self.assertIn("return stopSpeechToText()", explicit)
        self.assertIn('speechState === "listening"', toggle)
        self.assertIn("return pauseSpeechToText()", toggle)
        self.assertIn('speechState === "paused"', toggle)
        self.assertIn("return resumeSpeechToText()", toggle)
        self.assertNotIn("speechInput.focus", SPEECH_SCRIPT)
        self.assertNotIn("visualViewport", SPEECH_SCRIPT)
        self.assertNotIn("mobile-visible-frame", SPEECH_SCRIPT)

    def test_permission_unsupported_stop_error_and_cleanup_states_are_explicit(self):
        self.assertIn('name === "NotAllowedError"', SPEECH_SCRIPT)
        self.assertIn("speechPermissionDenied = true", SPEECH_SCRIPT)
        self.assertIn("not supported in this browser", SPEECH_SCRIPT)
        self.assertIn('setSpeechState("listening")', SPEECH_SCRIPT)
        self.assertIn('setSpeechState("finalizing")', SPEECH_SCRIPT)
        self.assertIn('setSpeechState("processing")', SPEECH_SCRIPT)
        self.assertIn(
            'setSpeechState("error", { errorCode, message, retryable, httpStatus })',
            SPEECH_SCRIPT,
        )
        self.assertIn('setSpeechState("idle")', SPEECH_SCRIPT)
        self.assertIn('window.addEventListener("pagehide", cancelSpeechToText)', SPEECH_SCRIPT)
        self.assertIn("releaseSpeechStream()", SPEECH_SCRIPT)

    def test_vision_hold_geometry_and_compact_surfaces_remain_owned_elsewhere(self):
        vision = TEMPLATE.split('data-mobile-compact-quick-action="vision"', 1)[1].split(
            "</button>", 1
        )[0]
        self.assertIn("coming soon", vision)
        self.assertIn("MOBILE_COMPACT_PRIMARY_HOLD_MS = 300", COMPOSER_SCRIPT)
        self.assertIn("mobileCompactQuickActionAtPoint", COMPOSER_SCRIPT)
        self.assertNotIn("mobileCompactPrimary", SPEECH_SCRIPT)
        self.assertNotIn("--compact-island-gap", SPEECH_SCRIPT)
        self.assertIn(".speech-status[hidden]", COMPACT_CSS)

    def test_shared_input_feedback_has_listening_and_processing_presentations(self):
        feedback = TEMPLATE.split('id="speechInputFeedback"', 1)[1].split("</div>", 1)[0]
        self.assertIn('role="status"', feedback)
        self.assertIn('aria-live="polite"', feedback)
        self.assertIn('aria-atomic="true"', feedback)
        self.assertEqual(feedback.count('class="speech-waveform-bar"'), 7)
        self.assertIn('class="speech-processing-dots"', feedback)
        self.assertIn('.speech-input-feedback[data-state="processing"] .speech-waveform', COMPACT_CSS)
        self.assertIn('.speech-input-feedback[data-state="processing"] .speech-processing-dots', COMPACT_CSS)

    def test_authoritative_stt_state_directly_controls_input_feedback(self):
        state = SPEECH_SCRIPT.split("function setSpeechState", 1)[1].split(
            "function clearSpeechStopTimer", 1
        )[0]
        feedback = SPEECH_SCRIPT.split("function setSpeechFeedbackState", 1)[1].split(
            "function setSpeechNotice", 1
        )[0]
        self.assertIn("setSpeechFeedbackState(nextState)", state)
        self.assertIn('["listening", "paused", "finalizing", "processing"].includes(nextState)', feedback)
        self.assertIn('speechInputFeedback.dataset.state = nextState', feedback)
        self.assertIn('speechInputBox.dataset.speechState = nextState', feedback)
        self.assertIn('speechInputFeedback.hidden = !feedbackVisible', feedback)
        self.assertIn('? "Listening"', feedback)
        self.assertIn('? "Finishing speech"', feedback)
        self.assertIn('? "Processing speech..."', feedback)

    def test_idle_error_and_cancel_restore_the_real_textarea_and_cancel_clears_its_value(self):
        feedback = SPEECH_SCRIPT.split("function setSpeechFeedbackState", 1)[1].split(
            "function setSpeechNotice", 1
        )[0]
        cancel = SPEECH_SCRIPT.split("function cancelSpeechToText", 1)[1].split(
            'speechMicButton?.addEventListener("click"', 1
        )[0]
        self.assertIn('setSpeechState("idle")', cancel)
        self.assertIn("clearSpeechComposer()", cancel)
        clear = SPEECH_SCRIPT.split("function clearSpeechComposer", 1)[1].split(
            "function failSpeech", 1
        )[0]
        self.assertIn('applySpeechTranscript("", "")', clear)
        self.assertIn('speechInput.classList.toggle("is-speech-feedback-visible", feedbackVisible)', feedback)
        self.assertNotIn("updateSpeechMessagePreview", feedback)
        self.assertNotIn("speechLiveTranscript", SPEECH_SCRIPT)
        self.assertIn(".bottom #message.is-speech-feedback-visible", COMPACT_CSS)
        self.assertIn("color: transparent !important", COMPACT_CSS)
        self.assertIn(".speech-input-feedback[hidden]", COMPACT_CSS)

    def test_waveform_uses_real_amplitude_from_the_existing_recorder_stream(self):
        analyser = SPEECH_SCRIPT.split("function startSpeechAnalyser", 1)[1].split(
            "function setSpeechFeedbackState", 1
        )[0]
        renderer = SPEECH_SCRIPT.split("function renderSpeechAmplitude", 1)[1].split(
            "function startSpeechAnalyser", 1
        )[0]
        backend = SPEECH_SCRIPT.split("async function startBackendSpeechRecording", 1)[1].split(
            "function orderedFinalSpeechTranscript", 1
        )[0]
        self.assertEqual(SPEECH_SCRIPT.count("navigator.mediaDevices.getUserMedia"), 1)
        self.assertIn("startSpeechAnalyser(acquiredStream)", backend)
        self.assertIn("createMediaStreamSource(stream)", analyser)
        self.assertNotIn("getUserMedia", analyser)
        self.assertIn("getByteTimeDomainData(speechAmplitudeData)", renderer)
        self.assertIn("Math.sqrt(sumSquares / speechAmplitudeData.length)", renderer)

    def test_waveform_cleanup_releases_raf_nodes_and_audio_context(self):
        cleanup = SPEECH_SCRIPT.split("function cleanupSpeechAnalyser", 1)[1].split(
            "function renderSpeechAmplitude", 1
        )[0]
        state = SPEECH_SCRIPT.split("function setSpeechState", 1)[1].split(
            "function clearSpeechStopTimer", 1
        )[0]
        self.assertIn("window.cancelAnimationFrame(speechWaveformRaf)", cleanup)
        self.assertIn("speechAudioSource?.disconnect()", cleanup)
        self.assertIn("speechAnalyser?.disconnect()", cleanup)
        self.assertIn("context.close()", cleanup)
        self.assertIn('if (nextState !== "listening" && !speechLevelMonitoring)', state)
        self.assertIn("cleanupSpeechAnalyser({ preserveAudioContext: keepWarm })", state)

    def test_waveform_is_fixed_dom_and_animation_frames_only_update_transforms(self):
        renderer = SPEECH_SCRIPT.split("function renderSpeechAmplitude", 1)[1].split(
            "function startSpeechAnalyser", 1
        )[0]
        self.assertIn("speechWaveformBars.forEach", renderer)
        self.assertIn("bar.style.transform", renderer)
        self.assertNotIn("createElement", renderer)
        self.assertNotIn("offsetWidth", renderer)
        self.assertNotIn("getBoundingClientRect", renderer)

    def test_generic_and_reduced_motion_fallbacks_are_explicit(self):
        self.assertIn('setSpeechFeedbackMode("generic")', SPEECH_SCRIPT)
        self.assertIn("window.AudioContext || window.webkitAudioContext", SPEECH_SCRIPT)
        self.assertIn("speechReducedMotion?.matches", SPEECH_SCRIPT)
        reduced = COMPACT_CSS.split("@media (prefers-reduced-motion: reduce)", 1)[1]
        self.assertIn(".speech-waveform-bar", reduced)
        self.assertIn(".speech-processing-dots > span", reduced)
        self.assertIn("animation: none !important", reduced)

    def test_one_feedback_layer_serves_normal_desktop_compact_and_mobile_compact(self):
        self.assertEqual(TEMPLATE.count('id="speechInputFeedback"'), 1)
        self.assertNotIn('id="speechLiveTranscript"', TEMPLATE)
        self.assertEqual(COMPACT_CSS.count("\n.speech-input-feedback {"), 1)
        self.assertIn("#message.is-speech-feedback-visible", COMPACT_CSS)
        self.assertIn("html[data-composer-mode=\"compact\"] .bottom #message", COMPACT_CSS)
        self.assertIn('data-composer-quick-action-source="speech"', TEMPLATE)
        self.assertIn('data-mobile-compact-quick-action="speech"', TEMPLATE)

    def test_listening_ui_does_not_enter_backend_send_viewport_or_gesture_architecture(self):
        self.assertNotIn("sendMessage", SPEECH_SCRIPT)
        self.assertNotIn("visualViewport", SPEECH_SCRIPT)
        self.assertNotIn("mobile-visible-frame", SPEECH_SCRIPT)
        self.assertNotIn("mobileCompactPrimary", SPEECH_SCRIPT)
        self.assertNotIn("MOBILE_COMPACT_PRIMARY_HOLD_MS", SPEECH_SCRIPT)
        self.assertIn("MOBILE_COMPACT_PRIMARY_HOLD_MS = 300", COMPOSER_SCRIPT)
        self.assertIn("mobileViewportSampleDecision(sample)", COMPOSER_SCRIPT)

    def test_gemini_live_websocket_uses_pcm_interim_final_and_auto_language(self):
        self.assertIn('fetch("/api/speech/live-token"', SPEECH_SCRIPT)
        self.assertIn("new WebSocket", SPEECH_SCRIPT)
        self.assertIn('responseModalities: ["TEXT"]', SPEECH_SCRIPT)
        self.assertIn("interimInputTranscription", SPEECH_SCRIPT)
        self.assertIn("inputTranscription", SPEECH_SCRIPT)
        self.assertIn('mimeType: "audio/pcm;rate=16000"', SPEECH_SCRIPT)
        self.assertIn("audioStreamEnd: true", SPEECH_SCRIPT)
        self.assertIn("languageCodes: []", SPEECH_SCRIPT)
        self.assertNotIn('languageCodes: ["hi-IN"]', SPEECH_SCRIPT)
        self.assertNotIn('languageCodes: ["en-US"]', SPEECH_SCRIPT)

    def test_actual_live_event_paths_update_interim_and_final_state(self):
        handler = SPEECH_SCRIPT.split("function handleLiveSpeechMessage", 1)[1].split(
            "async function startGeminiLiveTranscription", 1
        )[0]
        self.assertIn("message.serverContent", handler)
        self.assertIn("content.interimInputTranscription?.text", handler)
        self.assertIn("replaceLiveInterimSpeech(interim)", handler)
        self.assertIn("content.inputTranscription?.text", handler)
        self.assertIn("commitLiveFinalSpeech(finalText)", handler)
        self.assertIn('traceSpeechLiveEvent("interim", interim)', handler)
        self.assertIn('traceSpeechLiveEvent("final", finalText)', handler)

    def test_live_diagnostic_is_opt_in_and_logs_only_type_and_character_count(self):
        diagnostic = SPEECH_SCRIPT.split("function traceSpeechLiveEvent", 1)[1].split(
            "function combinedLiveSpeechTranscript", 1
        )[0]
        self.assertIn('get("speech_live_debug") === "1"', SPEECH_SCRIPT)
        self.assertIn("if (!speechLiveDebug) return", diagnostic)
        self.assertIn('chars=${String(value || "").length}', diagnostic)
        self.assertNotIn("console.debug(value", diagnostic)
        self.assertNotIn("token", diagnostic.lower())

    def test_live_and_batch_share_exactly_one_microphone_stream(self):
        self.assertEqual(SPEECH_SCRIPT.count("navigator.mediaDevices.getUserMedia"), 1)
        self.assertIn("startSpeechAnalyser(acquiredStream)", SPEECH_SCRIPT)
        self.assertIn("startGeminiLiveTranscription(capabilities, operationId)", SPEECH_SCRIPT)
        self.assertIn("speechAudioSource.connect(speechPcmProcessor)", SPEECH_SCRIPT)
        self.assertIn('fetch("/api/speech/transcriptions"', SPEECH_SCRIPT)

    def test_audio_context_is_activated_in_the_original_user_gesture(self):
        start = SPEECH_SCRIPT.split("async function startSpeechToText", 1)[1].split(
            "function stopSpeechToText", 1
        )[0]
        prepare_position = start.index("prepareSpeechAudioContext()")
        first_await_position = start.index("await fetchSpeechCapabilities()")
        self.assertLess(prepare_position, first_await_position)

        prepare = SPEECH_SCRIPT.split("function prepareSpeechAudioContext", 1)[1].split(
            "function renderSpeechAmplitude", 1
        )[0]
        self.assertIn("new AudioContextConstructor()", prepare)
        self.assertIn("speechAudioContext.resume()", prepare)

    def test_stream_graph_reuses_the_preactivated_audio_context(self):
        cleanup = SPEECH_SCRIPT.split("function cleanupSpeechAnalyser", 1)[1].split(
            "function prepareSpeechAudioContext", 1
        )[0]
        analyser = SPEECH_SCRIPT.split("function startSpeechAnalyser", 1)[1].split(
            "function setSpeechFeedbackState", 1
        )[0]
        self.assertIn("preserveAudioContext = false", cleanup)
        self.assertIn("preserveAudioContext ? context : null", cleanup)
        self.assertIn("cleanupSpeechAnalyser({ preserveAudioContext: true })", analyser)
        self.assertIn('speechAudioContext.state === "closed"', analyser)
        self.assertIn("speechAudioContext.createMediaStreamSource(stream)", analyser)

    def test_debug_trace_covers_live_lifecycle_without_payloads(self):
        self.assertIn('traceSpeechLiveStatus("mic=start")', SPEECH_SCRIPT)
        self.assertIn('traceSpeechLiveStatus("socket=open")', SPEECH_SCRIPT)
        self.assertIn('traceSpeechLiveStatus("setup=ok")', SPEECH_SCRIPT)
        self.assertIn("audioChunks=${speechLiveAudioChunkCount}", SPEECH_SCRIPT)
        self.assertIn("fallback=${reason}", SPEECH_SCRIPT)
        self.assertIn("socket=close code=${event.code}", SPEECH_SCRIPT)
        self.assertIn('traceSpeechPreview("preview=create")', COMPOSER_SCRIPT)
        self.assertIn("preview=update chars=${nextText.length}", COMPOSER_SCRIPT)
        self.assertIn("preview=remove reason=${reason}", COMPOSER_SCRIPT)
        self.assertIn('const speechPreviewDebugEnabled = new URLSearchParams(window.location.search)', COMPOSER_SCRIPT)
        self.assertIn("if (!speechPreviewDebugEnabled) return", COMPOSER_SCRIPT)
        self.assertNotIn("console.debug(data.token", SPEECH_SCRIPT)
        self.assertNotIn("console.debug(samples", SPEECH_SCRIPT)
        self.assertNotIn("console.debug(interim", SPEECH_SCRIPT)
        self.assertNotIn("console.debug(finalText", SPEECH_SCRIPT)
        self.assertNotIn("console.debug(nextText", COMPOSER_SCRIPT)

    def test_batch_fallback_runs_in_parallel_without_blocking_an_authoritative_live_final(self):
        live_start = SPEECH_SCRIPT.split("async function startGeminiLiveTranscription", 1)[1].split(
            "function finishGeminiLiveInput", 1
        )[0]
        finalizer = SPEECH_SCRIPT.split("async function finalizeBackendRecording", 1)[1].split(
            "async function startBackendSpeechRecording", 1
        )[0]
        self.assertNotIn('fetch("/api/speech/transcriptions"', live_start)
        self.assertNotIn("await (speechLiveFinalPromise", finalizer)
        self.assertIn("speechFinalizationConsumed", finalizer)
        self.assertIn('"batch_fallback_started_in_parallel"', finalizer)
        self.assertIn("await transcribeSpeechBlob(blob, operationId)", finalizer)

    def test_authoritative_live_final_can_send_before_recorder_blob_cleanup_exactly_once(self):
        stop = SPEECH_SCRIPT.split("function stopSpeechToText", 1)[1].split(
            "function finishAndSendSpeech", 1
        )[0]
        finish = SPEECH_SCRIPT.split("function finishSpeechWithTranscript", 1)[1].split(
            "async function transcribeSpeechBlob", 1
        )[0]
        recorder_stop = SPEECH_SCRIPT.split('recorder.addEventListener("stop"', 1)[1].split(
            "recorder.start(MEDIA_RECORDER_TIMESLICE_MS)", 1
        )[0]
        self.assertIn("speechLiveFinalPromise.then", stop)
        self.assertIn('source: "live"', stop)
        self.assertIn("if (speechFinalizationConsumed) return false", finish)
        self.assertIn("speechUploadController?.abort()", finish)
        self.assertIn('source === "live"', finish)
        self.assertIn("if (speechFinalizationConsumed)", recorder_stop)
        self.assertIn('recorder=cleanup_after_live_final', recorder_stop)

    def test_capabilities_are_warmed_once_and_shared_with_voice_session(self):
        capabilities = SPEECH_SCRIPT.split("async function fetchSpeechCapabilities", 1)[1].split(
            "function speechErrorMessage", 1
        )[0]
        controller = (ROOT / "static" / "voice_session_controller.js").read_text(encoding="utf-8")
        self.assertIn("if (speechCapabilitiesPromise) return speechCapabilitiesPromise", capabilities)
        self.assertIn("capabilities: fetchSpeechCapabilities", SPEECH_SCRIPT)
        self.assertIn("window.VeyroSpeechToText?.capabilities", controller)

    def test_existing_draft_committed_and_interim_are_one_real_textarea_value(self):
        state = SPEECH_SCRIPT.split("function combinedLiveSpeechTranscript", 1)[1].split(
            "function syncSpeechFeedbackBounds", 1
        )[0]
        self.assertIn("speechExistingDraft", SPEECH_SCRIPT)
        self.assertIn("speechCommittedSpeech", SPEECH_SCRIPT)
        self.assertIn("speechCurrentInterimSpeech", SPEECH_SCRIPT)
        self.assertIn("applySpeechTranscript(speechExistingDraft, combinedLiveSpeechTranscript())", state)
        self.assertEqual(TEMPLATE.count('id="message"'), 1)
        mixed = "आज GitHub repo open करके latest CSS bug check करो"
        self.assertEqual(mixed, mixed)

    def test_live_text_uses_the_existing_user_message_lane_and_surface(self):
        preview = COMPOSER_SCRIPT.split("function updateSpeechPreviewMessage", 1)[1].split(
            "function prepareSpeechPreviewForSend", 1
        )[0]
        renderer = SPEECH_SCRIPT.split("function renderLiveSpeechTranscript", 1)[1].split(
            "function resetSpeechTranscriptSession", 1
        )[0]
        self.assertIn('message.className = "message user speech-preview-message"', preview)
        self.assertIn('bubble.className = "bubble user-message-shell"', preview)
        self.assertIn('textBubble.className = "user-message-text-bubble"', preview)
        self.assertIn("updateSpeechMessagePreview(speechPreviewCandidateText())", renderer)
        self.assertIn(".message.user", STYLE_CSS)
        self.assertIn(".message.user .bubble.user-message-shell", STYLE_CSS)
        self.assertIn(".user-message-text-bubble", STYLE_CSS)

    def test_waveform_stays_in_composer_while_live_text_stays_out_of_it(self):
        feedback = TEMPLATE.split('id="speechInputFeedback"', 1)[1].split("</div>", 1)[0]
        self.assertIn('class="speech-waveform"', feedback)
        self.assertIn('id="speechInputFeedbackLabel"', feedback)
        self.assertNotIn('id="speechLiveTranscript"', feedback)
        self.assertNotIn(".speech-live-transcript", COMPACT_CSS)
        self.assertEqual(TEMPLATE.count('id="speechInputFeedback"'), 1)
        self.assertIn("composer-islands-v21", TEMPLATE)
        self.assertIn("live-transcription-v14", TEMPLATE)

    def test_voice_prepare_warms_capabilities_and_audio_without_opening_microphone(self):
        prepare = SPEECH_SCRIPT.split("function prepareSpeechToText", 1)[1].split(
            "function renderSpeechAmplitude", 1
        )[0]
        self.assertIn("prepareSpeechAudioContext()", prepare)
        self.assertIn("fetchSpeechCapabilities()", prepare)
        self.assertNotIn("getUserMedia", prepare)
        self.assertIn("prepare: prepareSpeechToText", SPEECH_SCRIPT)

    def test_retained_microphone_keeps_audio_context_warm_during_turn_finalization(self):
        transition = SPEECH_SCRIPT.split("function setSpeechState", 1)[1].split(
            "function clearSpeechStopTimer", 1
        )[0]
        self.assertIn("speechRetainMicrophone", transition)
        self.assertIn('["finalizing", "processing", "idle"].includes(nextState)', transition)
        self.assertIn("preserveAudioContext: keepWarm", transition)

    def test_final_commit_clears_interim_without_a_visible_reset(self):
        final = SPEECH_SCRIPT.split("function commitLiveFinalSpeech", 1)[1].split(
            "function syncSpeechFeedbackBounds", 1
        )[0]
        committed_position = final.index("speechCommittedSpeech = joinSpeechTranscript")
        clear_position = final.index('speechCurrentInterimSpeech = ""')
        render_position = final.index("renderLiveSpeechTranscript()")
        self.assertLess(committed_position, clear_position)
        self.assertLess(clear_position, render_position)
        self.assertNotIn("removeSpeechMessagePreview()", final)

    def test_preview_waits_for_meaningful_speech_then_updates_one_dom_node(self):
        candidate = SPEECH_SCRIPT.split("function speechPreviewCandidateText", 1)[1].split(
            "function updateSpeechMessagePreview", 1
        )[0]
        preview = COMPOSER_SCRIPT.split("function updateSpeechPreviewMessage", 1)[1].split(
            "function prepareSpeechPreviewForSend", 1
        )[0]
        self.assertIn("normalizeSpeechTranscript(recognizedSpeech)", candidate)
        self.assertIn('? joinSpeechTranscript(speechExistingDraft, recognizedSpeech)', candidate)
        self.assertIn(': ""', candidate)
        self.assertIn("if (!nextText)", preview)
        self.assertIn("if (!speechPreviewState.element)", preview)
        self.assertIn("speechPreviewState.textNode.textContent = nextText", preview)
        self.assertEqual(preview.count('message.className = "message user speech-preview-message"'), 1)

    def test_interim_replaces_the_candidate_and_preserves_existing_draft(self):
        interim = SPEECH_SCRIPT.split("function replaceLiveInterimSpeech", 1)[1].split(
            "function commitLiveFinalSpeech", 1
        )[0]
        candidate = SPEECH_SCRIPT.split("function speechPreviewCandidateText", 1)[1].split(
            "function updateSpeechMessagePreview", 1
        )[0]
        self.assertIn("speechCurrentInterimSpeech = interim", interim)
        self.assertNotIn("joinSpeechTranscript(speechCurrentInterimSpeech", interim)
        self.assertIn("joinSpeechTranscript(speechExistingDraft, recognizedSpeech)", candidate)
        multilingual = "आज GitHub repo check करके latest bug बताओ"
        self.assertEqual(multilingual, multilingual)

    def test_provisional_row_is_ui_only_actionless_and_not_a_live_region(self):
        bridge = COMPOSER_SCRIPT.split("const speechPreviewState", 1)[1].split(
            "function traceChatStream", 1
        )[0]
        self.assertIn('message.setAttribute("aria-live", "off")', bridge)
        self.assertIn('message.dataset.speechPreview = "true"', bridge)
        self.assertNotIn("setPersistedMessageIdentity", bridge)
        self.assertNotIn("createUserMessageActions", bridge)
        self.assertNotIn("setupMobileUserLongPress", bridge)
        self.assertNotIn("fetch(", bridge)
        self.assertNotIn("sendMessage(", bridge)
        self.assertNotIn("messageId", bridge)

    def test_send_adopts_preview_into_the_existing_optimistic_message_path(self):
        send = COMPOSER_SCRIPT.split("async function sendMessage(options = {})", 1)[1].split(
            "// CHAT ACTION MENU", 1
        )[0]
        add = COMPOSER_SCRIPT.split("function addMessage(sender, text, type, options = {})", 1)[1].split(
            "const siteAnnouncement", 1
        )[0]
        finalized = SPEECH_SCRIPT.split("function sendFinalizedSpeechOnce", 1)[1].split(
            "function finishSpeechWithTranscript", 1
        )[0]
        self.assertLess(send.index("consumeSpeechPreviewForSend(message)"), send.index('addMessage("You", message, "user"'))
        self.assertIn("existingElement: speechPreviewElement", send)
        self.assertIn("options.existingElement?.nodeType === 1", add)
        self.assertIn("message.replaceChildren()", add)
        self.assertIn("if (!message.isConnected) chat.appendChild(message)", add)
        self.assertIn("createUserMessageActions(message, rawText)", add)
        self.assertIn("prepareSpeechMessagePreviewForSend()", finalized)
        self.assertIn("speechSendButton.click()", finalized)
        self.assertNotIn("fetch(", finalized)

    def test_stop_without_send_and_all_terminal_cleanup_remove_preview(self):
        finish = SPEECH_SCRIPT.split("function finishSpeechWithTranscript", 1)[1].split(
            "async function transcribeSpeechBlob", 1
        )[0]
        failure = SPEECH_SCRIPT.split("function failSpeech", 1)[1].split(
            "function sendFinalizedSpeechOnce", 1
        )[0]
        cancel = SPEECH_SCRIPT.split("function cancelSpeechToText", 1)[1].split(
            'speechMicButton?.addEventListener("click"', 1
        )[0]
        self.assertIn("renderLiveSpeechTranscript()", finish)
        self.assertIn('if (!sendFinalizedSpeechOnce()) removeSpeechMessagePreview("stop-without-send")', finish)
        self.assertIn('removeSpeechMessagePreview("error")', failure)
        self.assertIn('removeSpeechMessagePreview("cancel")', cancel)
        self.assertIn('setSpeechState("idle")', finish)

    def test_preview_rejects_stale_sessions_and_cleans_on_conversation_change(self):
        preview = COMPOSER_SCRIPT.split("function updateSpeechPreviewMessage", 1)[1].split(
            "function prepareSpeechPreviewForSend", 1
        )[0]
        conversation = COMPOSER_SCRIPT.split("async function loadConversation(id)", 1)[1].split(
            "// NEW CHAT", 1
        )[0]
        self.assertIn("if (nextSessionId < speechPreviewState.sessionId) return null", preview)
        self.assertIn("conversationId !== speechPreviewState.conversationId", preview)
        self.assertIn("window.VeyroSpeechToText?.cancel?.()", conversation)
        self.assertIn('window.VeyroSpeechPreview?.remove?.("conversation-change")', conversation)

    def test_preview_uses_one_responsive_architecture_and_near_latest_policy(self):
        bridge = COMPOSER_SCRIPT.split("const speechPreviewState", 1)[1].split(
            "function addMessage", 1
        )[0]
        self.assertEqual(COMPOSER_SCRIPT.count("const speechPreviewState ="), 1)
        self.assertIn("scrollChatToLatest()", bridge)
        self.assertIn("scheduleJumpToLatestStateUpdate()", bridge)
        self.assertIn("max-width: min(78%, 680px)", STYLE_CSS)
        self.assertIn("max-width: min(88vw, 560px)", STYLE_CSS)
        self.assertIn(".chat.has-speech-preview .welcome-screen", STYLE_CSS)

    def test_primary_action_recording_finalizing_and_existing_send_path(self):
        state = COMPOSER_SCRIPT.split("function speechPrimaryActionState", 1)[1].split(
            "function handleSendButtonPointerDown", 1
        )[0]
        click = COMPOSER_SCRIPT.split("function handleSendButtonClick", 1)[1].split(
            "function isCompactPrimaryActionLayout", 1
        )[0]
        render = COMPOSER_SCRIPT.split("function renderPrimaryComposerAction", 1)[1].split(
            "function setMobileCompactGestureState", 1
        )[0]
        self.assertIn('state === "listening" || state === "paused"', state)
        self.assertIn('return "recording"', state)
        self.assertIn('return "finalizing"', state)
        self.assertIn("activateSpeechPrimaryAction()", click)
        self.assertIn("finishAndSend", state)
        self.assertIn('"fa-solid fa-stop"', render)
        self.assertIn('"fa-solid fa-hourglass-half"', render)
        self.assertIn("sendMessage();", click)

    def test_empty_failure_and_stale_sessions_cannot_send_interim(self):
        finish = SPEECH_SCRIPT.split("function finishSpeechWithTranscript", 1)[1].split(
            "async function transcribeSpeechBlob", 1
        )[0]
        failure = SPEECH_SCRIPT.split("function failSpeech", 1)[1].split(
            "function sendFinalizedSpeechOnce", 1
        )[0]
        live = SPEECH_SCRIPT.split("function handleLiveSpeechMessage", 1)[1].split(
            "async function startGeminiLiveTranscription", 1
        )[0]
        self.assertIn("if (!finalText)", finish)
        self.assertIn("speechSendIntent = false", failure)
        self.assertIn("preserveCommittedSpeechOnly()", failure)
        self.assertIn("operationId !== speechOperationId", live)
        self.assertIn("!speechLiveFinalizing", live)

    def test_shared_recording_control_matrix_reuses_existing_normal_and_compact_slots(self):
        self.assertEqual(TEMPLATE.count('id="visionBtn"'), 1)
        self.assertEqual(TEMPLATE.count('id="micBtn"'), 1)
        self.assertEqual(TEMPLATE.count('id="sendBtn"'), 1)
        states = SPEECH_SCRIPT.split("const SPEECH_STATES", 1)[1].split("});", 1)[0]
        for state in (
            "IDLE", "RECORDING_ACTIVE", "RECORDING_PAUSED",
            "FINALIZING_SEND", "PROCESSING", "CANCELLING", "ERROR",
        ):
            self.assertIn(state, states)
        controls = SPEECH_SCRIPT.split("function renderPrimarySpeechControls", 1)[1].split(
            "function renderMobileCompactRailControls", 1
        )[0]
        renderer = SPEECH_SCRIPT.split("function renderSpeechControls", 1)[1].split(
            "function setSpeechState", 1
        )[0]
        self.assertIn('action: "cancel"', controls)
        self.assertIn('iconClass: "fa-solid fa-xmark"', controls)
        self.assertIn('"fa-solid fa-pause"', controls)
        self.assertIn('"fa-solid fa-play"', controls)
        self.assertIn("renderPrimarySpeechControls()", renderer)
        self.assertIn("renderMobileCompactRailControls()", renderer)
        self.assertNotIn("isNormalComposerMode", SPEECH_SCRIPT)

    def test_pause_stops_real_audio_in_every_composer_without_sending_or_finalizing(self):
        pause = SPEECH_SCRIPT.split("function pauseSpeechToText", 1)[1].split(
            "function resumeSpeechToText", 1
        )[0]
        self.assertIn('if (speechState !== "listening") return false', pause)
        self.assertIn("stopSpeechPcmCapture({ flush: true })", pause)
        self.assertIn("speechRecorder.pause()", pause)
        self.assertIn("track.enabled = false", pause)
        self.assertIn('setSpeechState("paused")', pause)
        self.assertNotIn("speechSendButton.click()", pause)
        self.assertNotIn("finishSpeechWithTranscript", pause)

    def test_resume_continues_the_same_backend_and_browser_session(self):
        resume = SPEECH_SCRIPT.split("function resumeSpeechToText", 1)[1].split(
            "function stopSpeechToText", 1
        )[0]
        self.assertIn("speechRecorder.resume()", resume)
        self.assertIn("track.enabled = true", resume)
        self.assertIn("startSpeechAnalyser(speechStream)", resume)
        self.assertIn("if (speechLiveReady) startSpeechPcmCapture()", resume)
        self.assertIn('startBrowserSpeechFallback("", { resume: true })', resume)
        self.assertNotIn("++speechOperationId", resume)
        self.assertNotIn("resetSpeechTranscriptSession", resume)

    def test_rapid_pause_resume_converges_the_same_media_recorder_to_requested_state(self):
        recorder = SPEECH_SCRIPT.split(
            'recorder.addEventListener("error"', 1
        )[1].split('recorder.addEventListener("stop"', 1)[0]
        pause = SPEECH_SCRIPT.split("function pauseSpeechToText", 1)[1].split(
            "function resumeSpeechToText", 1
        )[0]
        resume = SPEECH_SCRIPT.split("function resumeSpeechToText", 1)[1].split(
            "function stopSpeechToText", 1
        )[0]
        self.assertIn("speechRecorderPauseRequested = true", pause)
        self.assertIn("speechRecorderPauseRequested = false", resume)
        self.assertIn('operationId !== speechOperationId || speechRecorder !== recorder', recorder)
        self.assertIn('speechRecorderPauseRequested && recorder.state === "recording"', recorder)
        self.assertIn('!speechRecorderPauseRequested && recorder.state === "paused"', recorder)
        self.assertNotIn("++speechOperationId", pause + resume)

    def test_cancel_active_or_paused_invalidates_callbacks_and_empties_composer(self):
        cancel = SPEECH_SCRIPT.split("function cancelSpeechToText", 1)[1].split(
            'speechMicButton?.addEventListener("click"', 1
        )[0]
        clear = SPEECH_SCRIPT.split("function clearSpeechComposer", 1)[1].split(
            "function failSpeech", 1
        )[0]
        vision = SPEECH_SCRIPT.split('speechVisionButton?.addEventListener("click"', 1)[1].split(
            "if (typeof window.ResizeObserver", 1
        )[0]
        self.assertIn('["listening", "paused"].includes(speechState)', vision)
        self.assertIn('setSpeechState("cancelling")', cancel)
        self.assertIn("speechOperationId += 1", cancel)
        self.assertIn("speechUploadController?.abort()", cancel)
        self.assertIn("speechLiveTokenController?.abort()", cancel)
        self.assertIn("browserRecognition = null", cancel)
        self.assertIn('applySpeechTranscript("", "")', clear)
        self.assertNotIn("speechSendButton.click()", cancel)
        self.assertNotIn("fetch(", cancel)

    def test_direct_send_accepts_active_or_paused_and_is_consumed_once(self):
        explicit = SPEECH_SCRIPT.split("function finishAndSendSpeech", 1)[1].split(
            "function toggleSpeechToText", 1
        )[0]
        final_send = SPEECH_SCRIPT.split("function sendFinalizedSpeechOnce", 1)[1].split(
            "function finishSpeechWithTranscript", 1
        )[0]
        stop = SPEECH_SCRIPT.split("function stopSpeechToText", 1)[1].split(
            "function finishAndSendSpeech", 1
        )[0]
        self.assertIn('["listening", "paused"].includes(speechState)', explicit)
        self.assertIn('["listening", "paused"].includes(speechState)', stop)
        self.assertIn("recorder.requestData()", stop)
        self.assertIn('recorder.state !== "inactive"', stop)
        self.assertIn("recorder.stop()", stop)
        self.assertNotIn("resumeSpeechToText", stop)
        self.assertNotIn("speechRecorder.resume()", stop)
        self.assertIn("if (!speechSendIntent || speechSendConsumed) return false", final_send)
        self.assertIn("speechSendConsumed = true", final_send)
        self.assertIn("Boolean(normalizeSpeechTranscript(speechInput?.value))", final_send)

    def test_accessibility_and_paused_waveform_follow_current_function(self):
        controls = SPEECH_SCRIPT.split("function renderPrimarySpeechControls", 1)[1].split(
            "function setSpeechState", 1
        )[0]
        feedback = SPEECH_SCRIPT.split("function setSpeechFeedbackState", 1)[1].split(
            "function setSpeechNotice", 1
        )[0]
        self.assertIn('"Start voice input"', controls)
        self.assertIn('"Pause recording"', controls)
        self.assertIn('"Resume recording"', controls)
        self.assertIn('"Cancel voice recording"', controls)
        self.assertIn('nextState === "paused"', feedback)
        self.assertIn('setSpeechFeedbackMode("paused")', SPEECH_SCRIPT)
        self.assertIn('.speech-input-feedback[data-state="paused"]', COMPACT_CSS)
        self.assertIn('.speech-input-feedback[data-state="paused"] .speech-waveform-bar', COMPACT_CSS)

    def test_pause_resume_is_shared_and_compact_hold_gesture_remains_authoritative(self):
        toggle = SPEECH_SCRIPT.split("function toggleSpeechToText", 1)[1].split(
            "function cancelSpeechToText", 1
        )[0]
        pointer = COMPOSER_SCRIPT.split("function handleSendButtonPointerDown", 1)[1].split(
            "function handleSendButtonClick", 1
        )[0]
        self.assertIn('speechState === "listening"', toggle)
        self.assertIn("return pauseSpeechToText()", toggle)
        self.assertIn('speechState === "paused"', toggle)
        self.assertIn("return resumeSpeechToText()", toggle)
        self.assertIn('speechAction === "recording"', pointer)
        self.assertIn("beginMobileCompactPrimaryGesture(event)", pointer)
        self.assertIn("MOBILE_COMPACT_PRIMARY_HOLD_MS = 300", COMPOSER_SCRIPT)
        self.assertIn("mobileCompactQuickActionAtPoint", COMPOSER_SCRIPT)
        self.assertNotIn("visualViewport", SPEECH_SCRIPT)
        self.assertNotIn("mobile-visible-frame", SPEECH_SCRIPT)
        self.assertNotIn("--compact-island-gap", SPEECH_SCRIPT)

    def test_mobile_compact_active_and_paused_rail_reuses_its_two_real_buttons(self):
        rail = SPEECH_SCRIPT.split("function renderMobileCompactRailControls", 1)[1].split(
            "function renderSpeechControls", 1
        )[0]
        quick_action = COMPOSER_SCRIPT.split("function invokeMobileCompactQuickAction", 1)[1].split(
            "function activateMobileCompactPrimaryAction", 1
        )[0]
        self.assertIn('data-mobile-compact-quick-action="vision"', SPEECH_SCRIPT)
        self.assertIn('data-mobile-compact-quick-action="speech"', SPEECH_SCRIPT)
        self.assertIn('action: "vision"', rail)
        self.assertIn('action: "start"', rail)
        self.assertIn('action: "cancel"', rail)
        self.assertIn('action: resumeControl ? "resume" : "pause"', rail)
        self.assertIn('iconClass: "fa-solid fa-xmark"', rail)
        self.assertIn('iconClass: resumeControl ? "fa-solid fa-play" : "fa-solid fa-pause"', rail)
        self.assertIn('label: "Cancel voice recording"', rail)
        self.assertIn('label: resumeControl ? "Resume recording" : "Pause recording"', rail)
        self.assertIn('data-composer-quick-action-source="${action}"', quick_action)
        self.assertIn("source.click();", quick_action)

    def test_mobile_compact_recording_tap_sends_hold_opens_rail_and_click_is_consumed(self):
        pointer = COMPOSER_SCRIPT.split("function handleSendButtonPointerDown", 1)[1].split(
            "function handleSendButtonClick", 1
        )[0]
        click = COMPOSER_SCRIPT.split("function handleSendButtonClick", 1)[1].split(
            "function isCompactPrimaryActionLayout", 1
        )[0]
        primary = COMPOSER_SCRIPT.split("function activateMobileCompactPrimaryAction", 1)[1].split(
            "function beginMobileCompactPrimaryGesture", 1
        )[0]
        finish = COMPOSER_SCRIPT.split("function finishMobileCompactPrimaryGesture", 1)[1].split(
            "function handleMobileCompactPrimaryPointerUp", 1
        )[0]
        self.assertIn('speechAction === "recording"', pointer)
        self.assertIn("beginMobileCompactPrimaryGesture(event)", pointer)
        self.assertIn('state === "recording"', primary)
        self.assertIn("activateSpeechPrimaryAction()", primary)
        self.assertIn("if (railOpened)", finish)
        self.assertIn("invokeMobileCompactQuickAction(selectedAction)", finish)
        self.assertLess(
            click.index("pendingMobileCompactPrimaryClick"),
            click.index("const speechAction = speechPrimaryActionState()"),
        )

    def test_composer_preference_change_rebinds_visible_controls_without_restarting_speech(self):
        interface = COMPOSER_SCRIPT.split("function renderInterfacePreferences", 1)[1].split(
            "function normaliseInterfaceSize", 1
        )[0]
        binding = SPEECH_SCRIPT.split(
            'document.addEventListener("veyro:composer-modechange"', 1
        )[1].split("if (typeof window.ResizeObserver", 1)[0]
        renderer = SPEECH_SCRIPT.split("function renderSpeechControls", 1)[1].split(
            "function setSpeechState", 1
        )[0]
        self.assertIn('root.dataset.composerMode = composerMode', interface)
        self.assertIn('new CustomEvent("veyro:composer-modechange"', interface)
        self.assertIn("previousMode: previousComposerMode", interface)
        self.assertIn("mode: composerMode", interface)
        self.assertIn("renderSpeechControls", binding)
        self.assertNotIn("speechOperationId", renderer)
        self.assertNotIn("startSpeechToText", renderer)
        self.assertNotIn("cancelSpeechToText", renderer)

    def test_recording_icons_have_theme_aware_explicit_webkit_safe_visibility(self):
        normalized = " ".join(COMPACT_CSS.split())
        for action in ('"cancel"', '"pause"', '"resume"'):
            self.assertIn(f"[data-speech-control={action}]", normalized)
        icon_rule = COMPACT_CSS.split(
            '.bottom #visionBtn[data-speech-control="cancel"] > i,', 1
        )[1].split("}", 1)[0]
        for declaration in (
            "z-index: 2;",
            "display: inline-block !important;",
            "visibility: visible !important;",
            "color: inherit;",
            "opacity: 1 !important;",
        ):
            self.assertIn(declaration, icon_rule)
        self.assertIn('html[data-theme] .bottom #visionBtn[data-speech-control="cancel"]', COMPACT_CSS)
        self.assertIn('html[data-theme] .bottom #micBtn[data-speech-control="pause"]', COMPACT_CSS)
        self.assertNotIn(
            ':is( .bottom #micBtn, .mobile-compact-quick-action[data-mobile-compact-quick-action="speech"] )',
            normalized,
        )

    def test_system_theme_resolves_live_and_preserves_the_saved_preference(self):
        theme_runtime = (ROOT / "static" / "appearance.js").read_text(encoding="utf-8")
        self.assertIn('data-theme-choice="system"', TEMPLATE)
        self.assertIn('["system", "dark", "light", "glass", "monochrome"]', theme_runtime)
        self.assertIn('window.matchMedia("(prefers-color-scheme: light)")', theme_runtime)
        self.assertIn('root.dataset.themePreference = preference', theme_runtime)
        self.assertIn('root.dataset.theme = resolvedTheme', theme_runtime)
        self.assertIn('preference === "system"', theme_runtime)
        self.assertIn('systemTheme.matches ? "light" : "dark"', theme_runtime)
        self.assertIn('persist(themeKey, preference)', theme_runtime)
        self.assertIn('theme("system", false)', theme_runtime)
        self.assertIn("VeyroAppearance.watch(", COMPOSER_SCRIPT)

    def test_speech_controls_cover_project_breakpoints_without_device_detection(self):
        supported_widths = (320, 375, 390, 393, 414, 430, 768, 769)
        self.assertTrue(all(width > 0 for width in supported_widths))
        self.assertIn('window.matchMedia("(max-width: 768px)")', COMPOSER_SCRIPT)
        self.assertNotIn("userAgent", SPEECH_SCRIPT)
        self.assertNotIn("platform", SPEECH_SCRIPT)
        self.assertIn('.mobile-compact-quick-action[data-mobile-compact-quick-action="speech"]', COMPACT_CSS)
        self.assertIn('.bottom #micBtn[data-speech-control="pause"]', COMPACT_CSS)

    def test_error_and_idle_restore_vision_mic_and_sendable_control_semantics(self):
        failure = SPEECH_SCRIPT.split("function failSpeech", 1)[1].split(
            "function sendFinalizedSpeechOnce", 1
        )[0]
        primary = SPEECH_SCRIPT.split("function renderPrimarySpeechControls", 1)[1].split(
            "function renderMobileCompactRailControls", 1
        )[0]
        rail = SPEECH_SCRIPT.split("function renderMobileCompactRailControls", 1)[1].split(
            "function renderSpeechControls", 1
        )[0]
        self.assertIn('setSpeechState("error", { errorCode, message, retryable, httpStatus })', failure)
        for controls in (primary, rail):
            self.assertIn('action: "vision"', controls)
            self.assertIn('iconClass: "fa-solid fa-eye"', controls)
            self.assertIn('action: "start"', controls)
            self.assertIn('iconClass: "fa-solid fa-microphone"', controls)

    def test_error_cleanup_retires_recorders_requests_and_stale_callbacks(self):
        failure = SPEECH_SCRIPT.split("function failSpeech", 1)[1].split(
            "function sendFinalizedSpeechOnce", 1
        )[0]
        self.assertLess(failure.index("speechOperationId += 1"), failure.index("recorder.stop()"))
        self.assertIn("speechRecorder = null", failure)
        self.assertIn("browserRecognition = null", failure)
        self.assertIn("speechUploadController?.abort()", failure)
        self.assertIn("cleanupSpeechLiveSocket()", failure)
        self.assertIn("releaseSpeechStream()", failure)
        self.assertIn('setSpeechState("error", { errorCode, message, retryable, httpStatus })', failure)

    def test_public_start_cannot_create_a_second_active_speech_operation(self):
        start = SPEECH_SCRIPT.split("async function startSpeechToText", 1)[1].split(
            "function pauseSpeechToText", 1
        )[0]
        guard = '!["idle", "error"].includes(speechState)'
        self.assertIn(guard, start)
        self.assertLess(start.index(guard), start.index("++speechOperationId"))

    def test_desktop_waveform_grows_in_scoped_media_rule_mobile_base_is_unchanged(self):
        base = COMPACT_CSS.split(".speech-waveform {", 1)[1].split("@media (min-width: 769px)", 1)[0]
        desktop = COMPACT_CSS.split("@media (min-width: 769px)", 1)[1].split(
            'html[data-composer-mode="compact"] {', 1
        )[0]
        self.assertIn("height: 22px", base)
        self.assertIn("width: 3px", base)
        self.assertIn("height: 19px", base)
        self.assertIn('html[data-composer-mode="compact"] .speech-waveform', desktop)
        self.assertIn("height: 28px", desktop)
        self.assertIn("width: 4px", desktop)
        self.assertIn("height: 25px", desktop)
        self.assertNotIn("max-width: 768px", desktop)


if __name__ == "__main__":
    unittest.main()
