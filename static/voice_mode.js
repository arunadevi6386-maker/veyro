/* Veyro Voice Mode: continuous STT turns + browser-native chunked WAV playback. */
(function () {
    "use strict";

    const overlay = document.getElementById("voiceModeOverlay");
    const panel = document.getElementById("voiceModePanel");
    const dragHandle = document.getElementById("voiceModeDragHandle");
    const minimizeButton = document.getElementById("voiceModeMinimize");
    const closeButton = document.getElementById("voiceModeClose");
    const recordButton = document.getElementById("voiceModeRecord");
    const actionLabel = document.getElementById("voiceModeActionLabel");
    const status = document.getElementById("voiceModeStatus");
    const speakerStatus = document.getElementById("voiceModeSpeakerStatus");
    const transcriptText = document.getElementById("voiceModeTranscriptText");
    const muteButton = document.getElementById("voiceModeMute");
    const pauseButton = document.getElementById("voiceModePause");
    const resumeButton = document.getElementById("voiceModeResume");
    const stopButton = document.getElementById("voiceModeStop");
    const retryButton = document.getElementById("voiceModeRetry");
    const legacyAudio = document.getElementById("voiceModeAudio");
    const composer = document.getElementById("message");
    const miniController = document.getElementById("voiceModeMini");
    const miniExpand = document.getElementById("voiceModeMiniExpand");
    const miniState = document.getElementById("voiceModeMiniState");
    const miniPlayback = document.getElementById("voiceModeMiniPlayback");
    const miniClose = document.getElementById("voiceModeMiniClose");
    const voiceOrb = document.getElementById("voiceModeOrb");

    if (!overlay || !panel || !recordButton) return;

    const STATE = Object.freeze({
        CLOSED: "closed",
        READY: "ready",
        LISTENING: "listening",
        PROCESSING_SPEECH: "processing_speech",
        TRANSCRIPT_READY: "transcript_ready",
        AI_THINKING: "ai_thinking",
        TTS_LOADING: "tts_loading",
        SPEAKING: "speaking",
        SPEAKING_PAUSED: "speaking_paused",
        SPEAKING_STOPPED: "speaking_stopped",
        ERROR: "error",
    });
    const VOICE_ORB_STATE_MAP = Object.freeze({
        idle: "idle",
        connecting: "idle",
        listening: "listening",
        user_speaking: "listening",
        processing: "thinking",
        ai_speaking: "speaking",
        interrupting: "listening",
        reconnecting: "thinking",
        error: "error",
        closed: "idle",
    });
    const PRESENTATION = Object.freeze({
        EXPANDED: "expanded",
        MINIMIZED: "minimized",
        CLOSED: "closed",
    });
    const VAD = Object.freeze({
        LEVEL_EVENT_MIN_MS: 45,
        SPEECH_CONFIRM_MS: 160,
        MIN_SPEECH_MS: 320,
        CONFIDENT_MIN_SPEECH_MS: 450,
        TRANSCRIPT_STABLE_MS: 220,
        CONFIDENT_SILENCE_MS: 350,
        NORMAL_SILENCE_MS: 600,
        UNCERTAIN_SILENCE_MS: 1000,
        NOISY_SILENCE_MS: 1250,
        MAX_TURN_MS: 75_000,
        MIN_THRESHOLD: 0.025,
        NOISE_MULTIPLIER: 1.8,
        NOISE_MARGIN: 0.004,
        NOISY_FLOOR: 0.028,
        MIN_SIGNAL_TO_NOISE: 2.4,
    });
    const AUTO_RELISTEN_DELAY_MS = 220;
    const THINKING_ACK_DELAY_MS = 1800;
    // Neural quality takes priority over an instant robotic fallback. Gemini
    // has an 8 s bounded server deadline; this outer boundary leaves room for
    // response transit and decoding without waiting indefinitely.
    const FIRST_TTS_CLOUD_DEADLINE_MS = 10000;
    const CLOUD_AUDIO_START_LEAD_SECONDS = 0.025;
    const CLOUD_AUDIO_SILENCE_THRESHOLD = 0.0025;
    const CLOUD_AUDIO_EDGE_PRESERVE_SECONDS = 0.025;
    const SPEAKING_STYLE = Object.freeze({
        contract: "veyro.speaking-style.v1",
        pace_hint: "conversational",
        expressiveness_hint: "adaptive",
        language_hint: "auto",
        humming: false,
    });
    const BARGE_IN = Object.freeze({
        LEVEL_EVENT_MIN_MS: 45,
        THINKING_CONFIRM_MS: 180,
        SPEAKING_CONFIRM_MS: 220,
        SPEAKING_ATTACK_GUARD_MS: 140,
        THINKING_MIN_THRESHOLD: 0.032,
        SPEAKING_MIN_THRESHOLD: 0.060,
        THINKING_NOISE_MULTIPLIER: 2.2,
        SPEAKING_NOISE_MULTIPLIER: 3.2,
    });
    const SPEECH_PLACEHOLDER = "Your final transcript will appear here.";
    const voiceDebug = new URLSearchParams(window.location.search).get("voice_debug") === "1";
    const AUDIO_OWNERS = window.VeyroVoiceSession?.audioOwners || Object.freeze({
        REALTIME_REMOTE_AUDIO: "REALTIME_REMOTE_AUDIO",
        CLOUD_TTS: "CLOUD_TTS",
        BROWSER_SPEECH: "BROWSER_SPEECH",
    });
    const stateCopy = Object.freeze({
        [STATE.READY]: ["Veyro", "Ready when you are"],
        [STATE.LISTENING]: ["Listening…", "Speak now"],
        [STATE.PROCESSING_SPEECH]: ["Thinking…", "Just a moment"],
        [STATE.TRANSCRIPT_READY]: ["Thinking…", "Just a moment"],
        [STATE.AI_THINKING]: ["Thinking…", "Just a moment"],
        [STATE.TTS_LOADING]: ["Thinking…", "Just a moment"],
        [STATE.SPEAKING]: ["Veyro is speaking", "Tap to interrupt"],
        [STATE.SPEAKING_PAUSED]: ["Playback paused", "Tap Play to continue."],
        [STATE.SPEAKING_STOPPED]: ["Playback stopped", "Returning to listening…"],
        [STATE.ERROR]: ["Voice Mode needs attention", "Something went wrong. You can retry."],
    });

    let currentState = STATE.CLOSED;
    let presentationState = PRESENTATION.CLOSED;
    let operationId = 0;
    let ownsSpeechSession = false;
    let activeAskRequestId = null;
    let awaitingAskMessage = "";
    let lastAssistantText = "";
    let retryMode = "listen";
    let retryStartChunk = 0;
    let savedComposerValue = "";
    let voiceTurnSubmitted = false;
    let focusReturnTarget = null;
    let relistenTimer = null;
    let vadMaxTimer = null;
    let vadSession = null;

    let ttsControllers = new Map();
    let playbackOperationId = null;
    let speechChunkCount = 0;
    let currentSpeechChunk = 0;
    let speechChunkUrls = new Map();
    let speechChunkFetches = new Map();
    let speechChunkFailures = new Map();
    let speechChunkEngines = new Map();
    let speechChunkBuffers = new Map();
    let playbackStarted = false;
    let activePlaybackEngine = null;
    let browserUtterance = null;
    let browserSpeechStartTimer = null;
    let thinkingAckTimer = null;
    let thinkingAckUtterance = null;
    let diagnostics = {};
    let lastInterruptionLatencyMs = null;
    let audibleEngineChunkKeys = new Set();
    let engineDiagnostics = {};
    let realtimeSpeechModel = null;
    let realtimeSpeechVoice = null;
    let activeVoiceProfile = "female";
    let activeSpeechEngine = null;
    let dragSession = null;
    let streamQueueActive = false;
    let streamAiFinal = false;
    let streamSegments = new Map();
    let streamSeenSequences = new Set();
    let streamSegmentUrls = new Map();
    let streamSegmentFetches = new Map();
    let streamSegmentFailures = new Map();
    let streamSegmentEngines = new Map();
    let streamSegmentBuffers = new Map();
    let streamNextPlaybackSequence = 0;
    let streamPlayingSequence = null;
    let streamRetrySequence = null;
    let streamQueueErrored = false;
    let streamTtsRequestedSequences = new Set();
    let streamPlayedSequences = new Set();
    let streamFinalReceived = false;
    let streamFinalReply = "";
    let finalFallbackStarted = false;
    let streamBrowserFallbackActive = false;
    let cloudAudioContext = null;
    let cloudAudioAnalyser = null;
    let cloudAudioMonitorFrame = null;
    let cloudAudioSources = new Map();
    let cloudAudioStartTimers = new Map();
    let cloudAudioScheduledUntil = 0;
    let cloudAudioGeneration = 0;
    let cloudAudioPausePromise = null;
    let bargeInSession = null;
    let voiceMuted = false;
    const sessionController = window.VeyroVoiceSession?.create?.() || null;
    let currentVoiceOrbVisual = voiceOrb?.dataset.voiceState || "idle";
    let voiceOrbRenderer = null;

    function ensureVoiceOrb() {
        if (voiceOrbRenderer || !voiceOrb || !window.VeyroVoiceOrb?.create) return voiceOrbRenderer;
        voiceOrbRenderer = window.VeyroVoiceOrb.create(voiceOrb, {
            state: currentVoiceOrbVisual,
            active: false,
            textureUrl: "/static/voice/orb/idle.png?v=orb-liquid-v1",
        });
        voiceOrb.setAttribute("aria-label", `Veyro Voice orb: ${currentVoiceOrbVisual}`);
        return voiceOrbRenderer;
    }

    function normalizeOrbLevel(rms) {
        return Math.min(1, Math.max(0, Number(rms) * 7.5));
    }

    function syncVoiceOrbSupplementalStatus(sessionState) {
        if (!panel) return;
        const sessionStates = window.VeyroVoiceSession?.states || {};
        const showStatus = voiceMuted
            || [sessionStates.CONNECTING, sessionStates.RECONNECTING, sessionStates.ERROR].includes(sessionState)
            || [STATE.SPEAKING_PAUSED, STATE.SPEAKING_STOPPED, STATE.ERROR].includes(currentState);
        panel.dataset.voiceOrbExternalStatus = String(showStatus);
    }

    function setVoiceOrbState(sessionState) {
        if (!voiceOrb) return false;
        const nextVisual = VOICE_ORB_STATE_MAP[sessionState]
            || "idle";
        syncVoiceOrbSupplementalStatus(sessionState);
        if (nextVisual === currentVoiceOrbVisual) return false;

        currentVoiceOrbVisual = nextVisual;
        voiceOrb.dataset.voiceState = nextVisual;
        voiceOrb.setAttribute("aria-label", `Veyro Voice orb: ${nextVisual}`);
        voiceOrbRenderer?.setState(nextVisual);
        return true;
    }

    document.addEventListener("veyro:voice-session-statechange", function (event) {
        const detail = event.detail || {};
        const snapshot = sessionController?.snapshot?.();
        if (snapshot?.sessionId && detail.sessionId && detail.sessionId !== snapshot.sessionId) return;
        if (detail.state === window.VeyroVoiceSession?.states?.CONNECTING) {
            actionLabel.textContent = "Connecting…";
            status.textContent = "";
        } else if (detail.state === window.VeyroVoiceSession?.states?.RECONNECTING) {
            actionLabel.textContent = "Reconnecting…";
            status.textContent = "";
        }
        setVoiceOrbState(detail.state);
    });
    setVoiceOrbState(sessionController?.snapshot?.().state || "idle");

    function isOpen() {
        return presentationState !== PRESENTATION.CLOSED;
    }

    function isExpanded() {
        return presentationState === PRESENTATION.EXPANDED;
    }

    function voiceProfile() {
        return window.VeyroPreferences?.get?.("voice_profile") === "male" ? "male" : "female";
    }

    function voiceFallbackMode() {
        return window.VeyroPreferences?.get?.("voice_fallback_mode") === "text_only"
            ? "text_only" : "browser";
    }

    function debugVoice(event, detail = {}) {
        if (voiceDebug) console.debug(`[VeyroVoice] ${event}`, detail);
    }

    function voiceTrace(event, detail = {}) {
        const observation = ["playing", "playback-ended"].includes(event) ? "proxy"
            : event === "audio-warmup" ? "estimated" : "actual";
        window.VeyroVoiceSession?.diagnostics?.event?.({
            name: event,
            pipeline: "fallback",
            observation,
            atMs: performance.now(),
            valueMs: Number(detail.latencyMs),
            reason: detail.reason || detail.code || detail.type || null,
        });
        if (voiceDebug) console.debug(`[VOICE] ${event}`, detail);
    }

    function publishEngineDiagnostics() {
        const detail = engineDiagnosticSnapshot();
        document.dispatchEvent(new CustomEvent("veyro:voice-engine-diagnostics", { detail }));
        if (voiceDebug) console.debug("[VOICE ENGINE]", detail);
        return detail;
    }

    function resetEngineDiagnostics() {
        audibleEngineChunkKeys = new Set();
        engineDiagnostics = {
            activeEngine: "none",
            model: null,
            provider: null,
            voiceProfile: voiceProfile(),
            providerVoice: null,
            browserVoice: null,
            fallbackMode: voiceFallbackMode(),
            fallbackReason: null,
            errorCategory: null,
            timeToFirstAudioMs: null,
            audioChunkCount: 0,
            providerSwitchOccurred: false,
            audibleEngineHistory: [],
            providerStyleApplied: false,
            language: null,
            status: "idle",
        };
        publishEngineDiagnostics();
    }

    function engineDiagnosticSnapshot() {
        return {
            activeEngine: String(engineDiagnostics.activeEngine || "none"),
            model: engineDiagnostics.model ? String(engineDiagnostics.model).slice(0, 96) : null,
            provider: engineDiagnostics.provider ? String(engineDiagnostics.provider).slice(0, 48) : null,
            voiceProfile: engineDiagnostics.voiceProfile === "male" ? "male" : "female",
            providerVoice: engineDiagnostics.providerVoice ? String(engineDiagnostics.providerVoice).slice(0, 80) : null,
            browserVoice: engineDiagnostics.browserVoice ? String(engineDiagnostics.browserVoice).slice(0, 120) : null,
            fallbackMode: engineDiagnostics.fallbackMode === "text_only" ? "text_only" : "browser",
            fallbackReason: engineDiagnostics.fallbackReason ? String(engineDiagnostics.fallbackReason).slice(0, 160) : null,
            errorCategory: engineDiagnostics.errorCategory ? String(engineDiagnostics.errorCategory).slice(0, 64) : null,
            timeToFirstAudioMs: Number.isFinite(engineDiagnostics.timeToFirstAudioMs)
                ? Math.max(0, Math.round(engineDiagnostics.timeToFirstAudioMs)) : null,
            audioChunkCount: Math.max(0, Number(engineDiagnostics.audioChunkCount) || 0),
            providerSwitchOccurred: engineDiagnostics.providerSwitchOccurred === true,
            audibleEngineHistory: Array.isArray(engineDiagnostics.audibleEngineHistory)
                ? engineDiagnostics.audibleEngineHistory.slice(0, 4).map(String) : [],
            providerStyleApplied: engineDiagnostics.providerStyleApplied === true,
            language: engineDiagnostics.language ? String(engineDiagnostics.language).slice(0, 24) : null,
            status: String(engineDiagnostics.status || "idle").slice(0, 32),
        };
    }

    function speechErrorCategory(code, httpStatus) {
        const value = String(code || "").toLowerCase();
        if (value.includes("deadline")) return "client_deadline";
        if (value.includes("timeout")) return "provider_timeout";
        if (value.includes("busy") || Number(httpStatus) === 429) return "rate_limit";
        if (value.includes("configuration") || value.includes("not_configured")
            || value.includes("model_unavailable") || value.includes("invalid_speech_engine")
            || [401, 403, 404].includes(Number(httpStatus))) {
            return "configuration_or_model";
        }
        if (value.includes("network")) return "network";
        if (value.includes("audio")) return "invalid_audio";
        return "provider_unavailable";
    }

    function recordSpeechFailure(error, defaultReason = null) {
        const reasons = Array.isArray(error?.fallbackReasons) ? error.fallbackReasons.filter(Boolean) : [];
        engineDiagnostics.fallbackReason = reasons.join(", ")
            || String(error?.code || defaultReason || "cloud_tts_failed");
        engineDiagnostics.errorCategory = speechErrorCategory(error?.code || defaultReason, error?.httpStatus);
        engineDiagnostics.status = "fallback";
        publishEngineDiagnostics();
    }

    function recordAudibleEngine(kind, detail = {}) {
        const model = detail.model ? String(detail.model) : null;
        const identity = kind === "gemini" ? `gemini:${model || "unknown"}`
            : kind === "realtime" ? `realtime:${model || "unknown"}` : kind;
        const history = engineDiagnostics.audibleEngineHistory || [];
        if (history.length && history[history.length - 1] !== identity) {
            engineDiagnostics.providerSwitchOccurred = true;
        }
        if (!history.includes(identity)) history.push(identity);
        engineDiagnostics.audibleEngineHistory = history;
        engineDiagnostics.activeEngine = kind;
        engineDiagnostics.model = model;
        engineDiagnostics.provider = detail.provider || (kind === "gemini" ? "google-gemini" : kind);
        engineDiagnostics.voiceProfile = detail.voiceProfile === "male" ? "male" : activeVoiceProfile;
        engineDiagnostics.providerVoice = detail.providerVoice || engineDiagnostics.providerVoice || null;
        engineDiagnostics.browserVoice = detail.browserVoice || null;
        engineDiagnostics.providerStyleApplied = detail.providerStyleApplied === true;
        engineDiagnostics.language = detail.language || engineDiagnostics.language || null;
        engineDiagnostics.status = "audible";
        const chunkKey = `${detail.mode || "speech"}:${Number(detail.sequence) || 0}`;
        audibleEngineChunkKeys.add(chunkKey);
        engineDiagnostics.audioChunkCount = audibleEngineChunkKeys.size;
        if (!Number.isFinite(engineDiagnostics.timeToFirstAudioMs)) {
            const start = Number.isFinite(diagnostics.t0) ? diagnostics.t0
                : Number.isFinite(diagnostics.assistantReplyReadyAt) ? diagnostics.assistantReplyReadyAt : null;
            engineDiagnostics.timeToFirstAudioMs = Number.isFinite(start)
                ? Math.max(0, performance.now() - start) : null;
        }
        publishEngineDiagnostics();
    }

    function diagnosticSnapshot() {
        return {
            ...diagnostics,
            engineState: currentState,
            presentationState,
            voiceProfile: activeVoiceProfile,
            metrics: timingMetrics(),
        };
    }

    function timingMetrics() {
        const duration = function (end, start) {
            return Number.isFinite(end) && Number.isFinite(start) ? Math.max(0, Math.round(end - start)) : null;
        };
        return {
            totalFirstPlaybackMs: duration(diagnostics.t8, diagnostics.t0),
            vadDelayMs: duration(diagnostics.t1, diagnostics.t0),
            sttDelayMs: duration(diagnostics.t2, diagnostics.t1),
            llmClientElapsedMs: duration(diagnostics.t4, diagnostics.t3),
            speakableClientDelayMs: duration(diagnostics.t5, diagnostics.t4),
            ttsEndToEndMs: duration(diagnostics.t6, diagnostics.t5),
            ttsRequestMs: duration(diagnostics.t6, diagnostics.ttsRequestStartedAt),
            playbackStartupMs: duration(diagnostics.t8, diagnostics.t7),
            ttsHeadersMs: duration(diagnostics.ttsHeadersReceivedAt, diagnostics.ttsRequestStartedAt),
            ttsBlobMs: duration(diagnostics.ttsBlobReadyAt, diagnostics.ttsHeadersReceivedAt),
            totalAiMs: duration(diagnostics.aiFinalAt, diagnostics.t3),
            completeVoiceTurnMs: duration(diagnostics.t10, diagnostics.t0),
            interruptionLatencyMs: lastInterruptionLatencyMs,
        };
    }

    function markTiming(name, value = performance.now()) {
        if (!Number.isFinite(diagnostics[name])) diagnostics[name] = value;
        debugVoice(`timing-${name}`, diagnosticSnapshot());
    }

    function voicePerformanceReport() {
        const metrics = timingMetrics();
        const total = metrics.totalFirstPlaybackMs;
        const classification = total === null ? "unavailable"
            : total <= 1200 ? "excellent"
            : total <= 1800 ? "good"
            : total <= 2000 ? "target met"
            : total <= 3000 ? "slow"
            : "failed latency target";
        return {
            correlationId: diagnostics.correlationId || null,
            pipeline: "fallback",
            vadDelayMs: metrics.vadDelayMs,
            sttDelayMs: metrics.sttDelayMs,
            llmTtftMs: diagnostics.aiTtftMs ?? null,
            speakableDelayMs: diagnostics.speakableServerMs ?? null,
            ttsDelayMs: metrics.ttsEndToEndMs,
            ttsProviderMs: diagnostics.ttsProviderMs ?? null,
            playbackStartupMs: metrics.playbackStartupMs,
            totalFirstPlaybackMs: total,
            playbackProxy: "media_playback_start",
            classification,
            provider: diagnostics.aiProvider || null,
            model: diagnostics.aiModel || null,
            aiAttempts: diagnostics.aiAttempts || null,
            ttsModel: diagnostics.ttsModel || null,
            ttsAttempts: diagnostics.ttsAttempts || null,
            fallbackUsed: diagnostics.aiFallbackUsed === true
                || diagnostics.ttsFallbackUsed === true
                || Boolean(diagnostics.optionBFallbackReason),
        };
    }

    function reportVoicePerformance() {
        if (diagnostics.performanceReported === true
            || !Number.isFinite(diagnostics.t0) || !Number.isFinite(diagnostics.t8)) return;
        diagnostics.performanceReported = true;
        const report = voicePerformanceReport();
        window.VeyroVoiceSession?.diagnostics?.record?.(report);
        if (!voiceDebug) return;
        console.debug("[VOICE PERF TRACE]", report);
        if (report.totalFirstPlaybackMs > 2000) {
            const stages = {
                vad: report.vadDelayMs,
                stt: report.sttDelayMs,
                aiTTFT: report.llmTtftMs,
                speakable: report.speakableDelayMs,
                tts: report.ttsDelayMs,
                audioStartup: report.playbackStartupMs,
            };
            const largestStage = Object.entries(stages).reduce(function (largest, entry) {
                return Number(entry[1]) > Number(largest[1] ?? -1) ? entry : largest;
            }, ["unknown", null])[0];
            console.debug("[VOICE SLA MISS]", {
                total: report.totalFirstPlaybackMs,
                largestStage,
                provider: report.provider,
                ttsModel: report.ttsModel,
                fallbackUsed: report.fallbackUsed,
            });
        }
    }

    function miniStateLabel(engineState) {
        if (engineState === STATE.LISTENING) return "Listening";
        if ([STATE.PROCESSING_SPEECH, STATE.TRANSCRIPT_READY, STATE.AI_THINKING].includes(engineState)) return "Thinking";
        if (engineState === STATE.TTS_LOADING) return "Preparing voice";
        if (engineState === STATE.SPEAKING) return "Speaking";
        if (engineState === STATE.SPEAKING_PAUSED) return "Paused";
        if (engineState === STATE.ERROR) return "Needs attention";
        return "Voice ready";
    }

    function visualStateForEngineState(engineState) {
        if ([
            STATE.PROCESSING_SPEECH,
            STATE.TRANSCRIPT_READY,
            STATE.AI_THINKING,
            STATE.TTS_LOADING,
        ].includes(engineState)) return "thinking";
        if (engineState === STATE.SPEAKING) return "speaking";
        if (engineState === STATE.SPEAKING_PAUSED) return "paused";
        if ([STATE.ERROR, STATE.CLOSED].includes(engineState)) return "paused";
        return "listening";
    }

    function renderPresentation() {
        const expanded = presentationState === PRESENTATION.EXPANDED;
        const minimized = presentationState === PRESENTATION.MINIMIZED;
        overlay.hidden = !expanded;
        overlay.setAttribute("aria-hidden", String(!expanded));
        panel.setAttribute("aria-modal", String(expanded));
        document.body.classList.toggle("voice-mode-open", expanded);
        if (miniController) {
            miniController.hidden = !minimized;
            miniController.setAttribute("aria-hidden", String(!minimized));
        }
        panel.classList.remove("is-dragging");
        panel.style.removeProperty("--voice-drag-y");
        panel.dataset.voiceVisualState = visualStateForEngineState(currentState);
    }

    function minimize() {
        if (!isOpen() || presentationState === PRESENTATION.MINIMIZED) return false;
        presentationState = PRESENTATION.MINIMIZED;
        renderPresentation();
        debugVoice("presentation-minimized", diagnosticSnapshot());
        miniExpand?.focus?.({ preventScroll: true });
        return true;
    }

    function expand() {
        if (!isOpen()) return false;
        if (presentationState === PRESENTATION.EXPANDED) {
            panel.focus({ preventScroll: true });
            return true;
        }
        presentationState = PRESENTATION.EXPANDED;
        renderPresentation();
        updateViewportHeight();
        debugVoice("presentation-expanded", diagnosticSnapshot());
        panel.focus({ preventScroll: true });
        return true;
    }

    function setButtonIcon(iconName) {
        const icon = recordButton.querySelector("i");
        if (icon) icon.className = `fa-solid ${iconName}`;
    }

    function setState(nextState, options = {}) {
        currentState = nextState;
        if (nextState !== STATE.LISTENING) voiceOrbRenderer?.setInputLevel(0);
        if (nextState !== STATE.SPEAKING) voiceOrbRenderer?.setOutputLevel(0);
        const sessionStates = window.VeyroVoiceSession?.states;
        if (sessionController && sessionStates) {
            if ([STATE.READY, STATE.LISTENING, STATE.SPEAKING_STOPPED].includes(nextState)) {
                sessionController.transition(sessionStates.LISTENING);
            }
            else if ([STATE.PROCESSING_SPEECH, STATE.TRANSCRIPT_READY, STATE.AI_THINKING, STATE.TTS_LOADING].includes(nextState)) {
                sessionController.transition(sessionStates.PROCESSING);
            } else if ([STATE.SPEAKING, STATE.SPEAKING_PAUSED].includes(nextState)) {
                sessionController.transition(sessionStates.AI_SPEAKING);
            }
            else if (nextState === STATE.ERROR) sessionController.transition(sessionStates.ERROR);
            else if (nextState === STATE.CLOSED) sessionController.transition(sessionStates.CLOSED);
        }
        overlay.dataset.state = nextState;
        panel.dataset.voiceVisualState = visualStateForEngineState(nextState);
        const copy = stateCopy[nextState] || ["Voice Mode", ""];
        const hasUniqueStatus = voiceMuted || nextState === STATE.ERROR;
        actionLabel.textContent = copy[0];
        status.textContent = hasUniqueStatus && options.status ? options.status : copy[1];
        speakerStatus.textContent = options.speakerStatus || "";

        const realtimeActive = sessionController?.usesRealtime?.() === true;
        const canStart = [STATE.READY, STATE.SPEAKING_STOPPED, STATE.ERROR].includes(nextState);
        const canFinish = nextState === STATE.LISTENING;
        recordButton.disabled = realtimeActive || !(canStart || canFinish);
        recordButton.setAttribute("aria-label", realtimeActive ? "Realtime listening is active" : canFinish ? "Finish listening now" : "Start listening");
        recordButton.title = realtimeActive ? "Realtime listening is active" : canFinish ? "Finish listening now" : "Start listening";
        setButtonIcon(realtimeActive ? "fa-wave-square" : canFinish ? "fa-stop" : "fa-microphone");

        pauseButton.hidden = nextState !== STATE.SPEAKING;
        resumeButton.hidden = nextState !== STATE.SPEAKING_PAUSED;
        stopButton.hidden = [STATE.CLOSED, STATE.READY, STATE.SPEAKING_STOPPED, STATE.ERROR].includes(nextState);
        retryButton.hidden = nextState !== STATE.ERROR;
        if (muteButton) {
            const label = voiceMuted ? "Unmute" : "Mute";
            muteButton.setAttribute("aria-label", `${label} Voice Mode microphone`);
            muteButton.title = label;
            muteButton.setAttribute("aria-pressed", String(voiceMuted));
            const text = muteButton.querySelector("span");
            const icon = muteButton.querySelector("i");
            if (text) text.textContent = label;
            if (icon) icon.className = `fa-solid ${voiceMuted ? "fa-microphone" : "fa-microphone-slash"}`;
        }
        retryButton.querySelector("span").textContent = ["tts", "stream_tts"].includes(retryMode)
            ? "Retry voice"
            : retryMode === "chat" ? "Return to chat" : "Continue listening";
        if (miniController) miniController.dataset.engineState = nextState;
        if (miniState) miniState.textContent = miniStateLabel(nextState);
        if (miniPlayback) {
            const paused = nextState === STATE.SPEAKING_PAUSED;
            miniPlayback.hidden = ![STATE.SPEAKING, STATE.SPEAKING_PAUSED].includes(nextState);
            miniPlayback.setAttribute("aria-label", paused ? "Resume Veyro voice" : "Pause Veyro voice");
            miniPlayback.title = paused ? "Resume" : "Pause";
            const icon = miniPlayback.querySelector("i");
            if (icon) icon.className = `fa-solid ${paused ? "fa-play" : "fa-pause"}`;
        }
        syncVoiceOrbSupplementalStatus(sessionController?.snapshot?.().state);
    }

    function updateViewportHeight() {
        const viewportHeight = window.visualViewport?.height || window.innerHeight;
        if (viewportHeight) document.documentElement.style.setProperty("--veyro-vv-height", `${viewportHeight}px`);
    }

    function beginDrag(event) {
        if (!isExpanded() || (event.pointerType === "mouse" && event.button !== 0)) return;
        dragSession = {
            pointerId: event.pointerId,
            startY: event.clientY,
            lastY: event.clientY,
            startedAt: performance.now(),
        };
        panel.classList.add("is-dragging");
        dragHandle?.setPointerCapture?.(event.pointerId);
        event.preventDefault();
    }

    function moveDrag(event) {
        if (!dragSession || event.pointerId !== dragSession.pointerId || !isExpanded()) return;
        dragSession.lastY = event.clientY;
        const distance = Math.max(0, event.clientY - dragSession.startY);
        panel.style.setProperty("--voice-drag-y", `${Math.min(distance, 240)}px`);
        event.preventDefault();
    }

    function endDrag(event) {
        if (!dragSession || event.pointerId !== dragSession.pointerId) return;
        const distance = Math.max(0, dragSession.lastY - dragSession.startY);
        const elapsed = Math.max(1, performance.now() - dragSession.startedAt);
        const velocity = distance / elapsed;
        dragSession = null;
        panel.classList.remove("is-dragging");
        panel.style.removeProperty("--voice-drag-y");
        if (distance >= 92 || (distance >= 36 && velocity >= 0.55)) minimize();
        event.preventDefault();
    }

    function cancelDrag(event) {
        if (!dragSession || event.pointerId !== dragSession.pointerId) return;
        dragSession = null;
        panel.classList.remove("is-dragging");
        panel.style.removeProperty("--voice-drag-y");
    }

    function clearRelistenTimer() {
        if (relistenTimer !== null) window.clearTimeout(relistenTimer);
        relistenTimer = null;
    }

    function clearVad() {
        if (vadMaxTimer !== null) window.clearTimeout(vadMaxTimer);
        vadMaxTimer = null;
        vadSession = null;
    }

    function transcriptLooksIncomplete(value) {
        const transcript = String(value || "").trim().toLowerCase();
        if (!transcript) return true;
        return /(?:\b(?:and|or|but|because|so|then|that|to|for|with|if|when|while|like|aur|ya|lekin|kyunki|ki|phir|toh)|[,;:\-—])$/u.test(transcript);
    }

    function adaptiveSilenceWindow(session, now) {
        const transcript = String(session?.transcript || "").trim();
        const speechDuration = Number.isFinite(session?.speechStartedAt)
            ? now - session.speechStartedAt
            : 0;
        const transcriptStable = Boolean(transcript)
            && Number.isFinite(session?.transcriptUpdatedAt)
            && now - session.transcriptUpdatedAt >= VAD.TRANSCRIPT_STABLE_MS;
        const signalToNoise = session?.noiseFloor > 0
            ? session.peakRms / session.noiseFloor
            : Infinity;
        const noisy = session.noiseFloor >= VAD.NOISY_FLOOR
            || (session.peakRms > 0 && signalToNoise < VAD.MIN_SIGNAL_TO_NOISE);
        const completeEnough = !transcriptLooksIncomplete(transcript);
        session.canUseCommittedLive = Boolean(
            session.transcriptAuthoritative && transcriptStable && completeEnough
        );
        if (
            session.canUseCommittedLive
            && speechDuration >= VAD.CONFIDENT_MIN_SPEECH_MS
            && !noisy
        ) return VAD.CONFIDENT_SILENCE_MS;
        if (transcriptStable && completeEnough && !noisy) return VAD.NORMAL_SILENCE_MS;
        if (noisy) return VAD.NOISY_SILENCE_MS;
        return VAD.UNCERTAIN_SILENCE_MS;
    }

    function clearBargeInMonitor() {
        bargeInSession = null;
    }

    function startBargeInMonitor(expectedOperation = operationId) {
        if (!isOpen() || voiceMuted || !window.VeyroSpeechToText?.monitorLevels) return false;
        bargeInSession = {
            operationId: expectedOperation,
            noiseFloor: 0.012,
            candidateAt: null,
            lastLevelAt: 0,
        };
        return window.VeyroSpeechToText.monitorLevels() === true;
    }

    function stopLegacyAudio() {
        if (!legacyAudio) {
            sessionController?.releaseAudio(AUDIO_OWNERS.CLOUD_TTS);
            return;
        }
        const hadSource = legacyAudio.hasAttribute("src");
        legacyAudio.pause();
        legacyAudio.removeAttribute("src");
        if (hadSource) legacyAudio.load();
        sessionController?.releaseAudio(AUDIO_OWNERS.CLOUD_TTS);
    }

    function ensureCloudAudioContext() {
        if (cloudAudioContext && cloudAudioContext.state !== "closed") return cloudAudioContext;
        const AudioContextClass = window.AudioContext || window.webkitAudioContext;
        if (!AudioContextClass) return null;
        try {
            const context = new AudioContextClass({ latencyHint: "interactive" });
            const analyser = context.createAnalyser();
            analyser.fftSize = 512;
            analyser.smoothingTimeConstant = 0.72;
            analyser.connect(context.destination);
            cloudAudioContext = context;
            cloudAudioAnalyser = analyser;
            cloudAudioScheduledUntil = 0;
            return context;
        } catch (_error) {
            cloudAudioContext = null;
            cloudAudioAnalyser = null;
            return null;
        }
    }

    function stopCloudAudioMonitor() {
        if (cloudAudioMonitorFrame !== null) cancelAnimationFrame(cloudAudioMonitorFrame);
        cloudAudioMonitorFrame = null;
        const sessionId = sessionController?.snapshot?.().sessionId;
        if (sessionId) {
            document.dispatchEvent(new CustomEvent("veyro:voice-output-level", {
                detail: { sessionId, level: 0, rms: 0, source: "scheduled-cloud-tts" },
            }));
        }
    }

    function startCloudAudioMonitor(generation) {
        if (cloudAudioMonitorFrame !== null || !cloudAudioAnalyser) return;
        const samples = new Float32Array(cloudAudioAnalyser.fftSize);
        let lastVisualAt = 0;
        const inspect = function () {
            if (generation !== cloudAudioGeneration || !cloudAudioAnalyser
                || cloudAudioSources.size === 0 || !isOpen()) {
                stopCloudAudioMonitor();
                return;
            }
            cloudAudioAnalyser.getFloatTimeDomainData(samples);
            let energy = 0;
            for (let index = 0; index < samples.length; index += 1) {
                energy += samples[index] * samples[index];
            }
            const rms = Math.sqrt(energy / samples.length);
            const now = performance.now();
            if (now - lastVisualAt >= 33) {
                lastVisualAt = now;
                const sessionId = sessionController?.snapshot?.().sessionId;
                if (sessionId) {
                    document.dispatchEvent(new CustomEvent("veyro:voice-output-level", {
                        detail: {
                            sessionId,
                            level: Math.min(1, Math.max(0, rms * 7.5)),
                            rms,
                            source: "scheduled-cloud-tts",
                        },
                    }));
                }
            }
            cloudAudioMonitorFrame = requestAnimationFrame(inspect);
        };
        cloudAudioMonitorFrame = requestAnimationFrame(inspect);
    }

    function resetScheduledCloudAudio() {
        cloudAudioGeneration += 1;
        cloudAudioStartTimers.forEach(function (timer) { window.clearTimeout(timer); });
        cloudAudioStartTimers = new Map();
        cloudAudioSources.forEach(function (entry) {
            try { entry.source.onended = null; entry.source.stop(); } catch (_error) { /* already ended */ }
            try { entry.source.disconnect(); } catch (_error) { /* already disconnected */ }
        });
        cloudAudioSources = new Map();
        cloudAudioScheduledUntil = 0;
        cloudAudioPausePromise = null;
        stopCloudAudioMonitor();
    }

    function destroyCloudAudioContext() {
        resetScheduledCloudAudio();
        const context = cloudAudioContext;
        cloudAudioContext = null;
        cloudAudioAnalyser = null;
        if (context && context.state !== "closed") void context.close().catch(function () {});
    }

    async function decodeCloudAudio(blob) {
        if (!blob || typeof blob.arrayBuffer !== "function") return null;
        const context = ensureCloudAudioContext();
        if (!context || typeof context.decodeAudioData !== "function") return null;
        try {
            const bytes = await blob.arrayBuffer();
            if (!bytes?.byteLength) return null;
            return await context.decodeAudioData(bytes.slice(0));
        } catch (_error) {
            return null;
        }
    }

    function audibleCloudAudioWindow(buffer) {
        if (!buffer || !Number.isFinite(buffer.duration) || buffer.duration <= 0
            || !Number.isFinite(buffer.sampleRate) || buffer.sampleRate <= 0) return null;
        const frameCount = buffer.length;
        let first = frameCount;
        let last = -1;
        for (let channel = 0; channel < buffer.numberOfChannels; channel += 1) {
            const samples = buffer.getChannelData(channel);
            let channelFirst = 0;
            while (channelFirst < frameCount && Math.abs(samples[channelFirst]) < CLOUD_AUDIO_SILENCE_THRESHOLD) {
                channelFirst += 1;
            }
            let channelLast = frameCount - 1;
            while (channelLast >= 0 && Math.abs(samples[channelLast]) < CLOUD_AUDIO_SILENCE_THRESHOLD) {
                channelLast -= 1;
            }
            first = Math.min(first, channelFirst);
            last = Math.max(last, channelLast);
        }
        if (last < first) return { offset: 0, duration: buffer.duration };
        const preserveFrames = Math.round(buffer.sampleRate * CLOUD_AUDIO_EDGE_PRESERVE_SECONDS);
        const startFrame = Math.max(0, first - preserveFrames);
        const endFrame = Math.min(frameCount, last + preserveFrames + 1);
        return {
            offset: startFrame / buffer.sampleRate,
            duration: Math.max(0.01, (endFrame - startFrame) / buffer.sampleRate),
        };
    }

    async function scheduleCloudAudioBuffer(audio, options) {
        const buffer = audio?.buffer;
        const context = ensureCloudAudioContext();
        if (!buffer || !context || !cloudAudioAnalyser) return false;
        const key = `${options.mode}:${options.sequence}`;
        if (cloudAudioSources.has(key)) return true;
        try {
            if (context.state !== "running") await context.resume();
        } catch (_error) {
            return false;
        }
        if (context.state !== "running" || playbackOperationId !== options.operationId
            || operationId !== options.operationId || !isOpen()) return false;
        const windowRange = audibleCloudAudioWindow(buffer);
        if (!windowRange) return false;
        const generation = cloudAudioGeneration;
        const source = context.createBufferSource();
        source.buffer = buffer;
        source.connect(cloudAudioAnalyser);
        const startAt = Math.max(
            context.currentTime + (cloudAudioSources.size ? 0 : CLOUD_AUDIO_START_LEAD_SECONDS),
            cloudAudioScheduledUntil,
        );
        const endAt = startAt + windowRange.duration;
        cloudAudioScheduledUntil = endAt;
        const entry = {
            source, startAt, endAt, operationId: options.operationId,
            started: false, notifyStarted: null,
        };
        cloudAudioSources.set(key, entry);
        const notifyStarted = function () {
            if (entry.started || context.state !== "running"
                || generation !== cloudAudioGeneration || !cloudAudioSources.has(key)
                || playbackOperationId !== options.operationId || operationId !== options.operationId
                || !isOpen()) return;
            entry.started = true;
            startCloudAudioMonitor(generation);
            options.onStarted?.(startAt, endAt);
        };
        entry.notifyStarted = notifyStarted;
        const delayMs = Math.max(0, (startAt - context.currentTime) * 1000);
        const startTimer = window.setTimeout(function () {
            cloudAudioStartTimers.delete(key);
            notifyStarted();
        }, delayMs);
        cloudAudioStartTimers.set(key, startTimer);
        source.onended = function () {
            if (cloudAudioStartTimers.has(key)) {
                window.clearTimeout(cloudAudioStartTimers.get(key));
                cloudAudioStartTimers.delete(key);
            }
            cloudAudioSources.delete(key);
            try { source.disconnect(); } catch (_error) { /* already disconnected */ }
            if (generation !== cloudAudioGeneration || playbackOperationId !== options.operationId
                || operationId !== options.operationId || !isOpen()) return;
            if (cloudAudioSources.size === 0) stopCloudAudioMonitor();
            options.onEnded?.(startAt, endAt);
        };
        source.start(startAt, windowRange.offset, windowRange.duration);
        voiceTrace("audio-scheduled", {
            sequence: options.sequence,
            mode: options.mode,
            startDelayMs: Math.round(delayMs),
            durationMs: Math.round(windowRange.duration * 1000),
        });
        return true;
    }

    function prepareAudioPlayback() {
        if (!legacyAudio) return false;
        legacyAudio.preload = "auto";
        try { legacyAudio.load(); } catch (_error) { /* no source is expected during warmup */ }
        const context = ensureCloudAudioContext();
        if (context?.state === "suspended") void context.resume().catch(function () {});
        voiceTrace("audio-warmup", {
            method: context ? "scheduled_web_audio_with_html_fallback" : "reused_html_audio",
        });
        return true;
    }

    function cancelThinkingAcknowledgement() {
        if (thinkingAckTimer !== null) window.clearTimeout(thinkingAckTimer);
        thinkingAckTimer = null;
        const hadAcknowledgement = thinkingAckUtterance !== null;
        thinkingAckUtterance = null;
        if (hadAcknowledgement) {
            try { window.speechSynthesis?.cancel?.(); } catch (_error) { /* unavailable browser engine */ }
            sessionController?.releaseAudio(AUDIO_OWNERS.BROWSER_SPEECH);
            if (activePlaybackEngine === "thinking-acknowledgement") activePlaybackEngine = null;
            voiceTrace("acknowledgement-cancelled");
        }
    }

    function scheduleThinkingAcknowledgement(thisOperation, userText) {
        cancelThinkingAcknowledgement();
        if (!browserSpeechAvailable()) return false;
        const acknowledgement = /[\u0900-\u097f]/.test(String(userText || ""))
            ? "एक क्षण।" : "One moment.";
        thinkingAckTimer = window.setTimeout(function () {
            thinkingAckTimer = null;
            if (!isOpen() || operationId !== thisOperation || activeAskRequestId === null
                || currentState !== STATE.AI_THINKING || Number.isFinite(diagnostics.t4)) return;
            if (sessionController?.ownAudio(AUDIO_OWNERS.BROWSER_SPEECH) !== true) return;
            const utterance = new window.SpeechSynthesisUtterance(acknowledgement);
            const voice = preferredBrowserVoice(acknowledgement);
            if (voice) utterance.voice = voice;
            utterance.lang = voice?.lang || (/[\u0900-\u097f]/.test(acknowledgement) ? "hi-IN" : "en-IN");
            utterance.rate = 0.98;
            utterance.pitch = 1;
            utterance.volume = 1;
            thinkingAckUtterance = utterance;
            activePlaybackEngine = "thinking-acknowledgement";
            utterance.onstart = function () {
                if (thinkingAckUtterance !== utterance || operationId !== thisOperation
                    || activeAskRequestId === null || Number.isFinite(diagnostics.t4)) {
                    cancelThinkingAcknowledgement();
                    return;
                }
                voiceTrace("acknowledgement-started", { reason: "processing-delay" });
                setState(STATE.SPEAKING, { speakerStatus: "Brief processing acknowledgement" });
            };
            utterance.onend = function () {
                if (thinkingAckUtterance !== utterance) return;
                thinkingAckUtterance = null;
                activePlaybackEngine = null;
                sessionController?.releaseAudio(AUDIO_OWNERS.BROWSER_SPEECH);
                voiceTrace("acknowledgement-ended");
                if (isOpen() && operationId === thisOperation && activeAskRequestId !== null
                    && !Number.isFinite(diagnostics.t4)) setState(STATE.AI_THINKING);
            };
            utterance.onerror = function () {
                if (thinkingAckUtterance !== utterance) return;
                thinkingAckUtterance = null;
                activePlaybackEngine = null;
                sessionController?.releaseAudio(AUDIO_OWNERS.BROWSER_SPEECH);
                voiceTrace("acknowledgement-error");
                if (isOpen() && operationId === thisOperation && activeAskRequestId !== null) {
                    setState(STATE.AI_THINKING);
                }
            };
            try { window.speechSynthesis.speak(utterance); } catch (_error) {
                thinkingAckUtterance = null;
                activePlaybackEngine = null;
                sessionController?.releaseAudio(AUDIO_OWNERS.BROWSER_SPEECH);
            }
        }, THINKING_ACK_DELAY_MS);
        return true;
    }

    function cancelBrowserSpeech() {
        cancelThinkingAcknowledgement();
        if (browserSpeechStartTimer !== null) window.clearTimeout(browserSpeechStartTimer);
        browserSpeechStartTimer = null;
        browserUtterance = null;
        try { window.speechSynthesis?.cancel?.(); } catch (_error) { /* unavailable browser engine */ }
        sessionController?.releaseAudio(AUDIO_OWNERS.BROWSER_SPEECH);
    }

    function abortTts() {
        ttsControllers.forEach(function (controller) { controller.abort(); });
        ttsControllers = new Map();
    }

    function resetStreamQueue() {
        streamQueueActive = false;
        streamAiFinal = false;
        streamSegments = new Map();
        streamSeenSequences = new Set();
        streamSegmentFetches = new Map();
        streamSegmentFailures = new Map();
        streamSegmentEngines = new Map();
        streamSegmentBuffers = new Map();
        streamNextPlaybackSequence = 0;
        streamPlayingSequence = null;
        streamRetrySequence = null;
        streamQueueErrored = false;
        streamTtsRequestedSequences = new Set();
        streamPlayedSequences = new Set();
        streamFinalReceived = false;
        streamFinalReply = "";
        streamBrowserFallbackActive = false;
        streamSegmentUrls.forEach(function (url) { URL.revokeObjectURL(url); });
        streamSegmentUrls = new Map();
    }

    function releasePlayback() {
        abortTts();
        resetScheduledCloudAudio();
        activePlaybackEngine = null;
        activeSpeechEngine = null;
        cancelBrowserSpeech();
        playbackOperationId = null;
        speechChunkCount = 0;
        currentSpeechChunk = 0;
        speechChunkFetches = new Map();
        speechChunkFailures = new Map();
        speechChunkEngines = new Map();
        speechChunkBuffers = new Map();
        playbackStarted = false;
        stopLegacyAudio();
        speechChunkUrls.forEach(function (url) { URL.revokeObjectURL(url); });
        speechChunkUrls = new Map();
        resetStreamQueue();
        sessionController?.releaseAudio();
    }

    function abortOwnedAsk(reason) {
        if (activeAskRequestId === null) return;
        document.dispatchEvent(new CustomEvent("veyro:voice-abort-request", {
            detail: { requestId: activeAskRequestId, reason },
        }));
    }

    function restoreComposerDraft() {
        if (!composer || voiceTurnSubmitted) return;
        composer.value = savedComposerValue;
        composer.dispatchEvent(new Event("input", { bubbles: true }));
    }

    function scheduleRelisten(expectedOperation, message = "Listening again…") {
        clearRelistenTimer();
        if (!isOpen() || operationId !== expectedOperation) return;
        clearBargeInMonitor();
        if (voiceMuted) {
            setState(STATE.READY, { status: "Microphone muted. Unmute to continue." });
            return;
        }
        // A user-initiated Stop is an observable playback state, not merely an
        // implementation detail. Keep it visible during the short echo guard
        // instead of immediately flickering through Ready; startRecording()
        // accepts SPEAKING_STOPPED and will perform the normal rearm below.
        const relistenState = currentState === STATE.SPEAKING_STOPPED
            ? STATE.SPEAKING_STOPPED : STATE.READY;
        setState(relistenState, { status: message });
        debugVoice("relisten-scheduled", { operationId: expectedOperation, delayMs: AUTO_RELISTEN_DELAY_MS });
        voiceTrace("relisten", { phase: "scheduled", operationId: expectedOperation });
        relistenTimer = window.setTimeout(function () {
            relistenTimer = null;
            if (!isOpen() || operationId !== expectedOperation
                || ![STATE.READY, STATE.SPEAKING_STOPPED].includes(currentState)) return;
            voiceTrace("relisten", { phase: "starting", operationId: expectedOperation });
            voiceTrace("listening-resumed", { operationId: expectedOperation });
            void startRecording();
        }, AUTO_RELISTEN_DELAY_MS);
    }

    function open() {
        if (isOpen()) {
            return expand();
        }
        operationId += 1;
        focusReturnTarget = document.activeElement instanceof HTMLElement ? document.activeElement : null;
        savedComposerValue = composer?.value || "";
        voiceTurnSubmitted = false;
        ownsSpeechSession = false;
        activeAskRequestId = null;
        awaitingAskMessage = "";
        lastAssistantText = "";
        retryMode = "listen";
        retryStartChunk = 0;
        finalFallbackStarted = false;
        voiceMuted = false;
        lastInterruptionLatencyMs = null;
        resetEngineDiagnostics();
        clearRelistenTimer();
        clearVad();
        clearBargeInMonitor();
        releasePlayback();
        prepareAudioPlayback();
        window.VeyroSpeechToText?.prepare?.();
        transcriptText.textContent = SPEECH_PLACEHOLDER;
        presentationState = PRESENTATION.EXPANDED;
        ensureVoiceOrb()?.setActive(true);
        voiceOrbRenderer?.syncAppearance();
        renderPresentation();
        updateViewportHeight();
        setState(STATE.READY);
        sessionController?.open({
            conversationId: window.VeyroConversationContext?.currentId?.() ?? null,
            context: window.VeyroConversationContext?.voiceSessionConfig?.() || {},
        });
        window.VeyroSpeechToText?.setMuted?.(false);
        panel.focus({ preventScroll: true });
        const openOperation = operationId;
        if (sessionController?.whenReady) {
            void sessionController.whenReady().then(function (realtimeReady) {
                if (!isOpen() || operationId !== openOperation) return;
                if (realtimeReady && sessionController.usesRealtime()) {
                    ownsSpeechSession = false;
                    setState(STATE.LISTENING, {
                        label: "Listening",
                        status: "Realtime conversation is ready. Speak naturally.",
                    });
                    return;
                }
                void startRecording();
            });
        } else {
            void startRecording();
        }
        return true;
    }

    function close() {
        if (!isOpen()) return false;
        abortOwnedAsk("close");
        operationId += 1;
        clearRelistenTimer();
        clearVad();
        clearBargeInMonitor();
        releasePlayback();
        destroyCloudAudioContext();
        if (ownsSpeechSession || window.VeyroSpeechToText?.hasRetainedMicrophone?.()) {
            window.VeyroSpeechToText?.cancel?.();
        }
        ownsSpeechSession = false;
        activeAskRequestId = null;
        awaitingAskMessage = "";
        restoreComposerDraft();
        presentationState = PRESENTATION.CLOSED;
        renderPresentation();
        currentState = STATE.CLOSED;
        overlay.dataset.state = STATE.CLOSED;
        panel.dataset.voiceVisualState = visualStateForEngineState(STATE.CLOSED);
        focusReturnTarget?.focus?.({ preventScroll: true });
        focusReturnTarget = null;
        sessionController?.close();
        voiceOrbRenderer?.setActive(false);
        return true;
    }

    function showError(message, mode = "listen", startChunk = 0) {
        if (!isOpen()) return;
        clearRelistenTimer();
        clearVad();
        retryMode = mode;
        retryStartChunk = startChunk;
        setState(STATE.ERROR, { status: message });
    }

    function startVad(thisOperation) {
        clearVad();
        const now = performance.now();
        vadSession = {
            operationId: thisOperation,
            noiseFloor: 0.012,
            speechCandidateAt: null,
            speechStartedAt: null,
            lastSpeechAt: null,
            finishClaimed: false,
            lastLevelAt: 0,
            peakRms: 0,
            transcript: "",
            transcriptAuthoritative: false,
            transcriptUpdatedAt: null,
            canUseCommittedLive: false,
            endSilenceMs: VAD.UNCERTAIN_SILENCE_MS,
        };
        vadMaxTimer = window.setTimeout(function () {
            if (!vadSession || vadSession.operationId !== thisOperation
                || operationId !== thisOperation || currentState !== STATE.LISTENING) return;
            if (vadSession.speechStartedAt !== null) {
                finishRecording("maximum turn length");
                return;
            }
            // Pre-speech silence never submits. Refresh before the recorder's
            // hard maximum can finalize an empty turn.
            operationId += 1;
            clearVad();
            if (ownsSpeechSession) window.VeyroSpeechToText?.cancel?.();
            ownsSpeechSession = false;
            scheduleRelisten(operationId, "Still listening—speak when you’re ready.");
        }, VAD.MAX_TURN_MS);
    }

    async function startRecording() {
        if (![STATE.READY, STATE.SPEAKING_STOPPED, STATE.ERROR].includes(currentState)) return false;
        if (voiceMuted) {
            setState(STATE.READY, { status: "Microphone muted. Unmute to continue." });
            return false;
        }
        clearRelistenTimer();
        if (!window.VeyroSpeechToText?.start) {
            showError("Speech recognition is unavailable in this browser.");
            return false;
        }
        if ((composer?.value || "").trim()) {
            showError("Send or clear the current typed message before continuing Voice Mode.", "chat");
            return false;
        }
        const thisOperation = ++operationId;
        clearVad();
        clearBargeInMonitor();
        releasePlayback();
        finalFallbackStarted = false;
        activeAskRequestId = null;
        awaitingAskMessage = "";
        retryMode = "listen";
        ownsSpeechSession = true;
        setState(STATE.PROCESSING_SPEECH, {
            label: "Preparing microphone",
            status: "Waiting for microphone access…",
        });
        let started = false;
        try {
            started = await window.VeyroSpeechToText.start({
                autoSendOnNaturalEnd: true,
                retainMicrophone: true,
            });
        } catch (_error) {
            started = false;
        }
        if (thisOperation !== operationId || !isOpen()) return false;
        if (!started && currentState === STATE.ERROR) return false;
        if (!started) {
            ownsSpeechSession = false;
            showError("The microphone could not start. Check browser permission and try again.");
        }
        return started;
    }

    function finishRecording(reason = "manual") {
        const session = vadSession;
        if (currentState !== STATE.LISTENING || !ownsSpeechSession) return false;
        if (session?.finishClaimed) return false;
        if (session) session.finishClaimed = true;
        diagnostics.t0 = reason === "silence" && Number.isFinite(session?.lastSpeechAt)
            ? session.lastSpeechAt
            : performance.now();
        markTiming("t1");
        debugVoice("recorder-stop-requested", { reason, operationId });
        voiceTrace("user-speech-end", {
            reason,
            operationId,
            endSilenceMs: session?.endSilenceMs || null,
            committedLive: session?.canUseCommittedLive === true,
        });
        clearVad();
        setState(STATE.PROCESSING_SPEECH, {
            status: reason === "silence" ? "End of speech detected. Finalizing…" : undefined,
        });
        const accepted = window.VeyroSpeechToText?.finishAndSend?.({
            preferCommittedLive: session?.canUseCommittedLive === true,
        }) === true;
        if (!accepted) showError("The recording could not be finished. Please try again.");
        return accepted;
    }

    function handleSpeechLevel(event) {
        const orbRms = Number(event.detail?.rms);
        if (Number.isFinite(orbRms) && orbRms >= 0 && event.detail?.muted !== true) {
            voiceOrbRenderer?.setInputLevel(normalizeOrbLevel(orbRms));
        }
        const session = vadSession;
        if (!session || currentState !== STATE.LISTENING || !ownsSpeechSession) {
            handleBargeInLevel(event);
            return;
        }
        if (session.operationId !== operationId || session.finishClaimed) return;
        const rms = Number(event.detail?.rms);
        const now = Number(event.detail?.timestamp) || performance.now();
        if (!Number.isFinite(rms) || rms < 0 || now - session.lastLevelAt < VAD.LEVEL_EVENT_MIN_MS) return;
        session.lastLevelAt = now;
        const threshold = Math.max(VAD.MIN_THRESHOLD, session.noiseFloor * VAD.NOISE_MULTIPLIER + VAD.NOISE_MARGIN);
        const aboveThreshold = rms >= threshold;
        if (session.speechStartedAt === null && !aboveThreshold) {
            session.noiseFloor += (Math.min(rms, 0.08) - session.noiseFloor) * 0.035;
        }
        if (aboveThreshold) {
            session.peakRms = Math.max(session.peakRms, rms);
            if (session.speechCandidateAt === null) session.speechCandidateAt = now;
            if (now - session.speechCandidateAt >= VAD.SPEECH_CONFIRM_MS) {
                if (session.speechStartedAt === null) {
                    session.speechStartedAt = session.speechCandidateAt;
                    debugVoice("vad-speech-detected", { operationId, threshold });
                    voiceTrace("user-speech-start", { operationId });
                    sessionController?.transition(window.VeyroVoiceSession?.states?.USER_SPEAKING);
                    setState(STATE.LISTENING, { status: "I can hear you. Keep speaking naturally." });
                }
                session.lastSpeechAt = now;
            }
            return;
        }
        if (session.speechStartedAt === null) {
            session.speechCandidateAt = null;
            return;
        }
        const speechDuration = now - session.speechStartedAt;
        const silenceDuration = now - session.lastSpeechAt;
        session.endSilenceMs = adaptiveSilenceWindow(session, now);
        if (speechDuration >= VAD.MIN_SPEECH_MS && silenceDuration >= session.endSilenceMs) {
            finishRecording("silence");
        }
    }

    function handleBargeInLevel(event) {
        const session = bargeInSession;
        const interruptible = [STATE.AI_THINKING, STATE.TTS_LOADING, STATE.SPEAKING].includes(currentState);
        if (!session || !interruptible || voiceMuted || event.detail?.muted === true) return;
        if (session.operationId !== operationId) return;
        const rms = Number(event.detail?.rms);
        const now = Number(event.detail?.timestamp) || performance.now();
        if (!Number.isFinite(rms) || rms < 0 || now - session.lastLevelAt < BARGE_IN.LEVEL_EVENT_MIN_MS) return;
        session.lastLevelAt = now;
        const speaking = currentState === STATE.SPEAKING;
        if (speaking && Number.isFinite(diagnostics.audiblePlaybackStartedAt)
            && now - diagnostics.audiblePlaybackStartedAt < BARGE_IN.SPEAKING_ATTACK_GUARD_MS) return;
        const minimum = speaking ? BARGE_IN.SPEAKING_MIN_THRESHOLD : BARGE_IN.THINKING_MIN_THRESHOLD;
        const multiplier = speaking ? BARGE_IN.SPEAKING_NOISE_MULTIPLIER : BARGE_IN.THINKING_NOISE_MULTIPLIER;
        const threshold = Math.max(minimum, session.noiseFloor * multiplier + (speaking ? 0.012 : 0.006));
        if (rms < threshold) {
            session.noiseFloor += (Math.min(rms, 0.08) - session.noiseFloor) * 0.025;
            session.candidateAt = null;
            return;
        }
        if (session.candidateAt === null) session.candidateAt = now;
        const confirmMs = speaking ? BARGE_IN.SPEAKING_CONFIRM_MS : BARGE_IN.THINKING_CONFIRM_MS;
        if (now - session.candidateAt >= confirmMs) interruptForUserSpeech(now, threshold);
    }

    function interruptForUserSpeech(detectedAt, threshold) {
        if (!bargeInSession || !isOpen()) return false;
        diagnostics.interruptT0 = detectedAt;
        voiceTrace("barge-in", { operationId, threshold });
        sessionController?.interrupt();
        abortOwnedAsk("barge-in");
        activeAskRequestId = null;
        operationId += 1;
        clearRelistenTimer();
        clearVad();
        clearBargeInMonitor();
        releasePlayback();
        diagnostics.interruptT1 = performance.now();
        lastInterruptionLatencyMs = Math.max(0, Math.round(diagnostics.interruptT1 - diagnostics.interruptT0));
        voiceTrace("response-cancelled", {
            reason: "barge-in",
            latencyMs: lastInterruptionLatencyMs,
        });
        ownsSpeechSession = false;
        setState(STATE.READY, { status: "Listening to your interruption…" });
        void startRecording();
        return true;
    }

    async function speechServiceError(response) {
        let message = "Veyro could not generate spoken audio. Please retry.";
        let retryable = false;
        let code = "speech_synthesis_unavailable";
        let retryAfter = null;
        let browserFallback = null;
        let fallbackReasons = [];
        try {
            const payload = await response.json();
            if (typeof payload?.error === "string" && payload.error.trim()) message = payload.error;
            retryable = payload?.retryable === true;
            code = String(payload?.error_code || code);
            retryAfter = Number(payload?.retry_after) || null;
            fallbackReasons = Array.isArray(payload?.fallback_reasons)
                ? payload.fallback_reasons.map(String).slice(0, 2)
                : [];
            diagnostics.providerFallbackReasons = fallbackReasons;
            diagnostics.ttsAttempts = Number(payload?.tts_attempts) || diagnostics.ttsAttempts || 1;
            diagnostics.geminiFallbackExhaustedAt = performance.now();
            if (payload?.browser_fallback?.allowed === true) {
                browserFallback = {
                    allowed: true,
                    text: String(payload.browser_fallback.text || ""),
                    chunk: Number(payload.browser_fallback.chunk),
                    chunkCount: Number(payload.browser_fallback.chunk_count),
                };
            }
        } catch (_error) { /* empty/non-JSON response */ }
        const error = new Error(message);
        error.retryable = retryable;
        error.code = code;
        error.httpStatus = response.status;
        error.retryAfter = retryAfter;
        error.browserFallback = browserFallback;
        error.fallbackReasons = fallbackReasons;
        return error;
    }

    function recordServerTtsTiming(response) {
        const read = function (name) {
            const raw = response.headers.get(name);
            if (raw === null || raw === "") return null;
            const value = Number(raw);
            return Number.isFinite(value) && value >= 0 ? value : null;
        };
        diagnostics.ttsProviderMs = read("x-veyro-tts-provider-ms");
        diagnostics.ttsWavWrapMs = read("x-veyro-tts-wav-ms");
        diagnostics.ttsFlaskMs = read("x-veyro-tts-flask-ms");
        diagnostics.ttsAttempts = read("x-veyro-tts-attempts");
        diagnostics.ttsProvider = String(response.headers.get("x-veyro-speech-provider") || "primary");
        diagnostics.ttsVoiceProfile = String(response.headers.get("x-veyro-voice-profile") || activeVoiceProfile);
        diagnostics.ttsProviderVoice = String(response.headers.get("x-veyro-provider-voice") || "");
        diagnostics.ttsLanguage = String(response.headers.get("x-veyro-speech-language") || "auto");
        diagnostics.ttsProviderStyleApplied = response.headers.get("x-veyro-speech-style-applied") === "true";
    }

    function speechResponseMetadata(response, engine) {
        return {
            engine,
            provider: String(response.headers.get("x-veyro-speech-provider") || "primary"),
            voiceProfile: String(response.headers.get("x-veyro-voice-profile") || activeVoiceProfile),
            providerVoice: String(response.headers.get("x-veyro-provider-voice") || ""),
            language: String(response.headers.get("x-veyro-speech-language") || "auto"),
            providerStyleApplied: response.headers.get("x-veyro-speech-style-applied") === "true",
        };
    }

    function validateTtsCorrelation(response) {
        const received = String(response.headers.get("x-veyro-voice-correlation-id") || "").trim();
        if (received) diagnostics.ttsCorrelationId = received;
        if (diagnostics.correlationId && received && received !== diagnostics.correlationId) {
            const error = new Error("The voice service returned audio for an obsolete response.");
            error.code = "voice_correlation_mismatch";
            throw error;
        }
    }

    function browserSpeechAvailable() {
        return typeof window.SpeechSynthesisUtterance === "function"
            && Boolean(window.speechSynthesis?.speak);
    }

    function preferredBrowserVoice(text) {
        const voices = window.speechSynthesis?.getVoices?.() || [];
        const language = /[\u0900-\u097f]/.test(text) ? "hi" : "en";
        const profileHints = activeVoiceProfile === "male"
            ? /\b(male|man|david|mark|ravi|hemant|guy|jorge|thomas|daniel)\b/i
            : /\b(female|woman|samantha|zira|susan|heera|kalpana|veena|victoria|karen)\b/i;
        const ranked = voices.map(function (voice, index) {
            const name = String(voice.name || "");
            const voiceLanguage = String(voice.lang || "").toLowerCase();
            let score = 0;
            if (voiceLanguage.startsWith(language)) score += 100;
            if (profileHints.test(name)) score += 40;
            if (voice.localService) score += 10;
            if (voice.default) score += 3;
            return { voice, score, index };
        }).sort(function (left, right) {
            return right.score - left.score || left.index - right.index;
        });
        return ranked[0]?.voice || null;
    }

    function playBrowserSpeechChunk(fallback, thisOperation, reasons = [], streamSequence = null) {
        if (voiceFallbackMode() !== "browser" || !browserSpeechAvailable() || playbackOperationId !== thisOperation
            || operationId !== thisOperation || !isOpen()) return false;
        const chunkIndex = Number(fallback?.chunk);
        const chunkCount = Number(fallback?.chunkCount);
        const preparedText = String(fallback?.text || "").trim();
        if (!preparedText || !Number.isInteger(chunkIndex) || chunkIndex < 0
            || !Number.isInteger(chunkCount) || chunkCount <= chunkIndex) return false;

        cancelBrowserSpeech();
        stopLegacyAudio();
        if (sessionController?.ownAudio(AUDIO_OWNERS.BROWSER_SPEECH) !== true) {
            voiceTrace("audio-owner-rejected", { owner: AUDIO_OWNERS.BROWSER_SPEECH });
            return false;
        }
        currentSpeechChunk = Number.isInteger(streamSequence) ? streamSequence : chunkIndex;
        speechChunkCount = Number.isInteger(streamSequence) ? streamSegments.size : chunkCount;
        retryStartChunk = currentSpeechChunk;
        activePlaybackEngine = "browser-speech-synthesis";
        diagnostics.engine = activePlaybackEngine;
        diagnostics.fallbackReasons = reasons;
        debugVoice("tts-provider-selected", {
            operationId: thisOperation,
            chunk: chunkIndex,
            engine: activePlaybackEngine,
            fallbackReasons: reasons,
        });

        const utterance = new window.SpeechSynthesisUtterance(preparedText);
        const voice = preferredBrowserVoice(preparedText);
        if (voice) utterance.voice = voice;
        utterance.lang = voice?.lang || (/[\u0900-\u097f]/.test(preparedText) ? "hi-IN" : "en-IN");
        // Keep the emergency device voice stable and conversational across
        // engines without overriding the user's selected voice profile.
        utterance.rate = SPEAKING_STYLE.pace_hint === "quick" ? 1.04
            : SPEAKING_STYLE.pace_hint === "deliberate" ? 0.92 : 0.98;
        utterance.pitch = 1;
        utterance.volume = 1;
        browserUtterance = utterance;
        utterance.onstart = function () {
            if (browserUtterance !== utterance || playbackOperationId !== thisOperation
                || operationId !== thisOperation || !isOpen()) {
                cancelBrowserSpeech();
                return;
            }
            if (sessionController?.snapshot?.().audioOwner !== AUDIO_OWNERS.BROWSER_SPEECH) {
                cancelBrowserSpeech();
                return;
            }
            if (browserSpeechStartTimer !== null) window.clearTimeout(browserSpeechStartTimer);
            browserSpeechStartTimer = null;
            playbackStarted = true;
            if (Number.isInteger(streamSequence)) streamPlayedSequences.add(streamSequence);
            diagnostics.audiblePlaybackStartedAt = performance.now();
            diagnostics.t14 = diagnostics.audiblePlaybackStartedAt;
            markTiming("t8", diagnostics.audiblePlaybackStartedAt);
            diagnostics.timeToAudibleMs = Math.round(
                diagnostics.audiblePlaybackStartedAt - diagnostics.assistantReplyReadyAt
            );
            recordAudibleEngine("browser", {
                provider: "window.speechSynthesis",
                voiceProfile: activeVoiceProfile,
                browserVoice: voice ? `${voice.name || "Browser voice"} (${voice.lang || utterance.lang})` : utterance.lang,
                sequence: Number.isInteger(streamSequence) ? streamSequence : chunkIndex,
                mode: Number.isInteger(streamSequence) ? "stream" : "complete",
            });
            debugVoice("audible-playback-started", diagnosticSnapshot());
            reportVoicePerformance();
            voiceTrace("playing", { sequence: Number.isInteger(streamSequence) ? streamSequence : chunkIndex });
            setState(STATE.SPEAKING, {
                speakerStatus: Number.isInteger(streamSequence)
                    ? `Windows/Browser fallback — part ${streamSequence + 1}`
                    : chunkCount > 1
                    ? `Windows/Browser fallback — part ${chunkIndex + 1} of ${chunkCount}`
                    : "Windows/Browser fallback (not neural)",
            });
        };
        utterance.onend = function () {
            if (browserUtterance !== utterance || playbackOperationId !== thisOperation
                || operationId !== thisOperation || !isOpen()) return;
            if (browserSpeechStartTimer !== null) window.clearTimeout(browserSpeechStartTimer);
            browserSpeechStartTimer = null;
            browserUtterance = null;
            activePlaybackEngine = null;
            sessionController?.releaseAudio(AUDIO_OWNERS.BROWSER_SPEECH);
            debugVoice("browser-speech-ended", { operationId: thisOperation, chunk: chunkIndex });
            if (Number.isInteger(streamSequence) && streamQueueActive) {
                handleStreamSegmentEnded(streamSequence, thisOperation);
                return;
            }
            const nextChunk = chunkIndex + 1;
            if (nextChunk < speechChunkCount) {
                void playWavChunk(lastAssistantText, nextChunk, thisOperation);
            } else finishWavPlayback(thisOperation);
        };
        utterance.onerror = function (event) {
            if (browserUtterance !== utterance || playbackOperationId !== thisOperation
                || operationId !== thisOperation || !isOpen()) return;
            browserUtterance = null;
            activePlaybackEngine = null;
            sessionController?.releaseAudio(AUDIO_OWNERS.BROWSER_SPEECH);
            diagnostics.browserFailure = String(event?.error || "browser_unavailable");
            debugVoice("browser-speech-failed", diagnosticSnapshot());
            voiceTrace("tts-error", {
                sequence: Number.isInteger(streamSequence) ? streamSequence : chunkIndex,
                engine: "browser",
            });
            const error = new Error("Device speech playback is unavailable.");
            if (Number.isInteger(streamSequence) && streamQueueActive) showStreamPlaybackError(error, streamSequence);
            else showWavPlaybackError(error, chunkIndex);
        };
        setState(STATE.TTS_LOADING, { status: "Cloud voice unavailable. Starting device speech…" });
        browserSpeechStartTimer = window.setTimeout(function () {
            if (browserUtterance !== utterance || playbackOperationId !== thisOperation
                || operationId !== thisOperation || !isOpen()) return;
            cancelBrowserSpeech();
            activePlaybackEngine = null;
            diagnostics.browserFailure = "browser_start_timeout";
            voiceTrace("tts-error", {
                sequence: Number.isInteger(streamSequence) ? streamSequence : chunkIndex,
                engine: "browser",
                code: "start_timeout",
            });
            const error = new Error("Device speech did not start.");
            if (Number.isInteger(streamSequence) && streamQueueActive) showStreamPlaybackError(error, streamSequence);
            else showWavPlaybackError(error, chunkIndex);
        }, 8000);
        try {
            diagnostics.audioPlayCalledAt = performance.now();
            markTiming("t7", diagnostics.audioPlayCalledAt);
            window.speechSynthesis.speak(utterance);
            return true;
        } catch (_error) {
            cancelBrowserSpeech();
            activePlaybackEngine = null;
            diagnostics.browserFailure = "browser_unavailable";
            return false;
        }
    }

    function beginStreamQueue() {
        if (streamQueueActive) return playbackOperationId;
        releasePlayback();
        streamQueueActive = true;
        streamAiFinal = false;
        playbackOperationId = operationId;
        activeVoiceProfile = voiceProfile();
        return playbackOperationId;
    }

    async function fetchStreamSegment(sequence, thisOperation) {
        if (streamSegmentUrls.has(sequence)) {
            return {
                url: streamSegmentUrls.get(sequence),
                engine: streamSegmentEngines.get(sequence) || "cloud-tts",
                buffer: streamSegmentBuffers.get(sequence) || null,
            };
        }
        if (streamSegmentFailures.has(sequence)) throw streamSegmentFailures.get(sequence);
        if (streamSegmentFetches.has(sequence)) return streamSegmentFetches.get(sequence);
        const segment = streamSegments.get(sequence);
        if (!segment || playbackOperationId !== thisOperation || !streamQueueActive) return null;

        const controller = new AbortController();
        const controllerKey = `stream:${sequence}`;
        const requestStartedAt = performance.now();
        if (sequence === 0) diagnostics.ttsRequestStartedAt = requestStartedAt;
        streamTtsRequestedSequences.add(sequence);
        voiceTrace("tts-request", { sequence });
        ttsControllers.set(controllerKey, controller);
        const fetching = (async function () {
            const request = fetch("/api/speech/synthesis", {
                method: "POST",
                headers: { "Content-Type": "application/json", "Accept": "audio/wav,audio/*" },
                body: JSON.stringify({
                    text: segment.text,
                    chunk_index: 0,
                    voice_profile: activeVoiceProfile,
                    voice_engine: activeSpeechEngine || undefined,
                    correlation_id: diagnostics.correlationId || undefined,
                    speaking_style: SPEAKING_STYLE,
                }),
                signal: controller.signal,
            });
            let firstChunkDeadline = null;
            const response = sequence === 0 ? await Promise.race([
                request,
                new Promise(function (_resolve, reject) {
                    firstChunkDeadline = window.setTimeout(function () {
                        controller.abort();
                        const error = new Error("Cloud voice missed the first-audio deadline.");
                        error.code = "first_tts_deadline";
                        error.fallbackReasons = ["first_tts_deadline"];
                        error.browserFallback = {
                            allowed: true,
                            text: segment.text,
                            chunk: 0,
                            chunkCount: 1,
                        };
                        diagnostics.ttsAttempts = 1;
                        diagnostics.ttsProviderMs = FIRST_TTS_CLOUD_DEADLINE_MS;
                        reject(error);
                    }, FIRST_TTS_CLOUD_DEADLINE_MS);
                }),
            ]).finally(function () {
                if (firstChunkDeadline !== null) window.clearTimeout(firstChunkDeadline);
            }) : await request;
            if (sequence === 0) {
                diagnostics.ttsHeadersReceivedAt = performance.now();
                recordServerTtsTiming(response);
                validateTtsCorrelation(response);
                voiceTrace("tts-headers-received", { sequence });
            }
            if (!response.ok) throw await speechServiceError(response);
            const contentType = String(response.headers.get("content-type") || "").toLowerCase();
            if (!contentType.startsWith("audio/")) throw new Error("The voice service returned invalid audio.");
            const blob = await response.blob();
            if (sequence === 0) {
                diagnostics.ttsBlobReadyAt = performance.now();
                voiceTrace("tts-blob-ready", { sequence });
            }
            if (!blob || blob.size <= 44) throw new Error("The voice service returned empty audio.");
            const responseChunk = Number(response.headers.get("x-veyro-speech-chunk"));
            const responseCount = Number(response.headers.get("x-veyro-speech-chunk-count"));
            if (responseChunk !== 0 || responseCount !== 1) {
                throw new Error("The voice service returned an invalid streamed speech segment.");
            }
            if (controller.signal.aborted || playbackOperationId !== thisOperation
                || operationId !== thisOperation || !isOpen() || !streamQueueActive) return null;
            const engine = String(response.headers.get("x-veyro-speech-engine") || "cloud-tts");
            if (activeSpeechEngine && activeSpeechEngine !== engine) {
                throw new Error("The voice service changed engines during one response.");
            }
            activeSpeechEngine = engine;
            if (sequence === 0) diagnostics.ttsModel = engine;
            const speechMetadata = speechResponseMetadata(response, engine);
            const buffer = await decodeCloudAudio(blob);
            if (controller.signal.aborted || playbackOperationId !== thisOperation
                || operationId !== thisOperation || !isOpen() || !streamQueueActive) return null;
            const url = URL.createObjectURL(blob);
            if (sequence === 0) {
                diagnostics.ttsObjectUrlReadyAt = performance.now();
                markTiming("t6", diagnostics.ttsObjectUrlReadyAt);
            }
            streamSegmentUrls.set(sequence, url);
            streamSegmentEngines.set(sequence, engine);
            if (buffer) streamSegmentBuffers.set(sequence, buffer);
            debugVoice("stream-tts-ready", { operationId: thisOperation, sequence, engine });
            voiceTrace("tts-ready", { sequence, engine });
            if (sequence === 0) voiceTrace("first-audio", { sequence, engine, mode: "fallback" });
            return { url, buffer, ...speechMetadata };
        }());
        streamSegmentFetches.set(sequence, fetching);
        try {
            return await fetching;
        } catch (error) {
            if (!controller.signal.aborted) streamSegmentFailures.set(sequence, error);
            throw error;
        } finally {
            if (ttsControllers.get(controllerKey) === controller) ttsControllers.delete(controllerKey);
            streamSegmentFetches.delete(sequence);
        }
    }

    function prefetchStreamWindow(thisOperation) {
        if (!streamQueueActive || streamQueueErrored || streamBrowserFallbackActive
            || playbackOperationId !== thisOperation) return;
        for (let sequence = streamNextPlaybackSequence; sequence <= streamNextPlaybackSequence + 1; sequence += 1) {
            if (!streamSegments.has(sequence)) continue;
            // Let sequence zero select the provider before requesting the next
            // segment so every request in this answer carries the same engine.
            if (sequence > streamNextPlaybackSequence && !activeSpeechEngine) continue;
            void fetchStreamSegment(sequence, thisOperation).then(function (audio) {
                if (sequence === streamNextPlaybackSequence + 1
                    && cloudAudioSources.has(`stream:${sequence - 1}`)) {
                    void scheduleStreamCloudAudio(sequence, audio, thisOperation);
                }
            }).catch(function (error) {
                if (error?.name !== "AbortError") debugVoice("stream-tts-prefetch-failed", { sequence, code: error?.code });
            });
        }
    }

    function showStreamPlaybackError(error, sequence) {
        if (!isOpen() || !streamQueueActive) return;
        abortTts();
        cancelBrowserSpeech();
        resetScheduledCloudAudio();
        stopLegacyAudio();
        activePlaybackEngine = null;
        streamPlayingSequence = null;
        streamRetrySequence = sequence;
        streamQueueErrored = true;
        retryMode = voiceFallbackMode() === "text_only" ? "listen" : "stream_tts";
        streamSegmentFetches = new Map();
        streamSegmentFailures = new Map();
        streamSegmentUrls.forEach(function (url) { URL.revokeObjectURL(url); });
        streamSegmentUrls = new Map();
        streamSegmentEngines = new Map();
        streamSegmentBuffers = new Map();
        voiceTrace("tts-error", {
            sequence,
            code: String(error?.code || error?.name || "tts_error"),
            httpStatus: Number(error?.httpStatus) || null,
            fallbackReasons: Array.isArray(error?.fallbackReasons) ? error.fallbackReasons : [],
        });
        if (voiceFallbackMode() === "text_only") {
            showError("Voice playback is unavailable. The complete answer is available in chat.", "listen");
            return;
        }
        if (startFinalSpeechFallback("stream_tts_error")) return;
        const message = `${error?.message || "Voice playback is unavailable."} Play / Retry`;
        setState(STATE.ERROR, { status: message });
    }

    function markScheduledAudioStarted(sequence, thisOperation, mode, audio) {
        if (playbackOperationId !== thisOperation || operationId !== thisOperation || !isOpen()) return;
        if (sessionController?.snapshot?.().audioOwner !== AUDIO_OWNERS.CLOUD_TTS) {
            voiceTrace("audio-owner-rejected", { owner: AUDIO_OWNERS.CLOUD_TTS, phase: "scheduled-playing" });
            resetScheduledCloudAudio();
            return;
        }
        activePlaybackEngine = audio.engine;
        currentSpeechChunk = sequence;
        if (mode === "stream") {
            streamPlayingSequence = sequence;
            streamPlayedSequences.add(sequence);
        }
        if (!playbackStarted) {
            playbackStarted = true;
            diagnostics.firstPlaybackAt = performance.now();
            diagnostics.timeToFirstPlaybackMs = Math.round(
                diagnostics.firstPlaybackAt - diagnostics.assistantReplyReadyAt
            );
        }
        if (!diagnostics.audiblePlaybackStartedAt) {
            diagnostics.audiblePlaybackStartedAt = performance.now();
            diagnostics.t14 = diagnostics.audiblePlaybackStartedAt;
            markTiming("t8", diagnostics.audiblePlaybackStartedAt);
            diagnostics.timeToAudibleMs = Math.round(
                diagnostics.audiblePlaybackStartedAt - diagnostics.assistantReplyReadyAt
            );
            reportVoicePerformance();
        }
        recordAudibleEngine("gemini", {
            model: audio.engine,
            provider: audio.provider,
            voiceProfile: audio.voiceProfile,
            providerVoice: audio.providerVoice,
            language: audio.language,
            providerStyleApplied: audio.providerStyleApplied,
            sequence,
            mode,
        });
        setState(STATE.SPEAKING, {
            speakerStatus: mode === "stream"
                ? `Playing part ${sequence + 1}`
                : speechChunkCount > 1
                ? `Playing part ${sequence + 1} of ${speechChunkCount}`
                : "Audio playing",
        });
        voiceTrace("playing", { sequence, mode, playback: "scheduled-web-audio" });
    }

    function handleScheduledStreamEnded(sequence, thisOperation) {
        if (!streamQueueActive || playbackOperationId !== thisOperation
            || operationId !== thisOperation || !isOpen()) return;
        debugVoice("stream-audio-ended", { operationId: thisOperation, sequence, scheduled: true });
        voiceTrace("playback-ended", { sequence, playback: "scheduled-web-audio" });
        streamNextPlaybackSequence = Math.max(streamNextPlaybackSequence, sequence + 1);
        if (cloudAudioSources.has(`stream:${sequence + 1}`)) {
            streamPlayingSequence = sequence + 1;
            prefetchStreamWindow(thisOperation);
            return;
        }
        streamPlayingSequence = null;
        activePlaybackEngine = null;
        maybeAdvanceStreamQueue(thisOperation);
    }

    async function scheduleStreamCloudAudio(sequence, audio, thisOperation) {
        if (!audio?.buffer || !streamQueueActive || playbackOperationId !== thisOperation
            || operationId !== thisOperation || !isOpen()) return false;
        return scheduleCloudAudioBuffer(audio, {
            mode: "stream",
            sequence,
            operationId: thisOperation,
            onStarted: function () {
                markScheduledAudioStarted(sequence, thisOperation, "stream", audio);
            },
            onEnded: function () {
                handleScheduledStreamEnded(sequence, thisOperation);
            },
        });
    }

    async function playStreamSegment(sequence, thisOperation) {
        if (!legacyAudio || !streamQueueActive || streamPlayingSequence !== null
            || sequence !== streamNextPlaybackSequence || !streamSegments.has(sequence)
            || playbackOperationId !== thisOperation || operationId !== thisOperation || !isOpen()) return false;
        streamRetrySequence = sequence;
        setState(STATE.TTS_LOADING, { status: sequence ? "Preparing the next spoken part…" : undefined });
        if (streamBrowserFallbackActive) {
            streamPlayingSequence = sequence;
            currentSpeechChunk = sequence;
            return playBrowserSpeechChunk({
                allowed: true,
                text: streamSegments.get(sequence).text,
                chunk: 0,
                chunkCount: 1,
            }, thisOperation, ["first_tts_deadline"], sequence);
        }
        try {
            const audio = await fetchStreamSegment(sequence, thisOperation);
            if (!audio || !streamQueueActive || streamPlayingSequence !== null
                || sequence !== streamNextPlaybackSequence || playbackOperationId !== thisOperation
                || operationId !== thisOperation || !isOpen()) return false;
            cancelBrowserSpeech();
            if (sessionController?.ownAudio(AUDIO_OWNERS.CLOUD_TTS) !== true) {
                voiceTrace("audio-owner-rejected", { owner: AUDIO_OWNERS.CLOUD_TTS, sequence });
                return false;
            }
            activePlaybackEngine = audio.engine;
            streamPlayingSequence = sequence;
            currentSpeechChunk = sequence;
            if (audio.buffer) {
                if (sequence === 0) {
                    diagnostics.audioPlayCalledAt = performance.now();
                    markTiming("t7", diagnostics.audioPlayCalledAt);
                }
                voiceTrace("play-request", { sequence, playback: "scheduled-web-audio" });
                if (await scheduleStreamCloudAudio(sequence, audio, thisOperation)) {
                    prefetchStreamWindow(thisOperation);
                    return true;
                }
            }
            legacyAudio.src = audio.url;
            legacyAudio.preload = "auto";
            legacyAudio.currentTime = 0;
            if (sequence === 0) {
                diagnostics.audioPlayCalledAt = performance.now();
                markTiming("t7", diagnostics.audioPlayCalledAt);
            }
            voiceTrace("play-request", { sequence });
            const playPromise = legacyAudio.play();
            if (playPromise?.then) await playPromise;
            if (!streamQueueActive || playbackOperationId !== thisOperation
                || operationId !== thisOperation || !isOpen()) return false;
            playbackStarted = true;
            setState(STATE.SPEAKING, { speakerStatus: `Playing part ${sequence + 1}` });
            prefetchStreamWindow(thisOperation);
            return true;
        } catch (error) {
            if (!streamQueueActive || playbackOperationId !== thisOperation
                || operationId !== thisOperation || !isOpen()) return false;
            if (error?.name === "NotAllowedError") {
                voiceTrace("autoplay-blocked", { sequence });
                streamPlayingSequence = sequence;
                setState(STATE.SPEAKING_PAUSED, {
                    status: "Voice is ready — tap Play to hear Veyro.",
                    speakerStatus: "Playback needs your tap",
                });
                return false;
            }
            recordSpeechFailure(error);
            if (error?.browserFallback?.allowed === true) {
                streamPlayingSequence = sequence;
                if (sequence === 0) {
                    streamBrowserFallbackActive = true;
                    diagnostics.ttsFallbackUsed = true;
                    diagnostics.ttsModel = "browser-speech-synthesis";
                }
                const started = playBrowserSpeechChunk(
                    error.browserFallback,
                    thisOperation,
                    error.fallbackReasons,
                    sequence,
                );
                if (started) return true;
            }
            showStreamPlaybackError(error, sequence);
            return false;
        }
    }

    function maybeAdvanceStreamQueue(thisOperation) {
        if (!streamQueueActive || playbackOperationId !== thisOperation || operationId !== thisOperation || !isOpen()) return;
        if (streamQueueErrored) return;
        if (streamPlayingSequence !== null) return;
        if (streamSegments.has(streamNextPlaybackSequence)) {
            prefetchStreamWindow(thisOperation);
            void playStreamSegment(streamNextPlaybackSequence, thisOperation);
            return;
        }
        if (!streamAiFinal) {
            setState(STATE.AI_THINKING, { status: "Veyro is continuing the response…" });
            return;
        }
        markTiming("t9");
        const expectedOperation = operationId;
        voiceTrace("response-ended", { operationId: expectedOperation, mode: "stream" });
        releasePlayback();
        scheduleRelisten(expectedOperation, "Response complete. Listening again…");
    }

    function handleStreamSegmentEnded(sequence, thisOperation) {
        if (!streamQueueActive || streamPlayingSequence !== sequence
            || playbackOperationId !== thisOperation || operationId !== thisOperation || !isOpen()) return;
        debugVoice("stream-audio-ended", { operationId: thisOperation, sequence });
        voiceTrace("playback-ended", { sequence });
        sessionController?.releaseAudio(
            activePlaybackEngine === "browser-speech-synthesis"
                ? AUDIO_OWNERS.BROWSER_SPEECH : AUDIO_OWNERS.CLOUD_TTS
        );
        streamPlayingSequence = null;
        activePlaybackEngine = null;
        streamNextPlaybackSequence = sequence + 1;
        maybeAdvanceStreamQueue(thisOperation);
    }

    function acceptStreamSpeakable(event) {
        const sequence = Number(event?.sequence);
        const text = String(event?.text || "").trim();
        if (!Number.isInteger(sequence) || sequence < 0 || !text || streamSeenSequences.has(sequence)) {
            voiceTrace("speakable-rejected", { sequence: Number.isInteger(sequence) ? sequence : null });
            return false;
        }
        const thisOperation = streamQueueActive ? playbackOperationId : beginStreamQueue();
        if (thisOperation === null || operationId !== thisOperation || !isOpen()) {
            voiceTrace("speakable-rejected", { sequence, reason: "stale_operation" });
            return false;
        }
        streamSeenSequences.add(sequence);
        streamSegments.set(sequence, { sequence, text });
        if (sequence === 0) markTiming("t5");
        voiceTrace("speakable", { sequence });
        if (sequence === 0) voiceTrace("early-path-success", { sequence });
        prefetchStreamWindow(thisOperation);
        maybeAdvanceStreamQueue(thisOperation);
        return true;
    }

    function streamOwnsAutomaticSpeech() {
        return streamQueueActive
            && !streamQueueErrored
            && streamSeenSequences.has(0)
            && streamTtsRequestedSequences.has(0);
    }

    function startFinalSpeechFallback(reason) {
        if (!isOpen() || finalFallbackStarted || !streamFinalReceived || !streamFinalReply
            || streamPlayedSequences.size > 0) return false;
        finalFallbackStarted = true;
        const reply = streamFinalReply;
        voiceTrace("final-fallback", { reason });
        const thisOperation = ++operationId;
        startBargeInMonitor(thisOperation);
        void requestWavSpeechAudio(reply, thisOperation, 0);
        return true;
    }

    async function fetchWavChunk(text, chunkIndex, thisOperation) {
        if (speechChunkUrls.has(chunkIndex)) {
            return {
                url: speechChunkUrls.get(chunkIndex),
                chunkCount: speechChunkCount,
                engine: speechChunkEngines.get(chunkIndex) || "cloud-tts",
                buffer: speechChunkBuffers.get(chunkIndex) || null,
            };
        }
        if (speechChunkFailures.has(chunkIndex)) throw speechChunkFailures.get(chunkIndex);
        if (speechChunkFetches.has(chunkIndex)) return speechChunkFetches.get(chunkIndex);

        const controller = new AbortController();
        const requestStartedAt = performance.now();
        if (chunkIndex === 0) {
            diagnostics.ttsRequestStartedAt = requestStartedAt;
        }
        voiceTrace("tts-request", { sequence: chunkIndex, mode: "complete" });
        debugVoice("tts-chunk-request", { operationId: thisOperation, chunk: chunkIndex });
        ttsControllers.set(chunkIndex, controller);
        const fetching = (async function () {
            const response = await fetch("/api/speech/synthesis", {
                method: "POST",
                headers: { "Content-Type": "application/json", "Accept": "audio/wav,audio/*" },
                body: JSON.stringify({
                    text,
                    chunk_index: chunkIndex,
                    voice_profile: activeVoiceProfile,
                    voice_engine: activeSpeechEngine || undefined,
                    correlation_id: diagnostics.correlationId || undefined,
                    speaking_style: SPEAKING_STYLE,
                }),
                signal: controller.signal,
            });
            if (chunkIndex === 0) {
                diagnostics.ttsHeadersReceivedAt = performance.now();
                recordServerTtsTiming(response);
                validateTtsCorrelation(response);
                voiceTrace("tts-headers-received", { sequence: chunkIndex, mode: "complete" });
            }
            if (!response.ok) throw await speechServiceError(response);
            const provider = String(response.headers.get("x-veyro-speech-provider") || "primary");
            const providerResultAt = performance.now();
            if (chunkIndex === 0) {
                diagnostics[provider === "secondary" ? "secondaryProviderResultAt" : "primaryProviderResultAt"] = providerResultAt;
                diagnostics.providerRequestMs = Math.round(providerResultAt - requestStartedAt);
            }
            const contentType = String(response.headers.get("content-type") || "").toLowerCase();
            if (!contentType.startsWith("audio/")) throw new Error("The voice service returned invalid audio.");
            const blob = await response.blob();
            if (chunkIndex === 0) {
                diagnostics.ttsBlobReadyAt = performance.now();
                voiceTrace("tts-blob-ready", { sequence: chunkIndex, mode: "complete" });
            }
            if (!blob || blob.size <= 44) throw new Error("The voice service returned empty audio.");
            const responseChunk = Number(response.headers.get("x-veyro-speech-chunk"));
            const responseCount = Number(response.headers.get("x-veyro-speech-chunk-count"));
            const engine = String(response.headers.get("x-veyro-speech-engine") || "cloud-tts");
            if (activeSpeechEngine && activeSpeechEngine !== engine) {
                throw new Error("The voice service changed engines during one response.");
            }
            activeSpeechEngine = engine;
            const speechMetadata = speechResponseMetadata(response, engine);
            const buffer = await decodeCloudAudio(blob);
            if (responseChunk !== chunkIndex || !Number.isInteger(responseCount) || responseCount <= chunkIndex) {
                throw new Error("The voice service returned an invalid speech sequence.");
            }
            if (controller.signal.aborted || playbackOperationId !== thisOperation
                || operationId !== thisOperation || !isOpen()) return null;
            const url = URL.createObjectURL(blob);
            if (chunkIndex === 0) diagnostics.ttsObjectUrlReadyAt = performance.now();
            speechChunkUrls.set(chunkIndex, url);
            speechChunkEngines.set(chunkIndex, engine);
            if (buffer) speechChunkBuffers.set(chunkIndex, buffer);
            speechChunkCount = responseCount;
            if (chunkIndex === 0) {
                diagnostics.firstPlayableWavReadyAt = performance.now();
                markTiming("t6", diagnostics.firstPlayableWavReadyAt);
                diagnostics.firstAudioChunkAt = diagnostics.firstPlayableWavReadyAt;
                diagnostics.timeToFirstAudioMs = Math.round(
                    diagnostics.firstPlayableWavReadyAt - diagnostics.assistantReplyReadyAt
                );
                diagnostics.chunkCount = responseCount;
                debugVoice("first-wav-ready", diagnosticSnapshot());
                voiceTrace("tts-ready", { sequence: chunkIndex, engine });
                voiceTrace("first-audio", { sequence: chunkIndex, engine, mode: "fallback" });
            }
            debugVoice("tts-provider-selected", { operationId: thisOperation, chunk: chunkIndex, engine });
            return { url, chunkCount: responseCount, buffer, ...speechMetadata };
        }());
        speechChunkFetches.set(chunkIndex, fetching);
        try {
            return await fetching;
        } catch (error) {
            if (!controller.signal.aborted) speechChunkFailures.set(chunkIndex, error);
            throw error;
        } finally {
            if (ttsControllers.get(chunkIndex) === controller) ttsControllers.delete(chunkIndex);
            speechChunkFetches.delete(chunkIndex);
        }
    }

    function showWavPlaybackError(error, chunkIndex) {
        if (!isOpen()) return;
        voiceTrace("tts-error", {
            sequence: chunkIndex,
            code: String(error?.code || error?.name || "tts_error"),
            httpStatus: Number(error?.httpStatus) || null,
            fallbackReasons: Array.isArray(error?.fallbackReasons) ? error.fallbackReasons : [],
        });
        const message = voiceFallbackMode() === "text_only"
            ? "Voice playback is unavailable. The complete answer is available in chat."
            : error?.code === "speech_synthesis_busy"
            ? error.message
            : `${error?.message || "Voice playback is unavailable."} Play / Retry`;
        releasePlayback();
        showError(message, voiceFallbackMode() === "text_only" ? "listen" : lastAssistantText ? "tts" : "listen", chunkIndex);
    }

    function prefetchWavChunk(text, chunkIndex, thisOperation) {
        if (chunkIndex >= speechChunkCount) return;
        void fetchWavChunk(text, chunkIndex, thisOperation).then(function (audio) {
            if (cloudAudioSources.has(`complete:${chunkIndex - 1}`)) {
                void scheduleCompleteCloudAudio(chunkIndex, audio, thisOperation);
            }
        }).catch(function (error) {
            if (error?.name !== "AbortError") debugVoice("wav-prefetch-failed", { chunk: chunkIndex, code: error?.code });
        });
    }

    function handleScheduledCompleteEnded(chunkIndex, thisOperation) {
        if (playbackOperationId !== thisOperation || operationId !== thisOperation || !isOpen()) return;
        debugVoice("audio-ended", { operationId: thisOperation, chunk: chunkIndex, scheduled: true });
        voiceTrace("playback-ended", {
            sequence: chunkIndex,
            mode: "complete",
            playback: "scheduled-web-audio",
        });
        const nextChunk = chunkIndex + 1;
        if (nextChunk < speechChunkCount) {
            currentSpeechChunk = nextChunk;
            if (cloudAudioSources.has(`complete:${nextChunk}`)) {
                prefetchWavChunk(lastAssistantText, nextChunk + 1, thisOperation);
            } else {
                void playWavChunk(lastAssistantText, nextChunk, thisOperation);
            }
            return;
        }
        finishWavPlayback(thisOperation);
    }

    async function scheduleCompleteCloudAudio(chunkIndex, audio, thisOperation) {
        if (!audio?.buffer || playbackOperationId !== thisOperation
            || operationId !== thisOperation || !isOpen()) return false;
        return scheduleCloudAudioBuffer(audio, {
            mode: "complete",
            sequence: chunkIndex,
            operationId: thisOperation,
            onStarted: function () {
                markScheduledAudioStarted(chunkIndex, thisOperation, "complete", audio);
            },
            onEnded: function () {
                handleScheduledCompleteEnded(chunkIndex, thisOperation);
            },
        });
    }

    async function playWavChunk(text, chunkIndex, thisOperation) {
        if (!legacyAudio || playbackOperationId !== thisOperation || operationId !== thisOperation || !isOpen()) return false;
        retryStartChunk = chunkIndex;
        currentSpeechChunk = chunkIndex;
        setState(STATE.TTS_LOADING, { status: chunkIndex ? "Preparing the next spoken part…" : undefined });
        try {
            const audio = await fetchWavChunk(text, chunkIndex, thisOperation);
            if (!audio || playbackOperationId !== thisOperation || operationId !== thisOperation || !isOpen()) return false;
            cancelBrowserSpeech();
            if (sessionController?.ownAudio(AUDIO_OWNERS.CLOUD_TTS) !== true) {
                voiceTrace("audio-owner-rejected", { owner: AUDIO_OWNERS.CLOUD_TTS, sequence: chunkIndex });
                return false;
            }
            activePlaybackEngine = audio.engine;
            diagnostics.engine = audio.engine;
            if (audio.buffer) {
                diagnostics.audioPlayCalledAt = performance.now();
                markTiming("t7", diagnostics.audioPlayCalledAt);
                voiceTrace("play-request", {
                    sequence: chunkIndex,
                    mode: "complete",
                    playback: "scheduled-web-audio",
                });
                if (await scheduleCompleteCloudAudio(chunkIndex, audio, thisOperation)) {
                    prefetchWavChunk(text, chunkIndex + 1, thisOperation);
                    return true;
                }
            }
            legacyAudio.src = audio.url;
            legacyAudio.preload = "auto";
            legacyAudio.currentTime = 0;
            diagnostics.audioPlayCalledAt = performance.now();
            markTiming("t7", diagnostics.audioPlayCalledAt);
            voiceTrace("play-request", { sequence: chunkIndex, mode: "complete" });
            debugVoice("audio-play-called", diagnosticSnapshot());
            const playPromise = legacyAudio.play();
            if (playPromise?.then) await playPromise;
            if (playbackOperationId !== thisOperation || operationId !== thisOperation || !isOpen()) return false;
            if (!playbackStarted) {
                playbackStarted = true;
                diagnostics.firstPlaybackAt = performance.now();
                diagnostics.timeToFirstPlaybackMs = Math.round(
                    diagnostics.firstPlaybackAt - diagnostics.assistantReplyReadyAt
                );
                debugVoice("first-html-audio-playback", diagnosticSnapshot());
            }
            setState(STATE.SPEAKING, {
                speakerStatus: speechChunkCount > 1 ? `Playing part ${chunkIndex + 1} of ${speechChunkCount}` : "Audio playing",
            });
            prefetchWavChunk(text, chunkIndex + 1, thisOperation);
            return true;
        } catch (error) {
            if (playbackOperationId !== thisOperation || operationId !== thisOperation || !isOpen()) return false;
            if (error?.name === "NotAllowedError") {
                voiceTrace("autoplay-blocked", { sequence: chunkIndex, mode: "complete" });
                setState(STATE.SPEAKING_PAUSED, {
                    status: "Voice is ready — tap Play to hear Veyro.",
                    speakerStatus: "Playback needs your tap",
                });
                return false;
            }
            recordSpeechFailure(error);
            if (error?.browserFallback?.allowed === true) {
                const started = playBrowserSpeechChunk(
                    error.browserFallback,
                    thisOperation,
                    error.fallbackReasons,
                );
                if (started) return true;
                diagnostics.browserFailure = "browser_unavailable";
                debugVoice("tts-browser-fallback-unavailable", {
                    operationId: thisOperation,
                    chunk: chunkIndex,
                    fallbackReasons: error.fallbackReasons,
                });
            }
            activePlaybackEngine = null;
            showWavPlaybackError(error, chunkIndex);
            return false;
        }
    }

    async function requestWavSpeechAudio(text, thisOperation, startChunk = 0) {
        releasePlayback();
        playbackOperationId = thisOperation;
        activeVoiceProfile = voiceProfile();
        retryStartChunk = startChunk;
        currentSpeechChunk = startChunk;
        diagnostics.ttsRequestAt = performance.now();
        debugVoice("tts-request-started", diagnosticSnapshot());
        return playWavChunk(text, startChunk, thisOperation);
    }

    function finishWavPlayback(thisOperation) {
        if (!isOpen() || operationId !== thisOperation || playbackOperationId !== thisOperation) return;
        diagnostics.finalEndedAt = performance.now();
        markTiming("t9", diagnostics.finalEndedAt);
        debugVoice("playback-final-ended", diagnosticSnapshot());
        voiceTrace("response-ended", { operationId: thisOperation, mode: "complete" });
        playbackOperationId = null;
        abortTts();
        sessionController?.releaseAudio(AUDIO_OWNERS.CLOUD_TTS);
        activePlaybackEngine = null;
        cancelBrowserSpeech();
        playbackStarted = false;
        scheduleRelisten(operationId, "Response complete. Listening again…");
    }

    function handleWavEnded() {
        const thisOperation = playbackOperationId;
        if (thisOperation === null || operationId !== thisOperation || currentState !== STATE.SPEAKING
            || activePlaybackEngine === "browser-speech-synthesis" || !isOpen()) return;
        if (streamQueueActive && streamPlayingSequence !== null) {
            handleStreamSegmentEnded(streamPlayingSequence, thisOperation);
            return;
        }
        const nextChunk = currentSpeechChunk + 1;
        debugVoice("audio-ended", { operationId: thisOperation, chunk: currentSpeechChunk });
        voiceTrace("playback-ended", { sequence: currentSpeechChunk, mode: "complete" });
        sessionController?.releaseAudio(AUDIO_OWNERS.CLOUD_TTS);
        activePlaybackEngine = null;
        if (nextChunk < speechChunkCount) {
            void playWavChunk(lastAssistantText, nextChunk, thisOperation);
            return;
        }
        finishWavPlayback(thisOperation);
    }

    function handleWavPlaying() {
        if (playbackOperationId === null || operationId !== playbackOperationId
            || activePlaybackEngine === "browser-speech-synthesis" || !isOpen()) return;
        if (streamQueueActive && streamPlayingSequence !== null) {
            streamPlayedSequences.add(streamPlayingSequence);
        }
        if (sessionController?.snapshot?.().audioOwner !== AUDIO_OWNERS.CLOUD_TTS) {
            legacyAudio.pause();
            voiceTrace("audio-owner-rejected", { owner: AUDIO_OWNERS.CLOUD_TTS, phase: "playing" });
            return;
        }
        if (!diagnostics.audiblePlaybackStartedAt) {
            diagnostics.audiblePlaybackStartedAt = performance.now();
            diagnostics.t14 = diagnostics.audiblePlaybackStartedAt;
            markTiming("t8", diagnostics.audiblePlaybackStartedAt);
            diagnostics.timeToAudibleMs = Math.round(
                diagnostics.audiblePlaybackStartedAt - diagnostics.assistantReplyReadyAt
            );
            debugVoice("audible-playback-started", diagnosticSnapshot());
            reportVoicePerformance();
            voiceTrace("playing", {
                sequence: streamQueueActive && streamPlayingSequence !== null
                    ? streamPlayingSequence
                    : currentSpeechChunk,
            });
        }
        recordAudibleEngine("gemini", {
            model: activePlaybackEngine || activeSpeechEngine || diagnostics.ttsModel,
            provider: diagnostics.ttsProvider,
            voiceProfile: diagnostics.ttsVoiceProfile || activeVoiceProfile,
            providerVoice: diagnostics.ttsProviderVoice,
            language: diagnostics.ttsLanguage,
            providerStyleApplied: diagnostics.ttsProviderStyleApplied === true,
            sequence: streamQueueActive && streamPlayingSequence !== null
                ? streamPlayingSequence : currentSpeechChunk,
            mode: streamQueueActive ? "stream" : "complete",
        });
    }

    function handleWavError() {
        if (playbackOperationId === null || !isOpen()
            || activePlaybackEngine === "browser-speech-synthesis"
            || ![STATE.TTS_LOADING, STATE.SPEAKING].includes(currentState)) return;
        const error = new Error("The browser could not play the generated voice.");
        if (streamQueueActive && streamPlayingSequence !== null) showStreamPlaybackError(error, streamPlayingSequence);
        else showWavPlaybackError(error, currentSpeechChunk);
    }

    async function resumeAudio() {
        if (currentState !== STATE.SPEAKING_PAUSED) return false;
        if (sessionController?.usesRealtime?.()) {
            sessionController.resumeOutput();
            setState(STATE.SPEAKING, { speakerStatus: "Realtime audio playing" });
            return true;
        }
        if (activePlaybackEngine === "browser-speech-synthesis" && browserUtterance) {
            if (sessionController?.snapshot?.().audioOwner !== AUDIO_OWNERS.BROWSER_SPEECH) return false;
            try {
                window.speechSynthesis.resume();
                if (!isOpen() || playbackOperationId !== operationId) return false;
                setState(STATE.SPEAKING, {
                    speakerStatus: streamQueueActive
                        ? `Speaking part ${currentSpeechChunk + 1}`
                        : speechChunkCount > 1
                        ? `Speaking part ${currentSpeechChunk + 1} of ${speechChunkCount}`
                        : "Device speech playing",
                });
                return true;
            } catch (error) {
                showWavPlaybackError(error, currentSpeechChunk);
                return false;
            }
        }
        if (!legacyAudio) return false;
        if (sessionController?.snapshot?.().audioOwner !== AUDIO_OWNERS.CLOUD_TTS) return false;
        try {
            if (cloudAudioSources.size) {
                if (cloudAudioPausePromise) await cloudAudioPausePromise;
                cloudAudioPausePromise = null;
                if (cloudAudioContext?.state !== "running") await cloudAudioContext?.resume();
                if (!isOpen() || playbackOperationId !== operationId) return false;
                cloudAudioSources.forEach(function (entry) {
                    if (entry.startAt <= cloudAudioContext.currentTime + 0.05) entry.notifyStarted?.();
                });
                startCloudAudioMonitor(cloudAudioGeneration);
                setState(STATE.SPEAKING, {
                    speakerStatus: streamQueueActive
                        ? `Playing part ${currentSpeechChunk + 1}`
                        : speechChunkCount > 1
                        ? `Playing part ${currentSpeechChunk + 1} of ${speechChunkCount}`
                        : "Audio playing",
                });
                return true;
            }
            const playPromise = legacyAudio.play();
            if (playPromise?.then) await playPromise;
            if (!isOpen() || playbackOperationId !== operationId) return false;
            setState(STATE.SPEAKING, {
                speakerStatus: streamQueueActive
                    ? `Playing part ${currentSpeechChunk + 1}`
                    : speechChunkCount > 1 ? `Playing part ${currentSpeechChunk + 1} of ${speechChunkCount}` : "Audio playing",
            });
            if (streamQueueActive) prefetchStreamWindow(operationId);
            else prefetchWavChunk(lastAssistantText, currentSpeechChunk + 1, operationId);
            return true;
        } catch (error) {
            showWavPlaybackError(error, currentSpeechChunk);
            return false;
        }
    }

    function pauseAudio() {
        if (currentState !== STATE.SPEAKING) return false;
        if (sessionController?.usesRealtime?.()) {
            sessionController.pauseOutput();
            setState(STATE.SPEAKING_PAUSED);
            return true;
        }
        if (activePlaybackEngine === "browser-speech-synthesis" && browserUtterance) {
            window.speechSynthesis.pause();
            if (isOpen() && playbackOperationId === operationId) setState(STATE.SPEAKING_PAUSED);
            return true;
        }
        if (!legacyAudio) return false;
        if (cloudAudioSources.size && cloudAudioContext?.state === "running") {
            cloudAudioPausePromise = cloudAudioContext.suspend().catch(function () {});
            if (isOpen() && playbackOperationId === operationId) setState(STATE.SPEAKING_PAUSED);
            return true;
        }
        legacyAudio.pause();
        if (isOpen() && playbackOperationId === operationId) setState(STATE.SPEAKING_PAUSED);
        return true;
    }

    function toggleMute() {
        if (!isOpen()) return false;
        voiceMuted = !voiceMuted;
        sessionController?.setMuted(voiceMuted);
        window.VeyroSpeechToText?.setMuted?.(voiceMuted);
        if (voiceMuted) {
            clearBargeInMonitor();
            if (currentState === STATE.LISTENING && ownsSpeechSession) {
                clearVad();
                window.VeyroSpeechToText?.pause?.();
                setState(STATE.READY, { status: "Microphone muted. Unmute to continue." });
            } else {
                setState(currentState, { status: "Microphone muted." });
            }
            voiceTrace("microphone-muted");
            return true;
        }
        voiceTrace("microphone-unmuted");
        if (sessionController?.usesRealtime?.()) {
            setState(STATE.LISTENING, { status: "Realtime conversation is ready. Speak naturally." });
            return true;
        }
        if (ownsSpeechSession && window.VeyroSpeechToText?.state?.() === "paused") {
            window.VeyroSpeechToText.resume?.();
            return true;
        }
        if ([STATE.AI_THINKING, STATE.TTS_LOADING, STATE.SPEAKING].includes(currentState)) {
            startBargeInMonitor(operationId);
            setState(currentState);
            return true;
        }
        scheduleRelisten(operationId, "Microphone ready. Listening again…");
        return true;
    }

    function stopAudio() {
        if (!isOpen() || [STATE.CLOSED, STATE.READY, STATE.SPEAKING_STOPPED].includes(currentState)) return false;
        if (sessionController?.usesRealtime?.()) {
            sessionController.interrupt();
            setState(STATE.LISTENING, { status: "Response stopped. Realtime listening remains active." });
            return true;
        }
        abortOwnedAsk("stop");
        activeAskRequestId = null;
        operationId += 1;
        clearVad();
        clearBargeInMonitor();
        releasePlayback();
        if (ownsSpeechSession || window.VeyroSpeechToText?.hasRetainedMicrophone?.()) {
            window.VeyroSpeechToText?.cancel?.();
        }
        ownsSpeechSession = false;
        setState(STATE.SPEAKING_STOPPED);
        scheduleRelisten(operationId, "Playback stopped. Listening again…");
        return true;
    }

    function retry() {
        if (currentState !== STATE.ERROR) return false;
        if (retryMode === "chat") return close();
        if (retryMode === "tts" && lastAssistantText) {
            const thisOperation = ++operationId;
            void requestWavSpeechAudio(lastAssistantText, thisOperation, retryStartChunk);
            return true;
        }
        if (retryMode === "stream_tts" && streamQueueActive && streamRetrySequence !== null) {
            streamNextPlaybackSequence = streamRetrySequence;
            streamPlayingSequence = null;
            streamSegmentFailures = new Map();
            streamQueueErrored = false;
            retryMode = "listen";
            maybeAdvanceStreamQueue(playbackOperationId);
            return true;
        }
        scheduleRelisten(operationId, "Continuing the conversation…");
        return true;
    }

    recordButton.addEventListener("click", function () {
        if (currentState === STATE.LISTENING) finishRecording("manual");
        else void startRecording();
    });
    minimizeButton?.addEventListener("click", minimize);
    closeButton?.addEventListener("click", close);
    miniExpand?.addEventListener("click", expand);
    miniClose?.addEventListener("click", close);
    miniPlayback?.addEventListener("click", function () {
        if (currentState === STATE.SPEAKING_PAUSED) void resumeAudio();
        else if (currentState === STATE.SPEAKING) pauseAudio();
    });
    dragHandle?.addEventListener("pointerdown", beginDrag);
    dragHandle?.addEventListener("pointermove", moveDrag);
    dragHandle?.addEventListener("pointerup", endDrag);
    dragHandle?.addEventListener("pointercancel", cancelDrag);
    dragHandle?.addEventListener("keydown", function (event) {
        if (["Enter", " "].includes(event.key)) {
            event.preventDefault();
            minimize();
        }
    });
    pauseButton?.addEventListener("click", function () { void pauseAudio(); });
    resumeButton?.addEventListener("click", function () { void resumeAudio(); });
    muteButton?.addEventListener("click", toggleMute);
    stopButton?.addEventListener("click", stopAudio);
    retryButton?.addEventListener("click", retry);
    legacyAudio?.addEventListener("ended", handleWavEnded);
    legacyAudio?.addEventListener("playing", handleWavPlaying);
    legacyAudio?.addEventListener("error", handleWavError);
    document.addEventListener("veyro:speech-level", handleSpeechLevel);
    document.addEventListener("veyro:voice-input-level", function (event) {
        const snapshot = sessionController?.snapshot?.();
        if (!isOpen() || event.detail?.sessionId !== snapshot?.sessionId) return;
        const level = Number(event.detail?.level);
        if (currentVoiceOrbVisual === "listening" && Number.isFinite(level) && level >= 0) {
            voiceOrbRenderer?.setInputLevel(level);
        }
    });
    document.addEventListener("veyro:voice-output-level", function (event) {
        const snapshot = sessionController?.snapshot?.();
        if (!isOpen() || event.detail?.sessionId !== snapshot?.sessionId) return;
        const level = Number(event.detail?.level);
        if (Number.isFinite(level) && level >= 0) voiceOrbRenderer?.setOutputLevel(level);
    });

    document.addEventListener("veyro:realtime-voice-event", function (event) {
        if (!isOpen() || !sessionController?.usesRealtime?.()) return;
        const detail = event.detail || {};
        if (detail.sessionId !== sessionController.snapshot().sessionId) return;
        const sessionStates = window.VeyroVoiceSession?.states;
        if (detail.type === "speech-started") {
            setState(STATE.LISTENING, { label: "Listening", status: "Hearing you…" });
            sessionController.transition(sessionStates.USER_SPEAKING);
            transcriptText.textContent = SPEECH_PLACEHOLDER;
        } else if (detail.type === "speech-stopped") {
            setState(STATE.PROCESSING_SPEECH, { label: "Veyro is responding", status: "Realtime response starting…" });
        } else if (detail.type === "response-started") {
            sessionController.beginResponse(detail.responseId);
            setState(STATE.AI_THINKING, { status: "Realtime response is starting…" });
        } else if (["user-transcript-partial", "user-transcript-final"].includes(detail.type)) {
            const transcript = String(detail.transcript || "").trim();
            if (transcript) transcriptText.textContent = transcript;
            sessionController.addTranscript({ role: "user", final: detail.type.endsWith("final"), text: transcript });
        } else if (["assistant-transcript-partial", "assistant-transcript-final"].includes(detail.type)) {
            const transcript = String(detail.transcript || "").trim();
            if (transcript) transcriptText.textContent = transcript;
            sessionController.addTranscript({ role: "assistant", final: detail.type.endsWith("final"), text: transcript });
        } else if (detail.type === "session-ready") {
            realtimeSpeechModel = String(detail.model || "openai-realtime");
            realtimeSpeechVoice = String(detail.voice || activeVoiceProfile);
            engineDiagnostics.status = "ready";
            engineDiagnostics.activeEngine = "realtime";
            engineDiagnostics.model = realtimeSpeechModel;
            engineDiagnostics.provider = "openai-realtime";
            engineDiagnostics.providerVoice = realtimeSpeechVoice;
            publishEngineDiagnostics();
        } else if (detail.type === "playing") {
            recordAudibleEngine("realtime", {
                model: realtimeSpeechModel || "openai-realtime",
                provider: "openai-realtime",
                voiceProfile: activeVoiceProfile,
                providerVoice: realtimeSpeechVoice || activeVoiceProfile,
                sequence: 0,
                mode: "realtime",
            });
            setState(STATE.SPEAKING, { speakerStatus: "Realtime audio playing" });
        } else if (detail.type === "output-complete") {
            if (voiceMuted) {
                setState(STATE.READY, { status: "Microphone muted. Unmute to continue." });
            } else {
                setState(STATE.LISTENING, {
                    label: "Listening",
                    status: "Realtime conversation is ready. Speak naturally.",
                });
            }
        } else if (detail.type === "interrupted") {
            setState(STATE.LISTENING, { label: "Listening", status: "Interruption heard. Keep speaking." });
            sessionController.transition(sessionStates.USER_SPEAKING);
        } else if (detail.type === "disconnected") {
            void sessionController.handleTransportFailure();
        }
    });

    document.addEventListener("veyro:voice-session-fallback", function (event) {
        if (!isOpen() || event.detail?.sessionId !== sessionController?.snapshot?.().sessionId) return;
        ownsSpeechSession = false;
        setState(STATE.READY, { status: "Realtime unavailable. Starting standard Voice Mode…" });
        void startRecording();
    });

    overlay.addEventListener("click", function (event) {
        if (event.target === overlay) minimize();
    });
    document.addEventListener("keydown", function (event) {
        if (!isExpanded()) return;
        if (event.key === "Escape") {
            event.preventDefault();
            minimize();
            return;
        }
        if (event.key !== "Tab") return;
        const focusable = Array.from(panel.querySelectorAll("button:not([hidden]):not(:disabled), [href], [tabindex]:not([tabindex='-1'])"));
        if (!focusable.length) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    });

    document.addEventListener("veyro:speech-statechange", function (event) {
        if (!isOpen() || !ownsSpeechSession) return;
        const speechState = event.detail?.state;
        if (speechState === "listening") {
            if (Number.isFinite(diagnostics.t9)) {
                markTiming("t10");
                debugVoice("voice-turn-complete", diagnosticSnapshot());
            }
            diagnostics = { listeningStartedAt: performance.now() };
            setState(STATE.LISTENING);
            startVad(operationId);
            voiceTrace("listening", { operationId });
        } else if (["finalizing", "processing"].includes(speechState)) {
            clearVad();
            setState(STATE.PROCESSING_SPEECH);
        } else if (speechState === "paused") {
            clearVad();
            setState(STATE.LISTENING, { status: "Recording paused." });
        } else if (speechState === "error") {
            const heardSpeech = Boolean(vadSession && vadSession.speechStartedAt !== null);
            const errorCode = String(event.detail?.errorCode || "speech_error");
            const errorMessage = String(event.detail?.message || "Speech recognition failed.");
            const recoverableCaptureErrors = new Set([
                "recording_too_short", "empty_audio", "empty_transcript",
                "transcription_provider_error", "transcription_failed",
            ]);
            debugVoice("speech-error", {
                operationId,
                errorCode,
                httpStatus: event.detail?.httpStatus || null,
                heardSpeech,
            });
            clearVad();
            ownsSpeechSession = false;
            if (!heardSpeech || recoverableCaptureErrors.has(errorCode)) {
                scheduleRelisten(operationId, `${errorMessage} Listening again…`);
            } else showError("Speech recognition failed. Check microphone permission and try again.");
        }
    });

    document.addEventListener("veyro:speech-interim", function (event) {
        if (!isOpen() || !ownsSpeechSession || currentState !== STATE.LISTENING) return;
        const transcript = String(event.detail?.transcript || "").trim();
        if (vadSession && vadSession.operationId === operationId) {
            const authoritative = event.detail?.authoritative === true;
            if (vadSession.transcript !== transcript || vadSession.transcriptAuthoritative !== authoritative) {
                vadSession.transcriptUpdatedAt = performance.now();
            }
            vadSession.transcript = transcript;
            vadSession.transcriptAuthoritative = authoritative;
        }
        transcriptText.textContent = transcript || SPEECH_PLACEHOLDER;
        if (transcript) sessionController?.addTranscript({ role: "user", final: false, text: transcript });
    });

    document.addEventListener("veyro:speech-transcript", function (event) {
        if (!isOpen() || !ownsSpeechSession) return;
        const transcript = String(event.detail?.transcript || "").trim();
        const composerText = String(event.detail?.composerText || transcript).trim();
        clearVad();
        ownsSpeechSession = false;
        if (!transcript || !composerText) {
            scheduleRelisten(operationId, "No speech heard. Listening again…");
            return;
        }
        transcriptText.textContent = transcript;
        voiceTrace("transcript-final");
        sessionController?.addTranscript({ role: "user", final: true, text: transcript });
        markTiming("t2");
        awaitingAskMessage = composerText;
        setState(STATE.TRANSCRIPT_READY);
        startBargeInMonitor(operationId);
        queueMicrotask(function () {
            if (isOpen() && currentState === STATE.TRANSCRIPT_READY && awaitingAskMessage) {
                showError("The transcript was ready, but the message could not be sent.", "chat");
            }
        });
    });

    document.addEventListener("veyro:ask-start", function (event) {
        if (!isOpen() || !awaitingAskMessage) return;
        const message = String(event.detail?.message || "").trim();
        if (message !== awaitingAskMessage) return;
        activeAskRequestId = event.detail?.requestId;
        resetEngineDiagnostics();
        diagnostics.correlationId = String(event.detail?.correlationId || "").slice(0, 96) || null;
        awaitingAskMessage = "";
        voiceTurnSubmitted = true;
        debugVoice("ask-start", { operationId, requestId: activeAskRequestId });
        voiceTrace("ask-stream-start", { requestId: activeAskRequestId });
        voiceTrace("response-start", { requestId: activeAskRequestId, mode: "fallback" });
        sessionController?.beginResponse(activeAskRequestId);
        markTiming("t3");
        setState(STATE.AI_THINKING);
        scheduleThinkingAcknowledgement(operationId, message);
    });

    document.addEventListener("veyro:ask-stream-event", function (event) {
        if (!isOpen() || activeAskRequestId === null || event.detail?.requestId !== activeAskRequestId) {
            voiceTrace("stale-event", { type: String(event.detail?.event?.type || "unknown") });
            return;
        }
        const streamEvent = event.detail?.event || {};
        if (streamEvent.type === "accepted") {
            const acceptedCorrelation = String(streamEvent.correlation_id || "").slice(0, 96) || null;
            if (diagnostics.correlationId && acceptedCorrelation !== diagnostics.correlationId) {
                voiceTrace("stale-event", { type: "accepted-correlation-mismatch" });
                abortOwnedAsk("correlation-mismatch");
                releasePlayback();
                showError("The voice response could not be matched to this turn.", "chat");
                return;
            }
            diagnostics.correlationId = acceptedCorrelation || diagnostics.correlationId;
            diagnostics.turnId = diagnostics.correlationId || activeAskRequestId;
            diagnostics.requestPreparationMs = Number(streamEvent.request_preparation_ms) || 0;
            diagnostics.requestTransitMs = Math.max(
                0,
                Math.round(performance.now() - diagnostics.t3 - diagnostics.requestPreparationMs),
            );
            voiceTrace("accepted", { requestId: activeAskRequestId });
            return;
        }
        if (streamEvent.type === "provider_started") {
            diagnostics.aiProvider = String(streamEvent.provider || "unknown");
            diagnostics.aiModel = String(streamEvent.model || "unknown");
            diagnostics.aiAttempts = Number(streamEvent.attempt) || 1;
            voiceTrace("provider-started", {
                provider: diagnostics.aiProvider,
                model: diagnostics.aiModel,
                attempt: diagnostics.aiAttempts,
            });
            return;
        }
        if (streamEvent.type === "content_started") {
            cancelThinkingAcknowledgement();
            diagnostics.aiProvider = String(streamEvent.provider || diagnostics.aiProvider || "unknown");
            diagnostics.aiModel = String(streamEvent.model || diagnostics.aiModel || "unknown");
            diagnostics.aiAttempts = Number(streamEvent.provider_attempts) || diagnostics.aiAttempts || 1;
            diagnostics.aiFallbackUsed = streamEvent.provider_fallback_used === true;
            diagnostics.aiTtftMs = Number(streamEvent.ai_ttft_ms) || null;
            voiceTrace("first-content");
            markTiming("t4");
            return;
        }
        if (streamEvent.type === "speakable") {
            diagnostics.speakableServerMs = Number(streamEvent.speakable_after_first_content_ms) || 0;
            diagnostics.speakableBrowserReceivedAt = performance.now();
            acceptStreamSpeakable(streamEvent);
            return;
        }
        if (streamEvent.type === "error") {
            cancelThinkingAcknowledgement();
            diagnostics.streamErrorCode = String(streamEvent.error_code || "voice_stream_failed");
            diagnostics.aiProvider = String(streamEvent.provider || diagnostics.aiProvider || "unknown");
            diagnostics.aiModel = String(streamEvent.model || diagnostics.aiModel || "unknown");
            diagnostics.aiAttempts = Number(streamEvent.provider_attempts) || diagnostics.aiAttempts || 1;
            debugVoice("ask-stream-error", diagnosticSnapshot());
            voiceTrace("stream-error", { code: diagnostics.streamErrorCode });
        }
    });

    document.addEventListener("veyro:ask-finished", function (event) {
        if (!isOpen() || activeAskRequestId === null || event.detail?.requestId !== activeAskRequestId) return;
        activeAskRequestId = null;
        cancelThinkingAcknowledgement();
        debugVoice("ask-finished", { operationId, success: event.detail?.success === true });
        if (!event.detail?.success) {
            voiceTrace("stream-error", { code: "ask_failed" });
            releasePlayback();
            showError("Veyro could not complete that response. Return to chat to retry the message.", "chat");
            return;
        }
        const reply = String(event.detail?.reply || "").trim();
        if (!reply) {
            showError("Veyro returned no text to speak.");
            return;
        }
        lastAssistantText = reply;
        sessionController?.addTranscript({ role: "assistant", final: true, text: reply });
        streamFinalReceived = true;
        streamFinalReply = reply;
        retryMode = "tts";
        retryStartChunk = 0;
        diagnostics.assistantReplyReadyAt = performance.now();
        diagnostics.replyReadyAt = diagnostics.assistantReplyReadyAt;
        diagnostics.aiFinalAt = diagnostics.assistantReplyReadyAt;
        if (event.detail?.voiceStreamFallback) {
            diagnostics.optionBFallbackReason = String(event.detail.voiceStreamFallback);
            voiceTrace("fallback-option-b", { reason: diagnostics.optionBFallbackReason });
        }
        debugVoice("reply-ready", diagnosticSnapshot());
        voiceTrace("stream-final", {
            streamedSpeechClaimed: event.detail?.voiceStreamedSpeech === true,
            streamOwnsSpeech: streamOwnsAutomaticSpeech(),
        });
        if (event.detail?.voiceStreamedSpeech === true && streamOwnsAutomaticSpeech()) {
            streamAiFinal = true;
            retryMode = "listen";
            maybeAdvanceStreamQueue(playbackOperationId);
            return;
        }
        if (streamPlayedSequences.size > 0) {
            streamAiFinal = true;
            maybeAdvanceStreamQueue(playbackOperationId);
            return;
        }
        if (!startFinalSpeechFallback(
            event.detail?.voiceStreamedSpeech === true ? "stream_not_playable" : "no_speakable_segment"
        )) {
            showError("Veyro could not start the final voice reply.", "tts");
        }
    });

    window.visualViewport?.addEventListener("resize", updateViewportHeight);
    window.addEventListener("pagehide", function () {
        if (isOpen()) close();
        voiceOrbRenderer?.destroy();
        voiceOrbRenderer = null;
    });

    window.VeyroVoiceMode = Object.freeze({
        open,
        close,
        pause: pauseAudio,
        resume: resumeAudio,
        stop: stopAudio,
        mute: function () { return voiceMuted ? true : toggleMute(); },
        unmute: function () { return voiceMuted ? toggleMute() : true; },
        isMuted: function () { return voiceMuted; },
        minimize,
        expand,
        ownsPendingMessage: function (message) {
            return isOpen()
                && currentState === STATE.TRANSCRIPT_READY
                && Boolean(awaitingAskMessage)
                && String(message || "").trim() === awaitingAskMessage;
        },
        state: function () { return currentState; },
        presentation: function () { return presentationState; },
        states: STATE,
        presentations: PRESENTATION,
    });
    window.VeyroVoiceDiagnostics = Object.freeze({
        snapshot: diagnosticSnapshot,
        engine: engineDiagnosticSnapshot,
        session: function () { return sessionController?.snapshot?.() || null; },
        orb: function () { return voiceOrbRenderer?.snapshot?.() || null; },
        cloudAudio: function () {
            return {
                contextState: cloudAudioContext?.state || "unavailable",
                generation: cloudAudioGeneration,
                scheduledUntil: cloudAudioScheduledUntil,
                sources: Array.from(cloudAudioSources, function ([key, entry]) {
                    return { key, startAt: entry.startAt, endAt: entry.endAt };
                }),
            };
        },
    });
}());
