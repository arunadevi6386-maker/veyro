"""Phase 6 Voice Mode state, lifecycle, playback, and responsive contracts."""

import io
import json
from pathlib import Path
import wave

import pytest

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
VOICE = (ROOT / "static" / "voice_mode.js").read_text(encoding="utf-8")
VOICE_CSS = (ROOT / "static" / "voice_mode.css").read_text(encoding="utf-8")
ORB_JS = (ROOT / "static" / "veyro_voice_orb.js").read_text(encoding="utf-8")
ORB_CSS = (ROOT / "static" / "veyro_voice_orb.css").read_text(encoding="utf-8")
SPEECH = (ROOT / "static" / "speech_to_text.js").read_text(encoding="utf-8")
COMPOSER = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
TTS_SERVICE = (ROOT / "services" / "speech_synthesis.py").read_text(encoding="utf-8")
ENV_EXAMPLE = (ROOT / ".env.example").read_text(encoding="utf-8")


def function_scope(source: str, name: str, next_name: str) -> str:
    return source.split(f"function {name}", 1)[1].split(f"function {next_name}", 1)[0]


def test_voice_mode_is_a_real_accessible_overlay_loaded_after_existing_stt():
    overlay = TEMPLATE.split('id="voiceModeOverlay"', 1)[1].split('id="settingsPanel"', 1)[0]
    assert 'role="dialog"' in overlay
    assert 'aria-modal="true"' in overlay
    assert 'aria-labelledby="voiceModeTitle"' in overlay
    assert 'aria-live="polite"' in overlay
    for control in (
        "voiceModeClose", "voiceModeRecord", "voiceModePause", "voiceModeResume",
        "voiceModeStop", "voiceModeRetry", "voiceModeAudio",
    ):
        assert f'id="{control}"' in overlay
    assert "voice_mode.css', v='voice-mode-v6'" in TEMPLATE
    assert "voice_session_controller.js', v='voice-session-v4'" in TEMPLATE
    assert "veyro_voice_orb.js', v='orb-liquid-v1'" in TEMPLATE
    assert "voice_mode.js', v='voice-mode-v17', stream='v6', orb='orb-liquid-v1'" in TEMPLATE
    assert "live-transcription-v14" in TEMPLATE
    assert TEMPLATE.index("speech_to_text.js") < TEMPLATE.index("voice_mode.js")


def test_one_explicit_state_machine_owns_all_required_visible_states():
    expected = {
        "CLOSED", "READY", "LISTENING", "PROCESSING_SPEECH", "TRANSCRIPT_READY",
        "AI_THINKING", "TTS_LOADING", "SPEAKING", "SPEAKING_PAUSED",
        "SPEAKING_STOPPED", "ERROR",
    }
    for state in expected:
        assert f"{state}:" in VOICE
    assert "function setState(nextState" in VOICE
    assert "overlay.dataset.state = nextState" in VOICE
    assert "const realtimeActive = sessionController?.usesRealtime?.() === true" in VOICE
    assert "recordButton.disabled = realtimeActive || !(canStart || canFinish)" in VOICE
    assert 'nextState !== STATE.SPEAKING' in VOICE
    assert 'nextState !== STATE.SPEAKING_PAUSED' in VOICE


def test_approved_orb_replaces_the_single_old_visualizer_without_demo_controls():
    voice_content = TEMPLATE.split('<div class="voice-mode-content">', 1)[1].split(
        '<button id="voiceModeRecord"', 1
    )[0]
    removed_layers = (
        "veyro-voice-orb-wrap", "veyro-voice-orb-halo", "veyro-voice-orb-ring-1",
        "veyro-voice-orb-ring-2", "veyro-voice-orb-inner", "veyro-voice-plasma-1",
        "veyro-voice-plasma-2", "veyro-voice-plasma-3", "veyro-voice-core",
        "veyro-voice-glass-sheen", "veyro-voice-wave", "veyro-voice-bars",
        "veyro-voice-orb-shine",
    )
    for layer in removed_layers:
        assert layer not in voice_content
    assert TEMPLATE.count('class="veyro-voice-orb"') == 1
    assert 'class="veyro-voice-orb__image"' not in TEMPLATE
    assert "veyro_voice_orb.js" in TEMPLATE
    assert "voice-mode-visualizer" not in TEMPLATE
    assert "<button" not in voice_content
    assert "data-voice-demo" not in TEMPLATE


def test_real_engine_states_map_to_the_four_approved_visual_states():
    mapping = function_scope(VOICE, "visualStateForEngineState(engineState)", "renderPresentation()")
    set_state = function_scope(VOICE, "setState(nextState, options = {})", "updateViewportHeight()")
    for state in ("PROCESSING_SPEECH", "TRANSCRIPT_READY", "AI_THINKING", "TTS_LOADING"):
        assert f"STATE.{state}" in mapping
    assert 'if (engineState === STATE.SPEAKING) return "speaking"' in mapping
    assert 'if (engineState === STATE.SPEAKING_PAUSED) return "paused"' in mapping
    assert 'return "thinking"' in mapping
    assert 'return "listening"' in mapping
    assert "panel.dataset.voiceVisualState = visualStateForEngineState(nextState)" in set_state


