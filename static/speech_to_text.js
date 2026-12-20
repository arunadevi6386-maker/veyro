// Veyro multilingual speech-to-text. One microphone stream feeds Gemini Live
// transcription and the existing MediaRecorder batch fallback. Speech only
// sends after an explicit primary-action finalize-and-send request.
(function () {
    "use strict";

    const speechInput = document.getElementById("message");
    const speechMicButton = document.getElementById("micBtn");
    const speechVisionButton = document.getElementById("visionBtn");
    const speechRailVisionButton = document.querySelector('[data-mobile-compact-quick-action="vision"]');
    const speechRailButton = document.querySelector('[data-mobile-compact-quick-action="speech"]');
    const speechSendButton = document.getElementById("sendBtn");
    const speechStatus = document.getElementById("speechStatus");
    const speechInputBox = speechInput?.closest(".input-box") || null;
    const speechInputFeedback = document.getElementById("speechInputFeedback");
    const speechInputFeedbackLabel = document.getElementById("speechInputFeedbackLabel");
    const speechWaveform = speechInputFeedback?.querySelector(".speech-waveform") || null;
    const speechWaveformBars = Array.from(
        speechInputFeedback?.querySelectorAll(".speech-waveform-bar") || [],
    );
    const speechReducedMotion = typeof window.matchMedia === "function"
        ? window.matchMedia("(prefers-reduced-motion: reduce)")
        : null;
    const speechDebugParams = new URLSearchParams(window.location.search);
    const speechLiveDebug = speechDebugParams.get("speech_live_debug") === "1"
        || speechDebugParams.get("voice_debug") === "1";
    const BrowserSpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition || null;
    const MAX_SPEECH_RECORDING_MS = 90 * 1000;
    const LIVE_FINALIZATION_TIMEOUT_MS = 2600;
    const LIVE_PCM_RATE = 16000;
    const LIVE_PCM_CHUNK_FRAMES = 1600;
    const MEDIA_RECORDER_TIMESLICE_MS = 250;
    const MIN_RECORDED_AUDIO_BYTES = 1024;
    const MIN_RECORDED_AUDIO_MS = 700;
    const SPEECH_STATES = Object.freeze({
        IDLE: "idle",
        RECORDING_ACTIVE: "listening",
        RECORDING_PAUSED: "paused",
        FINALIZING_SEND: "finalizing",
        PROCESSING: "processing",
        CANCELLING: "cancelling",
        ERROR: "error",
    });
    const LIVE_TECHNICAL_VOCABULARY = [
        "Veyro", "GitHub", "Python", "JavaScript", "API", "Railway",
        "VisualViewport", "CSS", "HTML", "Fast", "Normal", "Smart", "Vision", "Mic",
    ];

    let speechState = SPEECH_STATES.IDLE;
    let speechMode = null;
    let speechRecorder = null;
    let speechRecorderPauseRequested = false;
    let speechStream = null;
    let speechStopTimer = null;
    let speechUploadController = null;
    let speechLiveTokenController = null;
    let speechOperationId = 0;
    let browserRecognition = null;
    let browserRecognitionFailed = false;
    let browserStopRequested = false;
    let browserPauseRequested = false;
    let browserResumePending = false;
    let browserPriorCommittedSpeech = "";
    let speechPermissionDenied = false;
    let speechRetainMicrophone = false;
    let speechLevelMonitoring = false;
    let speechMicrophoneMuted = false;

    // The visible value is always existingDraft + committedSpeech + currentInterimSpeech.
    let speechExistingDraft = "";
    let speechCommittedSpeech = "";
    let speechCurrentInterimSpeech = "";
    let speechInterimRevision = 0;
    let speechLastFinalKey = "";
    let speechSendIntent = false;
    let speechSendConsumed = false;
    let speechAutoSendOnNaturalEnd = false;
    let speechFinalizationConsumed = false;
    let speechPreferCommittedLive = false;
    let speechLastMicFunction = "pause";
    let speechTranscriptLastChangedAt = 0;
    let speechCommittedAt = 0;
    let speechCapabilitiesPromise = null;

    let speechAudioContext = null;
    let speechAudioSource = null;
    let speechAnalyser = null;
    let speechAmplitudeData = null;
    let speechWaveformRaf = null;
    let speechSmoothedAmplitude = 0;
    let speechLastLevelEventAt = 0;
    let speechPcmProcessor = null;
    let speechPcmPending = [];

    let speechLiveSocket = null;
    let speechLiveReady = false;
    let speechLiveFailed = false;
    let speechLiveFinalizing = false;
    let speechLiveFinalPromise = null;
    let speechLiveFinalResolve = null;
    let speechLiveFinalTimer = null;
    let speechLiveAudioChunkCount = 0;
    let speechLiveFailureReason = "";
    let speechRecorderStartedAt = 0;
    let speechRecorderStopRequestedAt = 0;
    let speechRecorderFinalDataAt = 0;
    let speechRecorderDataEvents = 0;
    let speechRecorderEncodedBytes = 0;

    const speechFinalSegments = new Map();
    const SPEECH_BAR_GAINS = [0.58, 0.82, 1.04, 1.18, 1.04, 0.82, 0.58];
    const speechMicIcon = speechMicButton?.querySelector("i") || null;
    const speechVisionIcon = speechVisionButton?.querySelector("i") || null;
    const speechRailVisionIcon = speechRailVisionButton?.querySelector("i") || null;
    const speechRailIcon = speechRailButton?.querySelector("i") || null;
    const speechVisionIdleTitle = speechVisionButton?.title || "Veyro Vision is coming soon";
    const speechVisionIdleLabel = speechVisionButton?.getAttribute("aria-label") || speechVisionIdleTitle;
    const speechRailVisionIdleTitle = speechRailVisionButton?.title || speechVisionIdleTitle;
    const speechRailVisionIdleLabel = speechRailVisionButton?.getAttribute("aria-label")
        || speechRailVisionIdleTitle;

    function normalizeSpeechTranscript(value) {
        return String(value || "").replace(/\s+/gu, " ").trim();
    }

    function joinSpeechTranscript(existing, spoken) {
        const current = String(existing || "");
        const transcript = normalizeSpeechTranscript(spoken);
        if (!transcript) return current;
        if (!current) return transcript;
        const needsSpace = !/\s$/u.test(current) && !/^[,.;:!?…।)\]}]/u.test(transcript);
        return `${current}${needsSpace ? " " : ""}${transcript}`;
    }

    function applySpeechTranscript(existing, transcript) {
        if (!speechInput) return;
        speechInput.value = joinSpeechTranscript(existing, transcript);
        speechInput.dispatchEvent(new Event("input", { bubbles: true }));
    }

    function traceSpeechLiveEvent(kind, value) {
        if (!speechLiveDebug) return;
        console.debug(`[STT Live] ${kind} chars=${String(value || "").length}`);
    }

    function traceSpeechLiveStatus(status) {
        if (!speechLiveDebug) return;
        console.debug(`[STT Live] ${status}`);
    }

    function speechDiagnosticSnapshot() {
        return {
            operationId: speechOperationId,
            state: speechState,
            mode: speechMode,
            recorderStartedAt: speechRecorderStartedAt,
            recorderStopRequestedAt: speechRecorderStopRequestedAt,
            recorderFinalDataAt: speechRecorderFinalDataAt,
            recorderDataEvents: speechRecorderDataEvents,
            recorderEncodedBytes: speechRecorderEncodedBytes,
        };
    }

    function combinedLiveSpeechTranscript() {
        return joinSpeechTranscript(speechCommittedSpeech, speechCurrentInterimSpeech);
    }

    function speechPreviewCandidateText() {
        const recognizedSpeech = combinedLiveSpeechTranscript();
        return normalizeSpeechTranscript(recognizedSpeech)
            ? joinSpeechTranscript(speechExistingDraft, recognizedSpeech)
            : "";
    }

    function updateSpeechMessagePreview(value = "") {
        return window.VeyroSpeechPreview?.update?.({
            sessionId: speechOperationId,
            text: value,
        }) || null;
    }

    function removeSpeechMessagePreview(reason = "cleanup") {
        return window.VeyroSpeechPreview?.remove?.(reason) === true;
    }

    function prepareSpeechMessagePreviewForSend() {
        return window.VeyroSpeechPreview?.prepareForSend?.({
            sessionId: speechOperationId,
            text: speechInput?.value || "",
        }) === true;
    }

    function renderLiveSpeechTranscript() {
        const now = performance.now();
        applySpeechTranscript(speechExistingDraft, combinedLiveSpeechTranscript());
        updateSpeechMessagePreview(speechPreviewCandidateText());
        document.dispatchEvent(new CustomEvent("veyro:speech-interim", {
            detail: {
                transcript: combinedLiveSpeechTranscript(),
                committedTranscript: speechCommittedSpeech,
                interimTranscript: speechCurrentInterimSpeech,
                authoritative: Boolean(
                    normalizeSpeechTranscript(speechCommittedSpeech)
                    && !normalizeSpeechTranscript(speechCurrentInterimSpeech)
                ),
                stableForMs: speechTranscriptLastChangedAt
                    ? Math.max(0, Math.round(now - speechTranscriptLastChangedAt))
                    : 0,
                committedAt: speechCommittedAt || null,
                operationId: speechOperationId,
            },
        }));
    }

    function resetSpeechTranscriptSession() {
        removeSpeechMessagePreview("session-reset");
        speechExistingDraft = speechInput?.value || "";
        speechCommittedSpeech = "";
        speechCurrentInterimSpeech = "";
        browserPriorCommittedSpeech = "";
        speechInterimRevision = 0;
        speechLastFinalKey = "";
        speechFinalSegments.clear();
        speechSendIntent = false;
        speechSendConsumed = false;
        speechAutoSendOnNaturalEnd = false;
        speechFinalizationConsumed = false;
        speechPreferCommittedLive = false;
        speechTranscriptLastChangedAt = 0;
        speechCommittedAt = 0;
    }

    function replaceLiveInterimSpeech(value) {
        const interim = normalizeSpeechTranscript(value);
        if (interim === speechCurrentInterimSpeech) return;
        speechCurrentInterimSpeech = interim;
        speechInterimRevision += 1;
        speechTranscriptLastChangedAt = performance.now();
        renderLiveSpeechTranscript();
    }

    function commitLiveFinalSpeech(value) {
        const finalText = normalizeSpeechTranscript(value);
        if (!finalText) return false;
        const finalKey = `${speechInterimRevision}:${finalText}`;
        if (finalKey === speechLastFinalKey) return false;
        speechLastFinalKey = finalKey;
        speechCommittedSpeech = joinSpeechTranscript(speechCommittedSpeech, finalText);
        speechCurrentInterimSpeech = "";
        speechCommittedAt = performance.now();
        speechTranscriptLastChangedAt = speechCommittedAt;
        renderLiveSpeechTranscript();
        return true;
    }

    function syncSpeechFeedbackBounds() {
        if (!speechInputFeedback || !speechInput || speechInputFeedback.hidden) return;
        speechInputFeedback.style.setProperty("--speech-feedback-left", `${speechInput.offsetLeft}px`);
        speechInputFeedback.style.setProperty("--speech-feedback-top", `${speechInput.offsetTop}px`);
        speechInputFeedback.style.setProperty("--speech-feedback-width", `${speechInput.offsetWidth}px`);
        speechInputFeedback.style.setProperty("--speech-feedback-height", `${speechInput.offsetHeight}px`);
    }

    function setSpeechFeedbackMode(mode = "generic") {
        if (!speechWaveform) return;
        speechWaveform.classList.toggle("is-audio-reactive", mode === "audio-reactive");
        speechWaveform.classList.toggle("is-generic", mode === "generic");
        speechWaveform.classList.toggle("is-paused", mode === "paused");
    }

    function resetSpeechWaveformBars() {
        speechSmoothedAmplitude = 0;
        speechLastLevelEventAt = 0;
        speechWaveformBars.forEach(function (bar) { bar.style.removeProperty("transform"); });
    }

    function stopSpeechPcmCapture({ flush = false } = {}) {
        if (flush) flushSpeechPcmChunks(true);
        if (speechPcmProcessor) {
            speechPcmProcessor.onaudioprocess = null;
            try { speechPcmProcessor.disconnect(); } catch (_error) { /* already disconnected */ }
        }
        speechPcmProcessor = null;
        speechPcmPending = [];
    }

    function cleanupSpeechAnalyser({ preserveAudioContext = false } = {}) {
        if (speechWaveformRaf !== null) {
            window.cancelAnimationFrame(speechWaveformRaf);
            speechWaveformRaf = null;
        }
        stopSpeechPcmCapture();
        try { speechAudioSource?.disconnect(); } catch (_error) { /* already disconnected */ }
        try { speechAnalyser?.disconnect(); } catch (_error) { /* already disconnected */ }
        const context = speechAudioContext;
        speechAudioSource = null;
        speechAnalyser = null;
        speechAmplitudeData = null;
        speechLevelMonitoring = false;
        speechAudioContext = preserveAudioContext ? context : null;
        resetSpeechWaveformBars();
        setSpeechFeedbackMode("generic");
        if (!preserveAudioContext && context && context.state !== "closed") {
            try {
                const closing = context.close();
                if (closing?.catch) closing.catch(function () { /* cleanup is best effort */ });
            } catch (_error) { /* cleanup is best effort */ }
        }
    }

    function prepareSpeechAudioContext() {
        if (speechAudioContext && speechAudioContext.state !== "closed") return true;
        const AudioContextConstructor = window.AudioContext || window.webkitAudioContext;
        if (!AudioContextConstructor) return false;
        try {
            // This runs synchronously inside the initiating Mic/rail gesture so
            // iOS Safari grants the later PCM graph an activated audio context.
            speechAudioContext = new AudioContextConstructor();
            if (speechAudioContext.state === "suspended") {
                const resuming = speechAudioContext.resume();
                if (resuming?.catch) resuming.catch(function () { /* retry after stream setup */ });
            }
            return true;
        } catch (_error) {
            speechAudioContext = null;
            return false;
        }
    }

    function prepareSpeechToText() {
        // Called from the Voice button's user gesture. This primes the shared
        // capability lookup and audio context without opening the microphone.
        prepareSpeechAudioContext();
        void fetchSpeechCapabilities();
        return true;
    }

    function renderSpeechAmplitude() {
        if ((speechState !== "listening" && !speechLevelMonitoring) || !speechAnalyser || !speechAmplitudeData) {
            speechWaveformRaf = null;
            return;
        }
        speechAnalyser.getByteTimeDomainData(speechAmplitudeData);
        let sumSquares = 0;
        for (let index = 0; index < speechAmplitudeData.length; index += 1) {
            const normalized = (speechAmplitudeData[index] - 128) / 128;
            sumSquares += normalized * normalized;
        }
        const rms = Math.sqrt(sumSquares / speechAmplitudeData.length);
        const target = Math.min(1, Math.max(0, (rms - 0.018) * 7.5));
        speechSmoothedAmplitude += (target - speechSmoothedAmplitude) * 0.24;
        const now = performance.now();
        if (now - speechLastLevelEventAt >= 50) {
            speechLastLevelEventAt = now;
            document.dispatchEvent(new CustomEvent("veyro:speech-level", {
                detail: {
                    rms,
                    smoothed: speechSmoothedAmplitude,
                    operationId: speechOperationId,
                    timestamp: now,
                    monitoring: speechLevelMonitoring,
                    muted: speechMicrophoneMuted,
                },
            }));
        }
        if (!speechLevelMonitoring && !speechReducedMotion?.matches) {
            speechWaveformBars.forEach(function (bar, index) {
                const gain = SPEECH_BAR_GAINS[index] || 1;
                const scale = 0.28 + Math.min(1, speechSmoothedAmplitude * gain) * 0.92;
                bar.style.transform = `scaleY(${scale.toFixed(3)})`;
            });
        }
        speechWaveformRaf = window.requestAnimationFrame(renderSpeechAmplitude);
    }

    function startSpeechAnalyser(stream, { monitoring = false } = {}) {
        cleanupSpeechAnalyser({ preserveAudioContext: true });
        if (!speechInputFeedback || !stream) return false;
        const AudioContextConstructor = window.AudioContext || window.webkitAudioContext;
        if (!AudioContextConstructor) return false;
        try {
            if (!speechAudioContext || speechAudioContext.state === "closed") {
                speechAudioContext = new AudioContextConstructor();
            }
            speechAudioSource = speechAudioContext.createMediaStreamSource(stream);
            speechAnalyser = speechAudioContext.createAnalyser();
            speechAnalyser.fftSize = 256;
            speechAnalyser.smoothingTimeConstant = 0.68;
            speechAmplitudeData = new Uint8Array(speechAnalyser.fftSize);
            speechAudioSource.connect(speechAnalyser);
            speechLevelMonitoring = monitoring;
            if (!monitoring && !speechReducedMotion?.matches) {
                setSpeechFeedbackMode("audio-reactive");
            }
            speechWaveformRaf = window.requestAnimationFrame(renderSpeechAmplitude);
            if (speechAudioContext.state === "suspended") {
                const resuming = speechAudioContext.resume();
                if (resuming?.catch) resuming.catch(function () { /* generic waveform remains */ });
            }
            return true;
        } catch (_error) {
            cleanupSpeechAnalyser();
            return false;
        }
    }

    function setSpeechFeedbackState(nextState) {
        if (speechInputBox) speechInputBox.dataset.speechState = nextState;
        if (!speechInputFeedback || !speechInput) return;
        const feedbackVisible = ["listening", "paused", "finalizing", "processing"].includes(nextState);
        speechInput.classList.toggle("is-speech-feedback-visible", feedbackVisible);
        speechInputFeedback.dataset.state = nextState;
        speechInputFeedback.hidden = !feedbackVisible;
        if (speechInputFeedbackLabel) {
            speechInputFeedbackLabel.textContent = nextState === "listening"
                ? "Listening"
                : nextState === "paused"
                    ? "Recording paused"
                : nextState === "finalizing"
                    ? "Finishing speech"
                    : nextState === "processing"
                        ? "Processing speech..."
                        : "";
        }
        if (feedbackVisible) {
            syncSpeechFeedbackBounds();
            window.requestAnimationFrame(syncSpeechFeedbackBounds);
        }
    }

    function setSpeechNotice(message = "", state = "") {
        if (!speechStatus) return;
        if (window.VeyroNoticeLifetime?.show) {
            window.VeyroNoticeLifetime.show({
                surface: speechStatus,
                message,
                type: state,
                dismissLabel: "Dismiss speech notice",
            });
            return;
        }
        speechStatus.textContent = message;
        speechStatus.hidden = !message;
        if (state) speechStatus.dataset.state = state;
        else delete speechStatus.dataset.state;
    }

    function speechControlsOwned(state = speechState) {
        return ["listening", "paused", "finalizing", "processing"].includes(state)
            || state === "cancelling";
    }

    function setSpeechControl(button, icon, {
        action,
        label,
        iconClass,
        disabled = false,
        pressed = null,
    }) {
        if (!button) return;
        button.dataset.speechControl = action;
        button.title = label;
        button.setAttribute("aria-label", label);
        button.disabled = disabled;
        button.setAttribute("aria-disabled", String(disabled));
        if (pressed === null) button.removeAttribute("aria-pressed");
        else button.setAttribute("aria-pressed", String(pressed));
        if (icon) icon.className = iconClass;
    }

    function renderPrimarySpeechControls() {
        if (!speechMicButton || !speechVisionButton) return;
        const ownsControls = speechControlsOwned();
        const cancelLocked = speechState === "finalizing"
            || speechState === "cancelling"
            || (speechState === "processing" && speechSendIntent);
        const micLocked = ["finalizing", "processing", "cancelling"].includes(speechState);

        if (!ownsControls) {
            setSpeechControl(speechVisionButton, speechVisionIcon, {
                action: "vision",
                label: speechVisionIdleLabel,
                iconClass: "fa-solid fa-eye",
            });
            setSpeechControl(speechMicButton, speechMicIcon, {
                action: "start",
                label: speechState === "error"
                    ? "Speech-to-text unavailable — tap to retry"
                    : "Start voice input",
                iconClass: "fa-solid fa-microphone",
                pressed: false,
            });
            return;
        }

        setSpeechControl(speechVisionButton, speechVisionIcon, {
            action: "cancel",
            label: "Cancel voice recording",
            iconClass: "fa-solid fa-xmark",
            disabled: cancelLocked,
        });

        if (speechState === "listening") speechLastMicFunction = "pause";
        else if (speechState === "paused") speechLastMicFunction = "resume";
        const resumeControl = speechLastMicFunction === "resume";
        setSpeechControl(speechMicButton, speechMicIcon, {
            action: resumeControl ? "resume" : "pause",
            label: resumeControl ? "Resume recording" : "Pause recording",
            iconClass: resumeControl ? "fa-solid fa-play" : "fa-solid fa-pause",
            disabled: micLocked,
            pressed: speechState === "listening",
        });
    }

    function renderMobileCompactRailControls() {
        if (!speechRailVisionButton || !speechRailButton) return;
        const ownsControls = speechControlsOwned();
        const cancelLocked = speechState === "finalizing"
            || speechState === "cancelling"
            || (speechState === "processing" && speechSendIntent);
        const micLocked = ["finalizing", "processing", "cancelling"].includes(speechState);

        if (!ownsControls) {
            setSpeechControl(speechRailVisionButton, speechRailVisionIcon, {
                action: "vision",
                label: speechRailVisionIdleLabel,
                iconClass: "fa-solid fa-eye",
            });
            setSpeechControl(speechRailButton, speechRailIcon, {
                action: "start",
                label: speechState === "error"
                    ? "Speech-to-text unavailable — tap to retry"
                    : "Start voice input",
                iconClass: "fa-solid fa-microphone",
                pressed: false,
            });
            return;
        }

        setSpeechControl(speechRailVisionButton, speechRailVisionIcon, {
            action: "cancel",
            label: "Cancel voice recording",
            iconClass: "fa-solid fa-xmark",
            disabled: cancelLocked,
        });
        const resumeControl = speechState === "paused"
            || (speechState !== "listening" && speechLastMicFunction === "resume");
        setSpeechControl(speechRailButton, speechRailIcon, {
            action: resumeControl ? "resume" : "pause",
            label: resumeControl ? "Resume recording" : "Pause recording",
            iconClass: resumeControl ? "fa-solid fa-play" : "fa-solid fa-pause",
            disabled: micLocked,
            pressed: speechState === "listening",
        });
    }

    function renderSpeechControls() {
        renderPrimarySpeechControls();
        renderMobileCompactRailControls();
    }

    function setSpeechState(nextState, eventDetail = {}) {
        speechState = nextState;
        if (nextState !== "listening" && !speechLevelMonitoring) {
            const keepWarm = speechRetainMicrophone
                && ["finalizing", "processing", "idle"].includes(nextState);
            cleanupSpeechAnalyser({ preserveAudioContext: keepWarm });
        }
        if (nextState === "paused") setSpeechFeedbackMode("paused");
        setSpeechFeedbackState(nextState);
        const busy = nextState === "finalizing" || nextState === "processing" || nextState === "cancelling";
        [speechMicButton, speechRailButton].forEach(function (control) {
            if (!control) return;
            control.dataset.speechState = nextState;
            control.classList.toggle("is-listening", nextState === "listening");
            control.classList.toggle("is-processing", busy);
        });
        [speechVisionButton, speechRailVisionButton].forEach(function (control) {
            if (!control) return;
            control.dataset.speechState = nextState;
            control.classList.toggle("is-processing", busy);
        });
        renderSpeechControls();
        document.dispatchEvent(new CustomEvent("veyro:speech-statechange", {
            detail: { state: nextState, sendIntent: speechSendIntent, ...eventDetail },
        }));
    }

    function clearSpeechStopTimer() {
        if (speechStopTimer !== null) window.clearTimeout(speechStopTimer);
        speechStopTimer = null;
    }

    function releaseSpeechStream() {
        speechLevelMonitoring = false;
        cleanupSpeechAnalyser({ preserveAudioContext: true });
        if (speechStream) speechStream.getTracks().forEach(function (track) { track.stop(); });
        speechStream = null;
        speechLevelMonitoring = false;
        speechMicrophoneMuted = false;
    }

    function usableRetainedSpeechStream() {
        if (!speechStream) return null;
        const tracks = speechStream.getAudioTracks?.() || [];
        return tracks.length && tracks.every(function (track) { return track.readyState !== "ended"; })
            ? speechStream
            : null;
    }

    function monitorSpeechLevels() {
        const stream = usableRetainedSpeechStream();
        if (!speechRetainMicrophone || !stream || speechMicrophoneMuted) return false;
        stream.getAudioTracks?.().forEach(function (track) { track.enabled = true; });
        return startSpeechAnalyser(stream, { monitoring: true });
    }

    function stopSpeechLevelMonitor({ release = false } = {}) {
        speechLevelMonitoring = false;
        cleanupSpeechAnalyser({ preserveAudioContext: !release });
        if (release) {
            speechRetainMicrophone = false;
            releaseSpeechStream();
        }
        return true;
    }

    function setSpeechMicrophoneMuted(muted) {
        speechMicrophoneMuted = muted === true;
        speechStream?.getAudioTracks?.().forEach(function (track) {
            track.enabled = !speechMicrophoneMuted;
        });
        if (speechMicrophoneMuted) stopSpeechLevelMonitor();
        else if (speechState === "idle" && speechRetainMicrophone) monitorSpeechLevels();
        return speechMicrophoneMuted;
    }

    function preferredSpeechMimeType() {
        if (!window.MediaRecorder) return "";
        const candidates = [
            "audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus",
        ];
        if (typeof window.MediaRecorder.isTypeSupported !== "function") return "";
        return candidates.find(function (mime) { return window.MediaRecorder.isTypeSupported(mime); }) || "";
    }

    function speechFilename(mimeType) {
        const base = String(mimeType || "").split(";", 1)[0].trim().toLowerCase();
        const extensions = {
            "audio/webm": "webm", "audio/mp4": "m4a", "audio/m4a": "m4a",
            "audio/ogg": "ogg", "audio/wav": "wav", "audio/mpeg": "mp3",
            "audio/mp3": "mp3", "audio/aac": "aac", "audio/flac": "flac", "audio/opus": "opus",
        };
        return `speech.${extensions[base] || "webm"}`;
    }

    async function fetchSpeechCapabilities() {
        if (speechCapabilitiesPromise) return speechCapabilitiesPromise;
        speechCapabilitiesPromise = (async function () {
            try {
                const response = await fetch("/api/speech/capabilities", { headers: { Accept: "application/json" } });
                if (!response.ok) return null;
                const data = await response.json();
                return data?.capabilities || null;
            } catch (_error) {
                return null;
            }
        }());
        const capabilities = await speechCapabilitiesPromise;
        if (!capabilities) speechCapabilitiesPromise = null;
        return capabilities;
    }

    function speechErrorMessage(error) {
        const name = String(error?.name || "");
        if (name === "NotAllowedError" || name === "SecurityError") {
            speechPermissionDenied = true;
            return "Microphone permission was denied.";
        }
        if (name === "NotFoundError" || name === "DevicesNotFoundError") return "No microphone was found.";
        if (name === "NotReadableError" || name === "TrackStartError") return "The microphone is already in use.";
        return "Speech-to-text could not start. Please try again.";
    }

    function clearLiveFinalizationTimers() {
        if (speechLiveFinalTimer !== null) window.clearTimeout(speechLiveFinalTimer);
        speechLiveFinalTimer = null;
    }

    function resolveLiveFinalization(hasFinal = false) {
        clearLiveFinalizationTimers();
        const resolve = speechLiveFinalResolve;
        speechLiveFinalResolve = null;
        if (resolve) {
            resolve(Boolean(
                hasFinal
                && normalizeSpeechTranscript(speechCommittedSpeech)
                && !normalizeSpeechTranscript(speechCurrentInterimSpeech)
            ));
        }
    }

    function cleanupSpeechLiveSocket() {
        clearLiveFinalizationTimers();
        speechLiveTokenController?.abort();
        speechLiveTokenController = null;
        stopSpeechPcmCapture();
        const socket = speechLiveSocket;
        speechLiveSocket = null;
        speechLiveReady = false;
        speechLiveFinalizing = false;
        speechLiveFinalPromise = null;
        speechLiveFinalResolve = null;
        if (socket && socket.readyState < WebSocket.CLOSING) {
            try { socket.close(1000, "speech session complete"); } catch (_error) { /* best effort */ }
        }
    }

    function preserveCommittedSpeechOnly() {
        speechCurrentInterimSpeech = "";
        renderLiveSpeechTranscript();
    }

    function clearSpeechComposer() {
        speechExistingDraft = "";
        speechCommittedSpeech = "";
        speechCurrentInterimSpeech = "";
        browserPriorCommittedSpeech = "";
        speechInterimRevision = 0;
        speechLastFinalKey = "";
        speechFinalSegments.clear();
        applySpeechTranscript("", "");
    }

    function failSpeech(message, {
        errorCode = "speech_error",
        retryable = true,
        httpStatus = null,
    } = {}) {
        clearSpeechStopTimer();
        // Retire the complete operation before stopping browser primitives.
        // Their stop/error callbacks may still run, but the operation guard
        // prevents them from changing this error state or a later recording.
        speechOperationId += 1;
        const recorder = speechRecorder;
        const recognition = browserRecognition;
        speechRecorder = null;
        browserRecognition = null;
        speechRecorderPauseRequested = false;
        browserPauseRequested = false;
        browserResumePending = false;
        speechUploadController?.abort();
        speechUploadController = null;
        resolveLiveFinalization(false);
        cleanupSpeechLiveSocket();
        try {
            if (recorder?.state && recorder.state !== "inactive") recorder.stop();
        } catch (_error) { /* recorder is already stopping */ }
        try { recognition?.abort(); } catch (_error) { /* recognition is already stopping */ }
        releaseSpeechStream();
        speechSendIntent = false;
        speechMode = null;
        preserveCommittedSpeechOnly();
        removeSpeechMessagePreview("error");
        setSpeechNotice(message, "error");
        setSpeechState("error", { errorCode, message, retryable, httpStatus });
    }

    function sendFinalizedSpeechOnce() {
        if (!speechSendIntent || speechSendConsumed) return false;
        speechSendIntent = false;
        const sendable = Boolean(normalizeSpeechTranscript(speechInput?.value));
        if (!sendable || !speechSendButton) {
            removeSpeechMessagePreview("empty-final");
            setSpeechNotice("No speech was recognized. Please try again.", "error");
            return false;
        }
        if (!prepareSpeechMessagePreviewForSend()) removeSpeechMessagePreview("send-adoption-unavailable");
        speechSendConsumed = true;
        // Reuse the existing handler, including validation, animation, and its
        // own duplicate-send protection. Do not duplicate chat request logic.
        speechSendButton.click();
        return true;
    }

    function finishSpeechWithTranscript(transcript, { source = "unknown" } = {}) {
        if (speechFinalizationConsumed) return false;
        const finalText = normalizeSpeechTranscript(transcript);
        if (!finalText) {
            failSpeech("No speech was recognized. Please try again.");
            return false;
        }
        speechFinalizationConsumed = true;
        if (source === "live") {
            speechUploadController?.abort();
            speechUploadController = null;
        }
        speechCommittedSpeech = finalText;
        speechCurrentInterimSpeech = "";
        renderLiveSpeechTranscript();
        resolveLiveFinalization(source === "live");
        cleanupSpeechLiveSocket();
        setSpeechNotice("");
        speechMode = null;
        if (speechAutoSendOnNaturalEnd) speechSendIntent = true;
        speechAutoSendOnNaturalEnd = false;
        setSpeechState("idle");
        document.dispatchEvent(new CustomEvent("veyro:speech-transcript", {
            detail: {
                transcript: finalText,
                composerText: speechInput?.value || finalText,
                operationId: speechOperationId,
                source,
            },
        }));
        if (!sendFinalizedSpeechOnce()) removeSpeechMessagePreview("stop-without-send");
        return true;
    }

    async function transcribeSpeechBlob(blob, operationId) {
        if (speechFinalizationConsumed || operationId !== speechOperationId) return;
        if (!blob || blob.size < MIN_RECORDED_AUDIO_BYTES) {
            traceSpeechLiveStatus(`upload=skipped bytes=${blob?.size || 0}`);
            failSpeech("The recording was too short. Listening can restart safely.", {
                errorCode: "recording_too_short",
                retryable: true,
            });
            return;
        }
        setSpeechState("processing");
        const uploadController = new AbortController();
        speechUploadController = uploadController;
        const formData = new FormData();
        formData.append("audio", blob, speechFilename(blob.type));
        traceSpeechLiveStatus(`upload=start bytes=${blob.size} mime=${blob.type || "unknown"}`);
        try {
            const response = await fetch("/api/speech/transcriptions", {
                method: "POST", body: formData, signal: uploadController.signal,
            });
            const data = await response.json().catch(function () { return {}; });
            traceSpeechLiveStatus(`upload=status_${response.status} code=${data.error_code || "none"}`);
            if (operationId !== speechOperationId || speechFinalizationConsumed) return;
            if (!response.ok) {
                const liveFinal = await (speechLiveFinalPromise || Promise.resolve(false));
                if (operationId !== speechOperationId || speechFinalizationConsumed) return;
                if (liveFinal && normalizeSpeechTranscript(speechCommittedSpeech)) {
                    finishSpeechWithTranscript(speechCommittedSpeech, { source: "live" });
                    return;
                }
                failSpeech(data.error || "Speech transcription failed. Please try again.", {
                    errorCode: data.error_code || "transcription_failed",
                    retryable: data.retryable !== false,
                    httpStatus: response.status,
                });
                return;
            }
            finishSpeechWithTranscript(data.transcript, { source: "batch" });
        } catch (error) {
            if (error?.name === "AbortError") {
                if (!speechFinalizationConsumed) {
                    speechMode = null;
                    setSpeechState("idle");
                }
                return;
            }
            const liveFinal = await (speechLiveFinalPromise || Promise.resolve(false));
            if (operationId !== speechOperationId || speechFinalizationConsumed) return;
            if (liveFinal && normalizeSpeechTranscript(speechCommittedSpeech)) {
                finishSpeechWithTranscript(speechCommittedSpeech, { source: "live" });
                return;
            }
            failSpeech("Multilingual speech transcription is temporarily unavailable.");
        } finally {
            if (speechUploadController === uploadController) speechUploadController = null;
        }
    }

    function int16PcmToBase64(samples) {
        const bytes = new Uint8Array(samples.buffer, samples.byteOffset, samples.byteLength);
        let binary = "";
        for (let index = 0; index < bytes.length; index += 1) binary += String.fromCharCode(bytes[index]);
        return window.btoa(binary);
    }

    function sendSpeechPcmChunk(samples) {
        const socket = speechLiveSocket;
        if (!socket || socket.readyState !== WebSocket.OPEN || !speechLiveReady || !samples.length) return;
        socket.send(JSON.stringify({
            realtimeInput: {
                audio: { data: int16PcmToBase64(samples), mimeType: "audio/pcm;rate=16000" },
            },
        }));
        speechLiveAudioChunkCount += 1;
        if (speechLiveAudioChunkCount === 1 || speechLiveAudioChunkCount % 20 === 0) {
            traceSpeechLiveStatus(`audioChunks=${speechLiveAudioChunkCount}`);
        }
    }

    function flushSpeechPcmChunks(includeRemainder = false) {
        while (speechPcmPending.length >= LIVE_PCM_CHUNK_FRAMES) {
            sendSpeechPcmChunk(Int16Array.from(speechPcmPending.splice(0, LIVE_PCM_CHUNK_FRAMES)));
        }
        if (includeRemainder && speechPcmPending.length) {
            sendSpeechPcmChunk(Int16Array.from(speechPcmPending));
            speechPcmPending = [];
        }
    }

    function downsampleSpeechPcm(input, sourceRate) {
        if (!input?.length || !sourceRate) return [];
        const ratio = sourceRate / LIVE_PCM_RATE;
        const outputLength = Math.max(1, Math.floor(input.length / ratio));
        const output = new Array(outputLength);
        for (let outputIndex = 0; outputIndex < outputLength; outputIndex += 1) {
            const start = Math.floor(outputIndex * ratio);
            const end = Math.max(start + 1, Math.min(input.length, Math.floor((outputIndex + 1) * ratio)));
            let sum = 0;
            for (let inputIndex = start; inputIndex < end; inputIndex += 1) sum += input[inputIndex];
            const sample = Math.max(-1, Math.min(1, sum / (end - start)));
            output[outputIndex] = sample < 0 ? Math.round(sample * 0x8000) : Math.round(sample * 0x7fff);
        }
        return output;
    }

    function startSpeechPcmCapture() {
        if (!speechAudioContext || !speechAudioSource || speechPcmProcessor || speechState !== "listening") return false;
        if (typeof speechAudioContext.createScriptProcessor !== "function") return false;
        try {
            speechPcmPending = [];
            speechPcmProcessor = speechAudioContext.createScriptProcessor(2048, 1, 1);
            speechPcmProcessor.onaudioprocess = function (event) {
                if (speechState !== "listening" || !speechLiveReady) return;
                const input = event.inputBuffer.getChannelData(0);
                speechPcmPending.push(...downsampleSpeechPcm(input, speechAudioContext.sampleRate));
                flushSpeechPcmChunks();
            };
            speechAudioSource.connect(speechPcmProcessor);
            speechPcmProcessor.connect(speechAudioContext.destination);
            if (speechAudioContext.state === "suspended") {
                const resuming = speechAudioContext.resume();
                if (resuming?.then) {
                    resuming.catch(function () {
                        markLiveSpeechUnavailable(
                            "Live text unavailable; final transcription will appear after recording.",
                            "audio_context_resume_failed",
                        );
                    });
                }
            }
            return true;
        } catch (_error) {
            stopSpeechPcmCapture();
            return false;
        }
    }

    function markLiveSpeechUnavailable(
        message = "Live text unavailable; final transcription will appear after recording.",
        reason = "live_unavailable",
    ) {
        if (speechLiveFailed) return;
        speechLiveFailed = true;
        speechLiveFailureReason = reason;
        traceSpeechLiveStatus(`fallback=${reason}`);
        resolveLiveFinalization(false);
        stopSpeechPcmCapture();
        if (speechState === "listening") setSpeechNotice(message);
    }

    function handleLiveSpeechMessage(event, operationId) {
        if (operationId !== speechOperationId || speechLiveSocket !== event.currentTarget) return;
        let message;
        try { message = JSON.parse(event.data); } catch (_error) { return; }
        if (message.setupComplete) {
            speechLiveReady = true;
            traceSpeechLiveStatus("setup=ok");
            if (!startSpeechPcmCapture()) {
                markLiveSpeechUnavailable(undefined, "audio_capture_unavailable");
            }
            return;
        }
        const content = message.serverContent;
        if (!content) return;
        const interim = content.interimInputTranscription?.text;
        if (typeof interim === "string") traceSpeechLiveEvent("interim", interim);
        if (!speechLiveFinalizing && typeof interim === "string") replaceLiveInterimSpeech(interim);
        const finalText = content.inputTranscription?.text;
        if (typeof finalText === "string") traceSpeechLiveEvent("final", finalText);
        if (typeof finalText === "string") commitLiveFinalSpeech(finalText);
        if (speechLiveFinalizing && typeof finalText === "string") resolveLiveFinalization(true);
        if (speechLiveFinalizing && (content.turnComplete || content.generationComplete)) resolveLiveFinalization(true);
    }

    async function startGeminiLiveTranscription(capabilities, operationId) {
        if (capabilities?.live_available !== true || capabilities?.live_interim !== true) {
            markLiveSpeechUnavailable(undefined, "capability_unavailable");
            return false;
        }
        const tokenController = new AbortController();
        speechLiveTokenController = tokenController;
        try {
            const response = await fetch("/api/speech/live-token", {
                method: "POST", headers: { Accept: "application/json" }, signal: tokenController.signal,
            });
            const data = await response.json().catch(function () { return {}; });
            if (operationId !== speechOperationId || speechState !== "listening") return false;
            if (!response.ok || !data.token || !data.websocket_url || !data.model) {
                markLiveSpeechUnavailable(undefined, `token_response_${response.status || "invalid"}`);
                return false;
            }
            const separator = data.websocket_url.includes("?") ? "&" : "?";
            const socket = new WebSocket(`${data.websocket_url}${separator}access_token=${encodeURIComponent(data.token)}`);
            speechLiveSocket = socket;
            socket.addEventListener("open", function () {
                if (operationId !== speechOperationId || speechState !== "listening" || speechLiveSocket !== socket) {
                    socket.close();
                    return;
                }
                traceSpeechLiveStatus("socket=open");
                socket.send(JSON.stringify({
                    setup: {
                        model: `models/${String(data.model).replace(/^models\//u, "")}`,
                        generationConfig: { responseModalities: ["TEXT"] },
                        inputAudioTranscription: {
                            languageCodes: [],
                            customVocabulary: LIVE_TECHNICAL_VOCABULARY,
                        },
                    },
                }));
            });
            socket.addEventListener("message", function (event) { handleLiveSpeechMessage(event, operationId); });
            socket.addEventListener("error", function () {
                if (operationId === speechOperationId && speechLiveSocket === socket) {
                    markLiveSpeechUnavailable(undefined, "live_socket_error");
                }
            });
            socket.addEventListener("close", function (event) {
                if (speechLiveSocket !== socket) return;
                traceSpeechLiveStatus(`socket=close code=${event.code}`);
                speechLiveSocket = null;
                speechLiveReady = false;
                if (speechLiveFinalizing) resolveLiveFinalization(event.code === 1000);
                else if (speechState === "listening") {
                    markLiveSpeechUnavailable(undefined, `live_socket_closed_${event.code}`);
                }
            });
            return true;
        } catch (error) {
            if (error?.name !== "AbortError" && operationId === speechOperationId) {
                markLiveSpeechUnavailable(undefined, "token_fetch_failed");
            }
            return false;
        } finally {
            if (speechLiveTokenController === tokenController) speechLiveTokenController = null;
        }
    }

    function finishGeminiLiveInput() {
        speechLiveFinalizing = true;
        if (speechLiveFailed || !speechLiveSocket || !speechLiveReady) return Promise.resolve(false);
        stopSpeechPcmCapture({ flush: true });
        traceSpeechLiveStatus(`audioChunks=${speechLiveAudioChunkCount}`);
        speechLiveFinalPromise = new Promise(function (resolve) {
            speechLiveFinalResolve = resolve;
            speechLiveFinalTimer = window.setTimeout(function () {
                resolveLiveFinalization(true);
            }, LIVE_FINALIZATION_TIMEOUT_MS);
        });
        try {
            speechLiveSocket.send(JSON.stringify({ realtimeInput: { audioStreamEnd: true } }));
            if (
                speechPreferCommittedLive
                && normalizeSpeechTranscript(speechCommittedSpeech)
                && !normalizeSpeechTranscript(speechCurrentInterimSpeech)
            ) {
                resolveLiveFinalization(true);
            }
        } catch (_error) {
            resolveLiveFinalization(false);
        }
        return speechLiveFinalPromise;
    }

    async function finalizeBackendRecording(blob, operationId) {
        if (operationId !== speechOperationId || speechFinalizationConsumed) return;
        if (!speechLiveFailed) {
            speechLiveFailureReason = "batch_fallback_started_in_parallel";
            traceSpeechLiveStatus(`fallback=${speechLiveFailureReason}`);
        }
        await transcribeSpeechBlob(blob, operationId);
    }

    async function startBackendSpeechRecording(operationId, capabilities) {
        if (speechPermissionDenied) {
            failSpeech("Microphone permission was denied. Enable it in browser settings to retry.");
            return;
        }
        let acquiredStream = null;
        try {
            stopSpeechLevelMonitor();
            acquiredStream = usableRetainedSpeechStream() || await navigator.mediaDevices.getUserMedia({
                audio: {
                    channelCount: 1,
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true,
                },
            });
            if (operationId !== speechOperationId) {
                acquiredStream.getTracks().forEach(function (track) { track.stop(); });
                return;
            }
            speechStream = acquiredStream;
            const mimeType = preferredSpeechMimeType();
            const recorder = mimeType ? new MediaRecorder(acquiredStream, { mimeType }) : new MediaRecorder(acquiredStream);
            const recorderChunks = [];
            let discardRecording = false;
            speechRecorder = recorder;
            speechRecorderPauseRequested = false;
            speechMode = "backend";
            speechRecorderStartedAt = 0;
            speechRecorderStopRequestedAt = 0;
            speechRecorderFinalDataAt = 0;
            speechRecorderDataEvents = 0;
            speechRecorderEncodedBytes = 0;
            startSpeechAnalyser(acquiredStream);
            recorder.addEventListener("dataavailable", function (event) {
                speechRecorderDataEvents += 1;
                speechRecorderFinalDataAt = performance.now();
                if (event.data?.size) {
                    recorderChunks.push(event.data);
                    speechRecorderEncodedBytes += event.data.size;
                }
                traceSpeechLiveStatus(`recorder=data bytes=${event.data?.size || 0} total=${speechRecorderEncodedBytes}`);
            });
            recorder.addEventListener("error", function () {
                if (operationId !== speechOperationId) return;
                discardRecording = true;
                failSpeech("The microphone recording stopped unexpectedly.");
            });
            ["pause", "resume"].forEach(function (eventName) {
                recorder.addEventListener(eventName, function () {
                    if (operationId !== speechOperationId || speechRecorder !== recorder) return;
                    try {
                        if (speechRecorderPauseRequested && recorder.state === "recording") {
                            recorder.pause();
                        } else if (!speechRecorderPauseRequested && recorder.state === "paused") {
                            recorder.resume();
                        }
                    } catch (_error) {
                        failSpeech("Speech recording could not change pause state.");
                    }
                });
            });
            recorder.addEventListener("stop", function () {
                const recorderMime = recorder.mimeType || mimeType || "audio/webm";
                const blob = new Blob(recorderChunks, { type: recorderMime });
                const captureMs = speechRecorderStartedAt
                    ? Math.round(performance.now() - speechRecorderStartedAt)
                    : 0;
                if (speechRecorder === recorder) speechRecorder = null;
                const retainStream = speechRetainMicrophone && operationId === speechOperationId && !discardRecording;
                if (speechStream === acquiredStream && !retainStream) speechStream = null;
                clearSpeechStopTimer();
                if (retainStream) monitorSpeechLevels();
                else acquiredStream.getTracks().forEach(function (track) { track.stop(); });
                if (discardRecording || operationId !== speechOperationId) return;
                if (speechFinalizationConsumed) {
                    traceSpeechLiveStatus("recorder=cleanup_after_live_final");
                    return;
                }
                traceSpeechLiveStatus(
                    `recorder=stopped captureMs=${captureMs} events=${speechRecorderDataEvents} bytes=${blob.size} mime=${recorderMime}`,
                );
                if (captureMs < MIN_RECORDED_AUDIO_MS || blob.size < MIN_RECORDED_AUDIO_BYTES) {
                    failSpeech("The recording was too short. Listening can restart safely.", {
                        errorCode: "recording_too_short",
                        retryable: true,
                    });
                    return;
                }
                void finalizeBackendRecording(blob, operationId);
            });
            acquiredStream.getTracks().forEach(function (track) {
                track.addEventListener("ended", function () {
                    if (operationId === speechOperationId && speechState === "listening") stopSpeechToText();
                }, { once: true });
            });
            recorder.start(MEDIA_RECORDER_TIMESLICE_MS);
            speechRecorderStartedAt = performance.now();
            traceSpeechLiveStatus("mic=start");
            setSpeechNotice("");
            setSpeechState("listening");
            void startGeminiLiveTranscription(capabilities, operationId);
            speechStopTimer = window.setTimeout(stopSpeechToText, MAX_SPEECH_RECORDING_MS);
        } catch (error) {
            if (acquiredStream && speechStream !== acquiredStream) {
                acquiredStream.getTracks().forEach(function (track) { track.stop(); });
            }
            if (operationId !== speechOperationId) return;
            failSpeech(speechErrorMessage(error));
        }
    }

    function orderedFinalSpeechTranscript() {
        return Array.from(speechFinalSegments.entries())
            .sort(function (left, right) { return left[0] - right[0]; })
            .map(function (entry) { return entry[1]; })
            .filter(Boolean)
            .join(" ");
    }

    function renderBrowserSpeechTranscript(interim = "") {
        speechCommittedSpeech = joinSpeechTranscript(
            browserPriorCommittedSpeech,
            orderedFinalSpeechTranscript(),
        );
        speechCurrentInterimSpeech = normalizeSpeechTranscript(interim);
        renderLiveSpeechTranscript();
    }

    function startBrowserSpeechFallback(reason, { resume = false } = {}) {
        if (!BrowserSpeechRecognition) {
            failSpeech("Multilingual speech-to-text is not supported in this browser.");
            return;
        }
        const recognition = new BrowserSpeechRecognition();
        browserRecognition = recognition;
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.maxAlternatives = 1;
        // No forced language: browser fallback quality varies for code-switching.
        speechMode = "browser-fallback";
        browserRecognitionFailed = false;
        browserStopRequested = false;
        browserPauseRequested = false;
        recognition.onstart = function () {
            if (browserRecognition !== recognition) return;
            traceSpeechLiveStatus("mic=start");
            setSpeechFeedbackMode("generic");
            if (!resume) {
                setSpeechNotice(reason || "Using browser speech recognition; mixed-language accuracy may vary.");
            }
            setSpeechState("listening");
        };
        recognition.onresult = function (event) {
            if (browserRecognition !== recognition) return;
            let interim = "";
            for (let index = event.resultIndex; index < event.results.length; index += 1) {
                const result = event.results[index];
                const transcript = normalizeSpeechTranscript(result?.[0]?.transcript);
                if (!transcript) continue;
                if (result.isFinal) speechFinalSegments.set(index, transcript);
                else interim = joinSpeechTranscript(interim, transcript);
            }
            renderBrowserSpeechTranscript(interim);
        };
        recognition.onerror = function (event) {
            if (browserRecognition !== recognition) return;
            const code = String(event?.error || "");
            if (browserPauseRequested && (code === "aborted" || code === "no-speech")) return;
            if (browserStopRequested && code === "aborted") return;
            browserRecognitionFailed = true;
            const message = code === "not-allowed" || code === "service-not-allowed"
                ? "Microphone permission was denied."
                : code === "no-speech"
                    ? "No speech was recognized. Please try again."
                    : "Browser speech recognition failed. Please try again.";
            if (code === "not-allowed" || code === "service-not-allowed") speechPermissionDenied = true;
            failSpeech(message);
        };
        recognition.onend = function () {
            if (browserRecognition !== recognition) return;
            const failed = browserRecognitionFailed;
            browserRecognition = null;
            clearSpeechStopTimer();
            if (failed) return;
            if (browserPauseRequested && speechState === "paused") {
                browserPriorCommittedSpeech = joinSpeechTranscript(
                    browserPriorCommittedSpeech,
                    orderedFinalSpeechTranscript(),
                );
                speechFinalSegments.clear();
                speechCommittedSpeech = browserPriorCommittedSpeech;
                speechCurrentInterimSpeech = "";
                renderLiveSpeechTranscript();
                browserPauseRequested = false;
                browserStopRequested = false;
                if (browserResumePending) {
                    browserResumePending = false;
                    startBrowserSpeechFallback("", { resume: true });
                }
                return;
            }
            speechMode = null;
            const finalText = joinSpeechTranscript(
                browserPriorCommittedSpeech,
                orderedFinalSpeechTranscript(),
            );
            if (!finalText) {
                failSpeech("No speech was recognized. Please try again.");
                return;
            }
            finishSpeechWithTranscript(finalText, { source: "browser" });
        };
        try {
            recognition.start();
            speechStopTimer = window.setTimeout(stopSpeechToText, MAX_SPEECH_RECORDING_MS);
        } catch (_error) {
            if (browserRecognition === recognition) browserRecognition = null;
            failSpeech("Browser speech recognition could not start.");
        }
    }

    async function startSpeechToText(options = {}) {
        if (!speechInput || !speechMicButton || !["idle", "error"].includes(speechState)) return false;
        if (speechPermissionDenied) {
            failSpeech("Microphone permission was denied. Enable it in browser settings to retry.");
            return false;
        }
        const operationId = ++speechOperationId;
        speechRetainMicrophone = options?.retainMicrophone === true;
        speechMicrophoneMuted = false;
        resetSpeechTranscriptSession();
        speechAutoSendOnNaturalEnd = options?.autoSendOnNaturalEnd === true;
        speechLiveFailed = false;
        speechLiveFinalizing = false;
        speechLiveAudioChunkCount = 0;
        speechLiveFailureReason = "";
        browserPauseRequested = false;
        browserResumePending = false;
        speechLastMicFunction = "pause";
        speechRecorderPauseRequested = false;
        setSpeechState("processing");
        prepareSpeechAudioContext();
        const capabilities = await fetchSpeechCapabilities();
        if (operationId !== speechOperationId) return false;
        const canRecord = Boolean(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);
        if (capabilities?.available === true && canRecord) {
            await startBackendSpeechRecording(operationId, capabilities);
            return true;
        }
        const reason = capabilities?.available === false
            ? "Multilingual backend transcription is not configured; browser fallback accuracy may vary."
            : "Using browser speech recognition; mixed-language accuracy may vary.";
        cleanupSpeechAnalyser();
        startBrowserSpeechFallback(reason);
        return Boolean(BrowserSpeechRecognition);
    }

    function pauseSpeechToText() {
        if (speechState !== "listening") return false;
        clearSpeechStopTimer();
        if (speechMode === "backend" && speechRecorder?.state !== "inactive") {
            stopSpeechPcmCapture({ flush: true });
            try {
                speechRecorderPauseRequested = true;
                if (speechRecorder.state === "recording" && typeof speechRecorder.pause === "function") {
                    speechRecorder.pause();
                }
                speechStream?.getAudioTracks?.().forEach(function (track) { track.enabled = false; });
            } catch (_error) {
                failSpeech("Speech recording could not be paused.");
                return false;
            }
            setSpeechNotice("Recording paused.");
            setSpeechState("paused");
            return true;
        }
        if (speechMode === "browser-fallback" && browserRecognition) {
            browserPauseRequested = true;
            browserResumePending = false;
            browserStopRequested = true;
            setSpeechNotice("Recording paused.");
            setSpeechState("paused");
            try {
                browserRecognition.stop();
            } catch (_error) {
                browserRecognition.abort();
            }
            return true;
        }
        failSpeech("Speech recording could not be paused.");
        return false;
    }

    function resumeSpeechToText() {
        if (speechState !== "paused") return false;
        if (speechMode === "backend" && speechRecorder?.state !== "inactive" && speechStream) {
            try {
                setSpeechNotice("");
                speechRecorderPauseRequested = false;
                speechStream.getAudioTracks?.().forEach(function (track) { track.enabled = true; });
                if (speechRecorder.state === "paused" && typeof speechRecorder.resume === "function") {
                    speechRecorder.resume();
                }
                setSpeechState("listening");
                startSpeechAnalyser(speechStream);
                if (speechLiveReady) startSpeechPcmCapture();
            } catch (_error) {
                failSpeech("Speech recording could not resume.");
                return false;
            }
            speechStopTimer = window.setTimeout(stopSpeechToText, MAX_SPEECH_RECORDING_MS);
            return true;
        }
        if (speechMode === "browser-fallback") {
            setSpeechNotice("");
            if (browserRecognition) {
                browserResumePending = true;
                return true;
            }
            startBrowserSpeechFallback("", { resume: true });
            return true;
        }
        failSpeech("Speech recording could not resume.");
        return false;
    }

    function stopSpeechToText() {
        if (!["listening", "paused"].includes(speechState)) return false;
        clearSpeechStopTimer();
        if (speechMode === "backend" && speechRecorder?.state !== "inactive") {
            const recorder = speechRecorder;
            const operationId = speechOperationId;
            speechRecorderPauseRequested = false;
            speechLiveFinalPromise = finishGeminiLiveInput();
            void speechLiveFinalPromise.then(function (hasFinal) {
                if (
                    operationId === speechOperationId
                    && !speechFinalizationConsumed
                    && hasFinal
                    && normalizeSpeechTranscript(speechCommittedSpeech)
                    && !normalizeSpeechTranscript(speechCurrentInterimSpeech)
                ) {
                    finishSpeechWithTranscript(speechCommittedSpeech, { source: "live" });
                }
            });
            setSpeechState("finalizing");
            speechRecorderStopRequestedAt = performance.now();
            traceSpeechLiveStatus(`recorder=stop_requested bytes=${speechRecorderEncodedBytes}`);
            try {
                if (recorder.state === "recording" && typeof recorder.requestData === "function") {
                    recorder.requestData();
                }
            } catch (_error) { /* stop still produces the final dataavailable event */ }
            window.setTimeout(function () {
                if (operationId !== speechOperationId || speechRecorder !== recorder) return;
                try {
                    if (recorder.state !== "inactive") recorder.stop();
                } catch (_error) {
                    failSpeech("The microphone recording could not be finalized.", {
                        errorCode: "recording_finalize_failed",
                        retryable: true,
                    });
                }
            }, 0);
            return true;
        }
        if (speechMode === "browser-fallback") {
            const recognitionAlreadyStopping = browserStopRequested;
            browserPauseRequested = false;
            browserResumePending = false;
            browserStopRequested = true;
            setSpeechState("finalizing");
            if (browserRecognition) {
                if (!recognitionAlreadyStopping) {
                    try { browserRecognition.stop(); } catch (_error) { /* pause already requested stop */ }
                }
                return true;
            }
            const finalText = joinSpeechTranscript(
                browserPriorCommittedSpeech,
                orderedFinalSpeechTranscript(),
            );
            if (!finalText) {
                failSpeech("No speech was recognized. Please try again.");
                return false;
            }
            finishSpeechWithTranscript(finalText, { source: "browser" });
            return true;
        }
        failSpeech("Speech-to-text stopped unexpectedly.");
        return false;
    }

    function finishAndSendSpeech(options = {}) {
        if (!["listening", "paused"].includes(speechState) || speechSendIntent) return false;
        speechSendIntent = true;
        speechPreferCommittedLive = options?.preferCommittedLive === true;
        document.dispatchEvent(new CustomEvent("veyro:speech-statechange", {
            detail: { state: speechState, sendIntent: true },
        }));
        return stopSpeechToText();
    }

    function toggleSpeechToText() {
        if (speechState === "listening") return pauseSpeechToText();
        if (speechState === "paused") return resumeSpeechToText();
        return startSpeechToText();
    }

    function cancelSpeechToText() {
        if (speechState === "cancelling") return false;
        setSpeechState("cancelling");
        clearSpeechStopTimer();
        speechOperationId += 1;
        speechSendIntent = false;
        speechSendConsumed = false;
        speechAutoSendOnNaturalEnd = false;
        speechFinalizationConsumed = false;
        speechPreferCommittedLive = false;
        speechRetainMicrophone = false;
        speechLevelMonitoring = false;
        speechMicrophoneMuted = false;
        browserPauseRequested = false;
        browserResumePending = false;
        speechRecorderPauseRequested = false;
        speechUploadController?.abort();
        speechUploadController = null;
        speechLiveTokenController?.abort();
        resolveLiveFinalization(false);
        cleanupSpeechLiveSocket();
        const recorder = speechRecorder;
        const recognition = browserRecognition;
        browserRecognition = null;
        speechRecorder = null;
        if (recorder?.state && recorder.state !== "inactive") recorder.stop();
        if (recognition) recognition.abort();
        releaseSpeechStream();
        speechMode = null;
        clearSpeechComposer();
        removeSpeechMessagePreview("cancel");
        setSpeechNotice("");
        setSpeechState("idle");
        return true;
    }

    speechMicButton?.addEventListener("click", function () { void toggleSpeechToText(); });
    speechVisionButton?.addEventListener("click", function (event) {
        const cancellable = ["listening", "paused"].includes(speechState)
            || (speechState === "processing" && !speechSendIntent);
        if (!cancellable) return;
        event.preventDefault();
        event.stopImmediatePropagation();
        cancelSpeechToText();
    }, true);
    document.addEventListener("veyro:composer-modechange", renderSpeechControls);
    if (typeof window.ResizeObserver === "function" && speechInput && speechInputBox) {
        const speechFeedbackResizeObserver = new window.ResizeObserver(function () {
            if (["listening", "finalizing", "processing"].includes(speechState)) syncSpeechFeedbackBounds();
        });
        speechFeedbackResizeObserver.observe(speechInput);
        speechFeedbackResizeObserver.observe(speechInputBox);
    }
    speechReducedMotion?.addEventListener?.("change", function () {
        if (speechState !== "listening" || !speechStream) return;
        const reconnectLive = speechLiveReady;
        startSpeechAnalyser(speechStream);
        if (reconnectLive) startSpeechPcmCapture();
    });
    window.addEventListener("pagehide", cancelSpeechToText);
    setSpeechState("idle");

    window.VeyroSpeechToText = Object.freeze({
        prepare: prepareSpeechToText,
        start: startSpeechToText,
        stop: stopSpeechToText,
        toggle: toggleSpeechToText,
        finishAndSend: finishAndSendSpeech,
        pause: pauseSpeechToText,
        resume: resumeSpeechToText,
        cancel: cancelSpeechToText,
        monitorLevels: monitorSpeechLevels,
        stopMonitoring: stopSpeechLevelMonitor,
        setMuted: setSpeechMicrophoneMuted,
        isMuted: function () { return speechMicrophoneMuted; },
        hasRetainedMicrophone: function () { return Boolean(usableRetainedSpeechStream()); },
        state: function () { return speechState; },
        hasSendIntent: function () { return speechSendIntent; },
        capabilities: fetchSpeechCapabilities,
        joinTranscript: joinSpeechTranscript,
        diagnostics: speechDiagnosticSnapshot,
    });
}());