def test_orb_visual_state_survives_minimize_and_expand_without_engine_restart():
    presentation = function_scope(VOICE, "renderPresentation()", "minimize()")
    minimize = function_scope(VOICE, "minimize()", "expand()")
    expand = function_scope(VOICE, "expand()", "setButtonIcon(iconName)")
    assert "panel.dataset.voiceVisualState = visualStateForEngineState(currentState)" in presentation
    assert "setState(" not in minimize
    assert "setState(" not in expand
    assert "startRecording" not in minimize
    assert "startRecording" not in expand
    assert "releasePlayback" not in minimize
    assert "releasePlayback" not in expand


def test_liquid_orb_is_scoped_stateful_responsive_and_motion_safe():
    for state in ("idle", "listening", "thinking", "speaking", "error"):
        assert f'data-state="{state}"' in ORB_CSS or f'{state}: [' in ORB_JS
    assert ".voice-mode-panel .veyro-voice-orb" in ORB_CSS
    assert ".vy-voice-orb-renderer canvas" in ORB_CSS
    assert "@media (max-width: 480px)" in ORB_CSS
    assert "@media (prefers-reduced-motion: reduce)" in ORB_CSS
    assert 'reducedMotion?.matches ? 0 : 1' in ORB_JS
    assert "IntersectionObserver" in ORB_JS


def test_presentation_state_is_independent_and_minimize_never_terminates_engine():
    for state in ("EXPANDED", "MINIMIZED", "CLOSED"):
        assert f'{state}:' in VOICE
    minimize = function_scope(VOICE, "minimize()", "expand()")
    expand = function_scope(VOICE, "expand()", "setButtonIcon(iconName)")
    close = function_scope(VOICE, "close()", 'showError(message, mode = "listen", startChunk = 0)')
    assert "presentationState = PRESENTATION.MINIMIZED" in minimize
    assert "operationId" not in minimize
    assert "releasePlayback" not in minimize
    assert "VeyroSpeechToText" not in minimize
    assert "presentationState = PRESENTATION.EXPANDED" in expand
    assert "startRecording" not in expand
    assert "presentationState = PRESENTATION.CLOSED" in close
    for control in (
        "voiceModeDragHandle", "voiceModeMinimize", "voiceModeMini",
        "voiceModeMiniExpand", "voiceModeMiniPlayback", "voiceModeMiniClose",
    ):
        assert f'id="{control}"' in TEMPLATE
    assert "touch-action: none" in VOICE_CSS
    assert "bottom: max(92px" in VOICE_CSS


def test_open_auto_starts_recording_and_reuses_one_existing_send_path():
    open_scope = function_scope(VOICE, "open()", "close()")
    start = function_scope(VOICE, "startRecording()", 'finishRecording(reason = "manual")')
    finish = function_scope(VOICE, 'finishRecording(reason = "manual")', "handleSpeechLevel(event)")
    transcript = VOICE.split('document.addEventListener("veyro:speech-transcript"', 1)[1].split(
        'document.addEventListener("veyro:ask-start"', 1
    )[0]
    assert "void startRecording()" in open_scope
    assert "autoSendOnNaturalEnd: true" in start
    assert "retainMicrophone: true" in start
    assert "VeyroSpeechToText?.finishAndSend?.({" in finish
    assert "preferCommittedLive: session?.canUseCommittedLive === true" in finish
    assert finish.count("finishAndSend") == 1
    assert 'fetch("/ask"' not in VOICE
    assert ".click()" not in transcript
    assert 'document.dispatchEvent(new CustomEvent("veyro:speech-transcript"' in SPEECH
    assert 'document.dispatchEvent(new CustomEvent("veyro:ask-start"' in COMPOSER
    assert 'document.dispatchEvent(new CustomEvent("veyro:ask-finished"' in COMPOSER


def test_transcript_request_and_tts_are_correlated_to_the_owned_voice_turn():
    assert "awaitingAskMessage = composerText" in VOICE
    assert "message !== awaitingAskMessage" in VOICE
    assert "activeAskRequestId = event.detail?.requestId" in VOICE
    assert "event.detail?.requestId !== activeAskRequestId" in VOICE
    assert "voiceTurnSubmitted = true" in VOICE
    assert "event.detail?.success" in VOICE
    finished = VOICE.split('document.addEventListener("veyro:ask-finished"', 1)[1].split(
        "window.visualViewport", 1
    )[0]
    assert "streamOwnsAutomaticSpeech()" in finished
    assert "startFinalSpeechFallback(" in finished
    fallback = function_scope(VOICE, "startFinalSpeechFallback(reason)", "fetchWavChunk(text, chunkIndex, thisOperation)")
    assert "requestWavSpeechAudio(reply, thisOperation, 0)" in fallback
    assert "requestSpeechAudio" not in finished


def test_tts_schedules_decoded_wav_chunks_and_retains_html_audio_fallback():
    fetch_chunk = function_scope(VOICE, "fetchWavChunk(text, chunkIndex, thisOperation)", "showWavPlaybackError(error, chunkIndex)")
    play_chunk = function_scope(VOICE, "playWavChunk(text, chunkIndex, thisOperation)", "requestWavSpeechAudio(text, thisOperation, startChunk = 0)")
    scheduler = function_scope(VOICE, "scheduleCloudAudioBuffer(audio, options)", "prepareAudioPlayback()")
    assert fetch_chunk.count('fetch("/api/speech/synthesis"') == 1
    assert '"Accept": "audio/wav,audio/*"' in fetch_chunk
    assert "response.blob()" in fetch_chunk
    assert 'response.headers.get("x-veyro-speech-chunk-count")' in fetch_chunk
    assert "legacyAudio.src = audio.url" in play_chunk
    assert "legacyAudio.play()" in play_chunk
    assert "prefetchWavChunk(text, chunkIndex + 1" in play_chunk
    assert "scheduleCompleteCloudAudio(chunkIndex, audio, thisOperation)" in play_chunk
    assert "context.createBufferSource()" in scheduler
    assert "cloudAudioScheduledUntil" in scheduler
    assert "source.start(startAt, windowRange.offset, windowRange.duration)" in scheduler
    assert "NotAllowedError" in VOICE
    assert "tap Play to hear Veyro" in VOICE
    assert "GEMINI_API_KEY" not in VOICE
    assert "gemini-" not in VOICE
    assert "voice_profile: activeVoiceProfile" in fetch_chunk
    assert "assistantReplyReadyAt" in VOICE
    assert "ttsRequestStartedAt" in VOICE
    assert "firstPlayableWavReadyAt" in VOICE
    assert "audioPlayCalledAt" in VOICE
    assert "audiblePlaybackStartedAt" in VOICE
    assert "finalEndedAt" in VOICE


def test_three_layer_chain_is_server_ordered_then_uses_device_speech_once():
    chain = TTS_SERVICE.split("def synthesize_speech_chunk", 1)[1]
    browser = function_scope(
        VOICE,
        "playBrowserSpeechChunk(fallback, thisOperation, reasons = [], streamSequence = null)",
        "beginStreamQueue()",
    )
    assert '("primary", SPEECH_SYNTHESIS_PRIMARY_MODEL)' in chain
    assert '("secondary", SPEECH_SYNTHESIS_FALLBACK_MODEL)' in chain
    assert chain.index('("primary", SPEECH_SYNTHESIS_PRIMARY_MODEL)') < chain.index(
        '("secondary", SPEECH_SYNTHESIS_FALLBACK_MODEL)'
    )
    assert "for provider, model in providers" in chain
    assert "window.speechSynthesis.speak(utterance)" in browser
    assert browser.count(".speak(utterance)") == 1
    assert 'fetch("/ask"' not in browser
    assert "gemini-" not in VOICE
    assert "VEYRO_TTS_PRIMARY_MODEL=gemini-3.8-flash-tts" in ENV_EXAMPLE
    assert "VEYRO_TTS_FALLBACK_MODEL=gemini-3.8-flash-lite-tts" in ENV_EXAMPLE


def test_browser_speech_preserves_text_owns_controls_and_rejects_stale_events():
    browser = function_scope(
        VOICE,
        "playBrowserSpeechChunk(fallback, thisOperation, reasons = [], streamSequence = null)",
        "beginStreamQueue()",
    )
    resume = function_scope(VOICE, "resumeAudio()", "pauseAudio()")
    pause = function_scope(VOICE, "pauseAudio()", "stopAudio()")
    close = function_scope(VOICE, "close()", 'showError(message, mode = "listen", startChunk = 0)')
    release = function_scope(VOICE, "releasePlayback()", "restoreComposerDraft()")
    assert "new window.SpeechSynthesisUtterance(preparedText)" in browser
    assert "preferredBrowserVoice(preparedText)" in browser
    assert "/[\\u0900-\\u097f]/.test(preparedText)" in browser
    assert "browserUtterance !== utterance" in browser
    assert "playbackOperationId !== thisOperation" in browser
    assert "operationId !== thisOperation" in browser
    assert "utterance.onstart" in browser
    assert "utterance.onend" in browser
    assert "utterance.onerror" in browser
    assert "window.speechSynthesis.pause()" in pause
    assert "window.speechSynthesis.resume()" in resume
    assert "cancelBrowserSpeech()" in release
    assert "releasePlayback()" in close
    assert "profileHints" in VOICE
    assert "voiceLanguage.startsWith(language)" in VOICE


def test_browser_end_advances_in_order_and_only_real_completion_relistens():
    browser = function_scope(
        VOICE,
        "playBrowserSpeechChunk(fallback, thisOperation, reasons = [], streamSequence = null)",
        "beginStreamQueue()",
    )
    finish = function_scope(VOICE, "finishWavPlayback(thisOperation)", "handleWavEnded()")
    assert "const nextChunk = chunkIndex + 1" in browser
    assert "playWavChunk(lastAssistantText, nextChunk, thisOperation)" in browser
    assert "else finishWavPlayback(thisOperation)" in browser
    assert browser.index("utterance.onend") < browser.index("finishWavPlayback(thisOperation)")
    assert "scheduleRelisten" not in browser
    assert "scheduleRelisten" in finish
    assert "window.speechSynthesis.speak(utterance)" in browser
    assert browser.index("window.speechSynthesis.speak(utterance)") > browser.index("utterance.onend")


def test_cloud_failure_metadata_selects_browser_without_duplicate_message_or_ask():
    service_error = function_scope(
        VOICE, "speechServiceError(response)", "browserSpeechAvailable()"
    )
    play_chunk = function_scope(
        VOICE,
        "playWavChunk(text, chunkIndex, thisOperation)",
        "requestWavSpeechAudio(text, thisOperation, startChunk = 0)",
    )
    assert "payload?.browser_fallback?.allowed === true" in service_error
    assert "payload.browser_fallback.text" in service_error
    assert "error?.browserFallback?.allowed === true" in play_chunk
    assert "playBrowserSpeechChunk(" in play_chunk
    assert 'fetch("/ask"' not in play_chunk
    assert "appendChild" not in play_chunk


def test_pause_resume_stop_and_close_control_actual_audio_and_release_resources():
    pause = function_scope(VOICE, "pauseAudio()", "stopAudio()")
    stop = function_scope(VOICE, "stopAudio()", "retry()")
    close = function_scope(VOICE, "close()", 'showError(message, mode = "listen", startChunk = 0)')
    release = function_scope(VOICE, "releasePlayback()", "restoreComposerDraft()")
    assert "legacyAudio.pause()" in pause
    assert "legacyAudio.play()" in VOICE
    assert "releasePlayback()" in stop
    assert "SPEAKING_STOPPED" in stop
    assert "operationId += 1" in close
    assert "VeyroSpeechToText?.cancel?.()" in close
    assert "stopLegacyAudio()" in release
    assert "URL.revokeObjectURL(url)" in release
    assert "controller.abort()" in VOICE
    assert "presentationState = PRESENTATION.CLOSED" in close
    assert "renderPresentation()" in close


def test_stale_async_work_is_rejected_and_retry_does_not_duplicate_the_ai_request():
    assert VOICE.count("operationId !== thisOperation") >= 5
    assert "controller.signal.aborted" in VOICE
    assert "playbackOperationId !== thisOperation" in VOICE
    retry = function_scope(VOICE, "retry()", "recordButton.addEventListener")
    assert "requestWavSpeechAudio(lastAssistantText, thisOperation, retryStartChunk)" in retry
    assert 'fetch("/ask"' not in retry
    assert "startRecording()" in retry


def test_close_preserves_unsent_draft_but_never_restores_an_accepted_voice_turn():
    restore = function_scope(VOICE, "restoreComposerDraft()", "open()")
    open_scope = function_scope(VOICE, "open()", "close()")
    assert "if (!composer || voiceTurnSubmitted) return" in restore
    assert "composer.value = savedComposerValue" in restore
    assert 'new Event("input", { bubbles: true })' in restore
    assert 'savedComposerValue = composer?.value || ""' in open_scope
    assert "voiceTurnSubmitted = false" in open_scope


def test_voice_ui_is_theme_safe_responsive_and_motion_safe():
    assert "var(--response-dialog-surface" in VOICE_CSS
    assert "var(--surface-text" in VOICE_CSS
    assert "var(--surface-muted" in VOICE_CSS
    assert "background: var(--response-dialog" in VOICE_CSS
    assert "body.voice-mode-open" in VOICE_CSS
    assert "@media (max-width: 768px)" in VOICE_CSS
    assert "env(safe-area-inset-bottom)" in VOICE_CSS
    assert "100dvh" in VOICE_CSS
    assert "--veyro-vv-height" in VOICE_CSS
    assert "@media (prefers-reduced-motion: reduce)" in VOICE_CSS
    assert "overflow-y: auto" in VOICE_CSS


def test_voice_copy_and_pause_boundary_use_valid_unicode_punctuation():
    assert "â€”" not in VOICE
    assert "â€¦" not in VOICE
    assert "[,;:\\-—]" in VOICE
    for status in (
        "Hearing you…",
        "Realtime response starting…",
        "Realtime response is starting…",
        "Realtime unavailable. Starting standard Voice Mode…",
    ):
        assert status in VOICE


def test_escape_backdrop_focus_return_and_focus_trap_are_installed_once():
    assert VOICE.count('document.addEventListener("keydown"') == 1
    assert VOICE.count('recordButton.addEventListener("click"') == 1
    assert VOICE.count('document.addEventListener("veyro:ask-finished"') == 1
    assert 'event.key === "Escape"' in VOICE
    assert 'event.key !== "Tab"' in VOICE
    assert "if (event.target === overlay) minimize()" in VOICE
    assert "focusReturnTarget?.focus?." in VOICE
    assert 'panel.focus({ preventScroll: true })' in VOICE


def test_noise_aware_vad_ignores_prespeech_silence_and_brief_pauses_then_finishes_once():
    vad = function_scope(VOICE, "handleSpeechLevel(event)", "speechServiceError(response)")
    assert "noiseFloor * VAD.NOISE_MULTIPLIER + VAD.NOISE_MARGIN" in vad
    assert "SPEECH_CONFIRM_MS: 160" in VOICE
    assert "MIN_SPEECH_MS: 320" in VOICE
    for setting in (
        "CONFIDENT_SILENCE_MS: 350",
        "NORMAL_SILENCE_MS: 600",
        "UNCERTAIN_SILENCE_MS: 1000",
        "NOISY_SILENCE_MS: 1250",
    ):
        assert setting in VOICE
    adaptive = function_scope(VOICE, "adaptiveSilenceWindow(session, now)", "startBargeInMonitor")
    assert "session.transcriptAuthoritative" in adaptive
    assert "transcriptStable" in adaptive
    assert "transcriptLooksIncomplete" in adaptive
    assert "signalToNoise" in adaptive
    assert "VAD.CONFIDENT_SILENCE_MS" in adaptive
    assert "VAD.NORMAL_SILENCE_MS" in adaptive
    assert "VAD.NOISY_SILENCE_MS" in adaptive
    assert "VAD.UNCERTAIN_SILENCE_MS" in adaptive
    assert "speechStartedAt === null" in vad
    assert "silenceDuration >= session.endSilenceMs" in vad
    assert 'finishRecording("silence")' in vad
    assert "session.finishClaimed" in VOICE
    assert VOICE.count('document.addEventListener("veyro:speech-level"') == 1
    assert 'document.dispatchEvent(new CustomEvent("veyro:speech-level"' in SPEECH
    assert "speechAutoSendOnNaturalEnd = options?.autoSendOnNaturalEnd === true" in SPEECH
    assert "if (speechAutoSendOnNaturalEnd) speechSendIntent = true" in SPEECH
    assert 'speechMicButton?.addEventListener("click", function () { void toggleSpeechToText(); })' in SPEECH


def test_natural_pause_and_noisy_turn_keep_the_conservative_end_window():
    incomplete = function_scope(VOICE, "transcriptLooksIncomplete(value)", "adaptiveSilenceWindow")
    adaptive = function_scope(VOICE, "adaptiveSilenceWindow(session, now)", "startBargeInMonitor")
    assert "because|so|then|that|to|for|with|if|when|while" in incomplete
    assert "aur|ya|lekin|kyunki|ki|phir|toh" in incomplete
    assert "if (noisy) return VAD.NOISY_SILENCE_MS" in adaptive
    assert "return VAD.UNCERTAIN_SILENCE_MS" in adaptive


def test_voice_perf_metrics_include_end_detection_and_real_playing_event():
    metrics = function_scope(VOICE, "timingMetrics()", "markTiming")
    report = function_scope(VOICE, "voicePerformanceReport()", "reportVoicePerformance")
    playing = function_scope(VOICE, "handleWavPlaying()", "handleWavError()")
    for metric in (
        "vadDelayMs", "sttDelayMs", "llmClientElapsedMs", "speakableClientDelayMs",
        "ttsEndToEndMs", "playbackStartupMs", "totalFirstPlaybackMs",
    ):
        assert metric in metrics
    assert 'console.debug("[VOICE PERF TRACE]"' in VOICE
    assert 'console.debug("[VOICE SLA MISS]"' in VOICE
    assert '"excellent"' in report and '"failed latency target"' in report
    assert "markTiming(\"t8\"" in playing
    assert "reportVoicePerformance()" in playing


def test_first_tts_path_records_headers_blob_object_url_and_play_call():
    streamed = function_scope(VOICE, "fetchStreamSegment(sequence, thisOperation)", "prefetchStreamWindow")
    playback = function_scope(VOICE, "playStreamSegment(sequence, thisOperation)", "maybeAdvanceStreamQueue")
    assert "diagnostics.ttsHeadersReceivedAt = performance.now()" in streamed
    assert "diagnostics.ttsBlobReadyAt = performance.now()" in streamed
    assert "diagnostics.ttsObjectUrlReadyAt = performance.now()" in streamed
    assert "recordServerTtsTiming(response)" in streamed
    assert streamed.index("ttsHeadersReceivedAt") < streamed.index("ttsBlobReadyAt")
    assert streamed.index("ttsBlobReadyAt") < streamed.index("ttsObjectUrlReadyAt")
    assert "diagnostics.audioPlayCalledAt = performance.now()" in playback


def test_first_stream_segment_has_a_hard_cloud_deadline_and_one_voice_fallback():
    streamed = function_scope(VOICE, "fetchStreamSegment(sequence, thisOperation)", "prefetchStreamWindow")
    playback = function_scope(VOICE, "playStreamSegment(sequence, thisOperation)", "maybeAdvanceStreamQueue")
    assert "const FIRST_TTS_CLOUD_DEADLINE_MS = 10000" in VOICE
    assert '"VEYRO_TTS_FIRST_CHUNK_TIMEOUT_SECONDS", 8.0, 2.0, 12.0' in TTS_SERVICE
    assert "speaking_style: SPEAKING_STYLE" in streamed
    assert "Promise.race" in streamed
    assert "controller.abort()" in streamed
    assert 'error.code = "first_tts_deadline"' in streamed
    assert "streamBrowserFallbackActive = true" in playback
    assert 'diagnostics.ttsModel = "browser-speech-synthesis"' in playback
    assert "streamBrowserFallbackActive" in function_scope(
        VOICE, "prefetchStreamWindow(thisOperation)", "showStreamPlaybackError"
    )


def test_cloud_tts_prefetch_locks_voice_engine_and_scheduled_audio_cleans_up():
    streamed = function_scope(VOICE, "fetchStreamSegment(sequence, thisOperation)", "prefetchStreamWindow")
    complete = function_scope(VOICE, "fetchWavChunk(text, chunkIndex, thisOperation)", "showWavPlaybackError")
    reset = function_scope(VOICE, "resetScheduledCloudAudio()", "destroyCloudAudioContext()")
    release = function_scope(VOICE, "releasePlayback()", "abortOwnedAsk(reason)")
    pause = function_scope(VOICE, "pauseAudio()", "toggleMute()")
    resume = function_scope(VOICE, "resumeAudio()", "pauseAudio()")
    for request in (streamed, complete):
        assert "voice_engine: activeSpeechEngine || undefined" in request
        assert "activeSpeechEngine !== engine" in request
        assert "decodeCloudAudio(blob)" in request
    prefetch = function_scope(VOICE, "prefetchStreamWindow(thisOperation)", "showStreamPlaybackError")
    assert "sequence > streamNextPlaybackSequence && !activeSpeechEngine" in prefetch
    assert "cloudAudioGeneration += 1" in reset
    assert "cloudAudioStartTimers.forEach" in reset
    assert "entry.source.onended = null" in reset
    assert "entry.source.stop()" in reset
    assert "resetScheduledCloudAudio()" in release
    assert 'cloudAudioContext?.state === "running"' in pause
    assert "cloudAudioContext.suspend()" in pause
    assert "if (cloudAudioPausePromise) await cloudAudioPausePromise" in resume
    assert 'cloudAudioContext?.state !== "running"' in resume
    assert "await cloudAudioContext?.resume()" in resume


def test_engine_diagnostics_report_actual_audible_output_and_never_transcripts():
    record = function_scope(VOICE, "recordAudibleEngine(kind, detail = {})", "diagnosticSnapshot()")
    browser = function_scope(
        VOICE, "playBrowserSpeechChunk(fallback, thisOperation", "beginStreamQueue"
    )
    scheduled = function_scope(VOICE, "markScheduledAudioStarted(sequence, thisOperation", "handleScheduledStreamEnded")
    assert "engine: engineDiagnosticSnapshot" in VOICE
    assert 'recordAudibleEngine("browser"' in browser
    assert 'recordAudibleEngine("gemini"' in scheduled
    assert "providerSwitchOccurred" in record
    assert "audioChunkCount" in record
    assert "timeToFirstAudioMs" in record
    assert "transcript" not in record.lower()
    assert "Windows/Browser fallback (not neural)" in browser


def test_scheduled_audio_trims_only_edge_silence_and_never_overlaps_chunks():
    audible = function_scope(VOICE, "audibleCloudAudioWindow(buffer)", "scheduleCloudAudioBuffer(audio, options)")
    scheduler = function_scope(VOICE, "scheduleCloudAudioBuffer(audio, options)", "prepareAudioPlayback()")
    assert "CLOUD_AUDIO_EDGE_PRESERVE_SECONDS" in audible
    assert "getChannelData(channel)" in audible
    assert "Math.max(0.01" in audible
    assert "cloudAudioScheduledUntil" in scheduler
    assert "const endAt = startAt + windowRange.duration" in scheduler
    assert "cloudAudioScheduledUntil = endAt" in scheduler
    assert "source.start(startAt, windowRange.offset, windowRange.duration)" in scheduler


def test_persisted_text_only_preference_blocks_device_speech_and_keeps_chat_answer():
    browser_fallback = function_scope(
        VOICE, "playBrowserSpeechChunk(fallback, thisOperation", "beginStreamQueue"
    )
    stream_error = function_scope(VOICE, "showStreamPlaybackError(error, sequence)", "playStreamSegment")
    wav_error = function_scope(VOICE, "showWavPlaybackError(error, chunkIndex)", "prefetchWavChunk")
    assert 'voiceFallbackMode() !== "browser"' in browser_fallback
    assert 'window.VeyroPreferences?.get?.("voice_fallback_mode")' in VOICE
    assert "The complete answer is available in chat." in stream_error
    assert "The complete answer is available in chat." in wav_error


def test_voice_open_warms_shared_capabilities_and_reusable_audio_without_dummy_tts():
    opened = function_scope(VOICE, "open()", "close()")
    warmup = function_scope(VOICE, "prepareAudioPlayback()", "cancelBrowserSpeech")
    assert "prepareAudioPlayback()" in opened
    assert 'legacyAudio.preload = "auto"' in warmup
    assert "legacyAudio.load()" in warmup
    assert 'fetch("/api/speech/synthesis"' not in warmup
    assert "legacyAudio.play()" not in warmup


def test_recoverable_422_rearms_voice_without_ask_or_duplicate_finish():
    speech_error = VOICE.split('} else if (speechState === "error")', 1)[1].split(
        'document.addEventListener("veyro:speech-transcript"', 1
    )[0]
    finish = function_scope(VOICE, 'finishRecording(reason = "manual")', "handleSpeechLevel(event)")
    assert '"transcription_provider_error"' in speech_error
    assert '"recording_too_short"' in speech_error
    assert "scheduleRelisten(operationId" in speech_error
    assert 'fetch("/ask"' not in speech_error
    assert "session.finishClaimed" in finish
    assert finish.count("finishAndSend") == 1


def test_natural_completion_and_stop_rearm_listening_but_close_cancels_rearm():
    finish = function_scope(VOICE, "finishWavPlayback(thisOperation)", "handleWavEnded()")
    ended = function_scope(VOICE, "handleWavEnded()", "handleWavError()")
    stop = function_scope(VOICE, "stopAudio()", "retry()")
    close = function_scope(VOICE, "close()", 'showError(message, mode = "listen", startChunk = 0)')
    assert "scheduleRelisten(operationId" in finish
    assert "finishWavPlayback(thisOperation)" in ended
    assert 'legacyAudio?.addEventListener("ended", handleWavEnded)' in VOICE
    assert "scheduleRelisten(operationId" in stop
    assert "clearRelistenTimer()" in close
    assert "releasePlayback()" in close
    assert "scheduleRelisten" not in close


def test_completed_turn_rearms_quickly_but_keeps_a_bounded_echo_guard():
    assert "const AUTO_RELISTEN_DELAY_MS = 220" in VOICE
    scheduled = function_scope(VOICE, "scheduleRelisten(expectedOperation", "function open()")
    assert "AUTO_RELISTEN_DELAY_MS" in scheduled
    assert "operationId !== expectedOperation" in scheduled
    assert "currentState === STATE.SPEAKING_STOPPED" in scheduled
    assert "[STATE.READY, STATE.SPEAKING_STOPPED].includes(currentState)" in scheduled


def test_voice_open_prepares_shared_stt_resources_in_the_user_gesture():
    opened = function_scope(VOICE, "open()", "close()")
    assert "window.VeyroSpeechToText?.prepare?.()" in opened
    assert opened.index("prepare?.()") < opened.index("sessionController?.open({")
    assert "window.VeyroConversationContext?.currentId?.()" in opened


def test_mic_is_off_during_thinking_and_audio_and_autoplay_keeps_ready_wav():
    set_state = function_scope(VOICE, "setState(nextState, options = {})", "updateViewportHeight()")
    autoplay = function_scope(VOICE, "playWavChunk(text, chunkIndex, thisOperation)", "requestWavSpeechAudio(text, thisOperation, startChunk = 0)")
    assert "const canStart = [STATE.READY, STATE.SPEAKING_STOPPED, STATE.ERROR]" in set_state
    assert "recordButton.disabled = realtimeActive || !(canStart || canFinish)" in set_state
    assert "NotAllowedError" in autoplay
    assert "STATE.SPEAKING_PAUSED" in autoplay
    assert "legacyAudio.src = audio.url" in autoplay
    assert "releasePlayback()" not in autoplay.split("NotAllowedError", 1)[1]


def test_generation_completion_cannot_relisten_before_real_audio_ended():
    request = function_scope(VOICE, "requestWavSpeechAudio(text, thisOperation, startChunk = 0)", "finishWavPlayback(thisOperation)")
    ended = function_scope(VOICE, "handleWavEnded()", "handleWavError()")
    assert "scheduleRelisten" not in request
    assert "finishWavPlayback(thisOperation)" in ended
    assert "playWavChunk(lastAssistantText, nextChunk" in ended
    assert "scheduleRelisten" not in ended


def test_wav_failure_is_visible_and_retries_same_reply_without_second_ask():
    failure = function_scope(VOICE, "showWavPlaybackError(error, chunkIndex)", "prefetchWavChunk(text, chunkIndex, thisOperation)")
    retry = function_scope(VOICE, "retry()", "recordButton.addEventListener")
    assert "Play / Retry" in failure
    assert '"speech_synthesis_busy"' in failure
    assert 'voiceFallbackMode() === "text_only" ? "listen" : lastAssistantText ? "tts" : "listen"' in failure
    assert "requestWavSpeechAudio(lastAssistantText, thisOperation, retryStartChunk)" in retry
    assert 'fetch("/ask"' not in retry


def test_full_voice_turn_uses_one_ask_and_one_tts_request_with_real_playback_controls(ui):
    page, _, errors = ui
    ask_requests = []
    tts_requests = []

    def fulfill_ask(route):
        ask_requests.append(route.request.post_data)
        route.fulfill(status=200, json={
            "reply": "नमस्ते! This is Veyro speaking.",
            "conversation_id": 401,
            "user_message_id": 402,
            "assistant_message_id": 403,
        })

    def fulfill_tts(route):
        tts_requests.append(route.request.post_data)
        pcm = b"\x00\x00" * 2400
        output = io.BytesIO()
        with wave.open(output, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(24000)
            wav_file.writeframes(pcm)
        route.fulfill(
            status=200,
            content_type="audio/wav",
            headers={"X-Veyro-Speech-Chunk": "0", "X-Veyro-Speech-Chunk-Count": "1"},
            body=output.getvalue(),
        )

    page.route("**/ask", fulfill_ask)
    page.route("**/api/speech/synthesis", fulfill_tts)
    page.evaluate("""() => {
        // This fixture checks the HTML audio controls, including the ended event.
        // Scheduled Web Audio playback is exercised by the streaming tests.
        window.AudioContext = undefined;
        window.webkitAudioContext = undefined;
        HTMLMediaElement.prototype.load = function () {};
        HTMLMediaElement.prototype.pause = function () {};
        HTMLMediaElement.prototype.play = function () {
            window.__voicePlayCalls += 1;
            return Promise.resolve();
        };
        window.__voicePlayCalls = 0;
        window.__speechStarts = 0;
        window.__speechCancels = 0;
        let speechState = 'idle';
        window.VeyroSpeechToText = {
            state: () => speechState,
            start: async () => {
                window.__speechStarts += 1;
                speechState = 'listening';
                document.dispatchEvent(new CustomEvent('veyro:speech-statechange', {
                    detail: { state: 'listening', sendIntent: false }
                }));
                return true;
            },
            finishAndSend: () => {
                speechState = 'idle';
                const input = document.getElementById('message');
                input.value = 'Hello Veyro';
                input.dispatchEvent(new Event('input', { bubbles: true }));
                document.dispatchEvent(new CustomEvent('veyro:speech-transcript', {
                    detail: { transcript: 'Hello Veyro', composerText: 'Hello Veyro', operationId: 71 }
                }));
                document.getElementById('sendBtn').click();
                return true;
            },
            cancel: () => { window.__speechCancels += 1; speechState = 'idle'; return true; }
        };
    }""")

    page.locator("#sendBtn").click()
    page.locator("#voiceModeOverlay").wait_for(state="visible")
    page.wait_for_function("VeyroVoiceMode.state() === VeyroVoiceMode.states.LISTENING")
    assert page.evaluate("window.__speechStarts") == 1
    page.evaluate("""() => {
        const level = (rms, timestamp) => document.dispatchEvent(new CustomEvent(
            'veyro:speech-level', { detail: { rms, timestamp } }
        ));
        level(0.006, 500);
        level(0.06, 1000);
        level(0.06, 1200);
        level(0.006, 1800);
    }""")
    assert page.evaluate("VeyroVoiceMode.state()") == "listening"
    page.evaluate("document.dispatchEvent(new CustomEvent('veyro:speech-level', { detail: { rms: 0.006, timestamp: 2500 } }))")
    page.wait_for_function("VeyroVoiceMode.state() === VeyroVoiceMode.states.SPEAKING")

    assert len(ask_requests) == 1
    assert len(tts_requests) == 1
    assert json.loads(tts_requests[0])["chunk_index"] == 0
    assert page.locator("#voiceModeTranscriptText").inner_text() == "Hello Veyro"
    assert page.locator(".message.ai").last.is_visible()
    assert page.evaluate("window.__voicePlayCalls") == 1
    page.wait_for_timeout(100)
    assert page.evaluate("window.__speechStarts") == 1
    assert page.evaluate("VeyroVoiceMode.state()") == "speaking"
    assert page.evaluate("VeyroVoiceMode.minimize()") is True
    assert page.evaluate("VeyroVoiceMode.presentation()") == "minimized"
    assert page.locator("#voiceModeOverlay").is_hidden()
    assert page.locator("#voiceModeMini").is_visible()
    assert page.locator("#voiceModeMiniState").inner_text() == "Speaking"
    assert page.locator(".message.ai").last.is_visible()
    assert page.evaluate("window.__speechCancels") == 0
    page.locator("#voiceModeMiniPlayback").click()
    assert page.evaluate("VeyroVoiceMode.state()") == "speaking_paused"
    assert page.locator("#voiceModeMiniState").inner_text() == "Paused"
    page.locator("#voiceModeMiniPlayback").click()
    page.wait_for_function("VeyroVoiceMode.state() === VeyroVoiceMode.states.SPEAKING")
    page.evaluate("document.getElementById('voiceModeAudio').dispatchEvent(new Event('ended'))")
    page.wait_for_function("window.__speechStarts === 2 && VeyroVoiceMode.state() === VeyroVoiceMode.states.LISTENING")
    assert page.evaluate("VeyroVoiceMode.presentation()") == "minimized"
    assert page.locator("#voiceModeMiniState").inner_text() == "Listening"
    assert page.evaluate("VeyroVoiceMode.expand()") is True
    assert page.evaluate("window.__speechStarts") == 2
    assert page.locator("#voiceModeOverlay").is_visible()
    page.evaluate("VeyroVoiceMode.minimize()")
    page.locator("#voiceModeMiniClose").click()
    assert page.locator("#voiceModeOverlay").is_hidden()
    assert page.locator("#voiceModeMini").is_hidden()
    assert page.evaluate("window.__speechCancels") == 1
    page.wait_for_timeout(550)
    assert page.evaluate("window.__speechStarts") == 2
    page.locator("#sendBtn").click()
    page.locator("#voiceModeOverlay").wait_for(state="visible")
    page.wait_for_function("window.__speechStarts === 3 && VeyroVoiceMode.state() === VeyroVoiceMode.states.LISTENING")
    assert page.locator("#voiceModeOverlay").count() == 1
    page.locator("#voiceModeClose").click()
    assert not errors


@pytest.mark.parametrize("viewport", [
    {"width": 1280, "height": 900},
    {"width": 820, "height": 900},
    {"width": 390, "height": 844},
    {"width": 360, "height": 560},
])
@pytest.mark.parametrize("theme", ["system", "dark", "light", "glass", "monochrome"])
def test_voice_mode_panel_remains_visible_and_usable_across_themes_and_sizes(ui, viewport, theme):
    page, _, errors = ui
    page.set_viewport_size(viewport)
    page.evaluate("theme => { applyTheme(theme, false); VeyroVoiceMode.open(); }", theme)
    panel = page.locator("#voiceModePanel")
    box = panel.bounding_box()
    assert box
    assert box["x"] >= 0 and box["y"] >= 0
    assert box["x"] + box["width"] <= viewport["width"] + 1
    assert box["y"] + box["height"] <= viewport["height"] + 1
    assert page.locator("#voiceModeRecord").is_visible()
    assert page.locator("#voiceModeClose").is_visible()
    surface = panel.evaluate("""node => {
        const style = getComputedStyle(node);
        return { color: style.backgroundColor, image: style.backgroundImage };
    }""")
    assert (
        surface["color"] not in {"rgba(0, 0, 0, 0)", "transparent"}
        or surface["image"] != "none"
    )
    assert not errors
