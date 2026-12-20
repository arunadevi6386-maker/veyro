/* Voice session lifecycle shared by realtime adapters and the existing pipeline. */
(function () {
    "use strict";

    const STATES = Object.freeze({
        IDLE: "idle",
        CONNECTING: "connecting",
        LISTENING: "listening",
        USER_SPEAKING: "user_speaking",
        PROCESSING: "processing",
        AI_SPEAKING: "ai_speaking",
        INTERRUPTING: "interrupting",
        RECONNECTING: "reconnecting",
        ERROR: "error",
        CLOSED: "closed",
    });
    const MAX_RECONNECT_ATTEMPTS = 2;
    const AUDIO_OWNERS = Object.freeze({
        REALTIME_REMOTE_AUDIO: "REALTIME_REMOTE_AUDIO",
        CLOUD_TTS: "CLOUD_TTS",
        BROWSER_SPEECH: "BROWSER_SPEECH",
    });
    const DIAGNOSTIC_LIMIT = 20;
    const DIAGNOSTIC_EVENT_LIMIT = 120;
    const diagnosticReports = [];
    const diagnosticEvents = [];
    const debug = new URLSearchParams(window.location.search).get("voice_debug") === "1";

    function trace(event, detail = {}) {
        const pipeline = detail.mode === "realtime" || event === "reconnecting"
            ? "realtime"
            : detail.mode === "fallback" || event === "fallback-mode" ? "fallback" : null;
        if (pipeline) {
            recordDiagnosticEvent({
                name: event,
                pipeline,
                observation: "actual",
                atMs: performance.now(),
                reason: detail.reason || detail.connectionState || null,
            });
        }
        if (debug) console.debug(`[VOICE] ${event}`, detail);
    }

    function createSessionId() {
        if (window.crypto?.randomUUID) return window.crypto.randomUUID();
        return `voice-${Date.now()}-${Math.random().toString(16).slice(2)}`;
    }

    function diagnosticNumber(value) {
        return Number.isFinite(value) && value >= 0 ? Math.round(value) : null;
    }

    function recordDiagnostic(report = {}) {
        const bounded = Object.freeze({
            correlationId: typeof report.correlationId === "string" ? report.correlationId.slice(0, 96) : null,
            pipeline: report.pipeline === "realtime" ? "realtime" : "fallback",
            vadDelayMs: diagnosticNumber(report.vadDelayMs),
            sttDelayMs: diagnosticNumber(report.sttDelayMs),
            llmTtftMs: diagnosticNumber(report.llmTtftMs),
            speakableDelayMs: diagnosticNumber(report.speakableDelayMs),
            ttsDelayMs: diagnosticNumber(report.ttsDelayMs),
            playbackStartupMs: diagnosticNumber(report.playbackStartupMs),
            totalFirstPlaybackMs: diagnosticNumber(report.totalFirstPlaybackMs),
            vadStopToPlaybackMs: diagnosticNumber(report.vadStopToPlaybackMs),
            playbackProxy: report.playbackProxy === "remote_audio_energy"
                ? "remote_audio_energy" : "media_playback_start",
        });
        diagnosticReports.push(bounded);
        if (diagnosticReports.length > DIAGNOSTIC_LIMIT) diagnosticReports.shift();
        return bounded;
    }

    function diagnosticToken(value, maximum = 64) {
        const token = typeof value === "string" ? value.trim().toLowerCase() : "";
        return token && /^[a-z0-9_.:-]+$/.test(token) ? token.slice(0, maximum) : null;
    }

    function recordDiagnosticEvent(event = {}) {
        const name = diagnosticToken(event.name, 48);
        if (!name) return null;
        const observation = ["actual", "proxy", "estimated", "missing"].includes(event.observation)
            ? event.observation : "actual";
        const bounded = Object.freeze({
            name,
            pipeline: event.pipeline === "realtime" ? "realtime" : "fallback",
            observation,
            atMs: diagnosticNumber(event.atMs),
            valueMs: diagnosticNumber(event.valueMs),
            reason: diagnosticToken(event.reason, 64),
        });
        diagnosticEvents.push(bounded);
        if (diagnosticEvents.length > DIAGNOSTIC_EVENT_LIMIT) diagnosticEvents.shift();
        return bounded;
    }

    function median(values) {
        const sorted = values.filter(Number.isFinite).sort((left, right) => left - right);
        if (!sorted.length) return null;
        const middle = Math.floor(sorted.length / 2);
        return sorted.length % 2 ? sorted[middle] : Math.round((sorted[middle - 1] + sorted[middle]) / 2);
    }

    function diagnosticComparison() {
        const metrics = [
            "totalFirstPlaybackMs", "vadDelayMs", "sttDelayMs", "llmTtftMs",
            "ttsDelayMs", "playbackStartupMs", "vadStopToPlaybackMs",
        ];
        return ["realtime", "fallback"].reduce((comparison, pipeline) => {
            const reports = diagnosticReports.filter((report) => report.pipeline === pipeline);
            const summary = { turns: reports.length };
            metrics.forEach((metric) => { summary[`${metric}Median`] = median(reports.map((report) => report[metric])); });
            comparison[pipeline] = Object.freeze(summary);
            return comparison;
        }, {});
    }

    class VoiceSessionController {
        constructor() {
            this.sessionId = null;
            this.conversationId = null;
            this.state = STATES.IDLE;
            this.mode = "fallback";
            this.connectionState = "idle";
            this.microphoneOwner = null;
            this.audioOwner = null;
            this.userSpeaking = false;
            this.aiSpeaking = false;
            this.interruptionGeneration = 0;
            this.reconnectAttempts = 0;
            this.activeResponseId = null;
            this.transcriptEvents = [];
            this.audioBuffers = [];
            this.muted = false;
            this.closed = true;
            this.adapter = null;
            this.capabilityController = null;
            this.readyPromise = Promise.resolve(false);
            this.transportFailurePromise = null;
            this.sessionContext = Object.freeze({});
        }

        open({ conversationId = null, context = {} } = {}) {
            this.close({ silent: true });
            this.sessionId = createSessionId();
            const normalizedConversationId = Number(conversationId);
            this.conversationId = Number.isSafeInteger(normalizedConversationId) && normalizedConversationId > 0
                ? normalizedConversationId : null;
            this.mode = "fallback";
            this.connectionState = "checking";
            this.microphoneOwner = null;
            this.closed = false;
            this.reconnectAttempts = 0;
            this.interruptionGeneration = 0;
            this.activeResponseId = null;
            this.transcriptEvents = [];
            this.audioBuffers = [];
            this.muted = false;
            this.sessionContext = Object.freeze({
                response_mode: ["fast", "normal", "smart"].includes(context?.response_mode)
                    ? context.response_mode : "normal",
                think_enabled: context?.think_enabled === true,
                deep_research_enabled: context?.deep_research_enabled === true,
            });
            this.transition(STATES.CONNECTING);
            trace("session-connect", { sessionId: this.sessionId });
            this.readyPromise = this.selectExecutionPath();
            return this.sessionId;
        }

        whenReady() {
            return this.readyPromise || Promise.resolve(false);
        }

        usesRealtime() {
            return !this.closed && this.mode === "realtime" && this.connectionState === "ready";
        }

        pinConversation(conversationId, sessionId = this.sessionId) {
            const normalized = Number(conversationId);
            if (
                this.closed
                || sessionId !== this.sessionId
                || !Number.isSafeInteger(normalized)
                || normalized <= 0
                || (this.conversationId !== null && this.conversationId !== normalized)
            ) return false;
            this.conversationId = normalized;
            return true;
        }

        async selectExecutionPath() {
            const sessionId = this.sessionId;
            const sharedCapabilities = window.VeyroSpeechToText?.capabilities;
            const controller = typeof sharedCapabilities === "function" ? null : new AbortController();
            this.capabilityController = controller;
            try {
                let capabilities = null;
                if (typeof sharedCapabilities === "function") {
                    capabilities = await sharedCapabilities();
                } else {
                    const response = await fetch("/api/speech/capabilities", {
                        headers: { Accept: "application/json" },
                        signal: controller.signal,
                    });
                    const payload = response.ok ? await response.json() : {};
                    capabilities = payload?.capabilities || null;
                }
                if (this.closed || this.sessionId !== sessionId) return false;
                capabilities = capabilities || {};
                const adapter = window.VeyroRealtimeVoiceProvider;
                const verified = capabilities.realtime_voice_available === true
                    && capabilities.realtime_voice_full_duplex === true
                    && adapter?.verified === true
                    && typeof adapter.connect === "function";
                if (verified) {
                    try {
                        await adapter.connect({
                            sessionId,
                            conversationId: this.conversationId,
                            capabilities,
                            controller: this,
                            context: this.sessionContext,
                        });
                        if (this.closed || this.sessionId !== sessionId) {
                            adapter.close?.();
                            return false;
                        }
                        this.adapter = adapter;
                        this.mode = "realtime";
                        this.microphoneOwner = "realtime-webrtc";
                        this.connectionState = "ready";
                        this.transition(STATES.LISTENING);
                        trace("session-ready", { mode: this.mode });
                        return true;
                    } catch (error) {
                        try { adapter.close?.(); } catch (_cleanupError) { /* connect also cleans partial state */ }
                        trace("fallback-mode", { reason: "realtime_connect_failed", name: error?.name || "Error" });
                    }
                } else {
                    trace("fallback-mode", { reason: capabilities.realtime_voice_reason || "no_verified_provider" });
                }
            } catch (error) {
                if (error?.name === "AbortError") return false;
                trace("fallback-mode", { reason: "capability_check_failed" });
            } finally {
                if (controller && this.capabilityController === controller) this.capabilityController = null;
            }
            if (this.closed || this.sessionId !== sessionId) return false;
            this.mode = "fallback";
            this.microphoneOwner = "voice-session";
            this.connectionState = "ready";
            if (this.state === STATES.CONNECTING) this.transition(STATES.LISTENING);
            trace("session-ready", { mode: this.mode });
            return false;
        }

        transition(nextState) {
            if (this.closed && nextState !== STATES.CLOSED) return false;
            if (!Object.values(STATES).includes(nextState)) return false;
            this.state = nextState;
            this.userSpeaking = nextState === STATES.USER_SPEAKING;
            this.aiSpeaking = nextState === STATES.AI_SPEAKING;
            document.dispatchEvent(new CustomEvent("veyro:voice-session-statechange", {
                detail: {
                    sessionId: this.sessionId,
                    state: nextState,
                    mode: this.mode,
                    connectionState: this.connectionState,
                },
            }));
            return true;
        }

        beginResponse(responseId) {
            this.activeResponseId = responseId;
            this.transition(STATES.PROCESSING);
        }

        ownAudio(owner, buffer = null) {
            if (!Object.values(AUDIO_OWNERS).includes(owner)) return false;
            if (this.audioOwner && this.audioOwner !== owner) return false;
            this.audioOwner = owner;
            this.aiSpeaking = true;
            if (buffer !== null) this.audioBuffers.push(buffer);
            this.transition(STATES.AI_SPEAKING);
            return true;
        }

        releaseAudio(owner = null) {
            if (owner && this.audioOwner && this.audioOwner !== owner) return false;
            this.audioOwner = null;
            this.audioBuffers = [];
            this.aiSpeaking = false;
            return true;
        }

        interrupt() {
            this.interruptionGeneration += 1;
            this.transition(STATES.INTERRUPTING);
            try { this.adapter?.cancelResponse?.(this.activeResponseId); } catch (_error) { /* best effort */ }
            this.activeResponseId = null;
            this.releaseAudio();
            return this.interruptionGeneration;
        }

        addTranscript(event) {
            this.transcriptEvents.push(event);
            if (this.transcriptEvents.length > 24) this.transcriptEvents.shift();
        }

        setMuted(muted) {
            this.muted = muted === true;
            try { this.adapter?.setMuted?.(this.muted); } catch (_error) { /* fallback owns the mic */ }
            return this.muted;
        }

        async reconnect() {
            if (this.closed || this.mode !== "realtime" || !this.adapter) return false;
            while (!this.closed && this.reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
                this.reconnectAttempts += 1;
                this.connectionState = "reconnecting";
                this.transition(STATES.RECONNECTING);
                trace("reconnecting", { attempt: this.reconnectAttempts, max: MAX_RECONNECT_ATTEMPTS });
                try {
                    await this.adapter.connect({
                        sessionId: this.sessionId,
                        conversationId: this.conversationId,
                        reconnect: true,
                        controller: this,
                        context: this.sessionContext,
                    });
                    if (this.closed) return false;
                    this.connectionState = "ready";
                    this.reconnectAttempts = 0;
                    this.transition(STATES.LISTENING);
                    trace("session-ready", { mode: this.mode, reconnect: true });
                    return true;
                } catch (_error) { /* bounded retry */ }
            }
            this.mode = "fallback";
            this.connectionState = "ready";
            try { this.adapter?.close?.(); } catch (_error) { /* best effort */ }
            this.adapter = null;
            this.microphoneOwner = "voice-session";
            this.releaseAudio();
            this.transition(STATES.LISTENING);
            trace("fallback-mode", { reason: "reconnect_exhausted" });
            document.dispatchEvent(new CustomEvent("veyro:voice-session-fallback", {
                detail: { sessionId: this.sessionId, reason: "reconnect_exhausted", replay: false },
            }));
            return false;
        }

        handleTransportFailure() {
            if (this.transportFailurePromise) return this.transportFailurePromise;
            this.transportFailurePromise = this.reconnect().finally(() => {
                this.transportFailurePromise = null;
            });
            return this.transportFailurePromise;
        }

        pauseOutput() {
            if (this.mode !== "realtime") return false;
            this.adapter?.pauseOutput?.();
            return true;
        }

        resumeOutput() {
            if (this.mode !== "realtime") return false;
            this.adapter?.resumeOutput?.();
            return true;
        }

        close({ silent = false } = {}) {
            this.capabilityController?.abort();
            this.capabilityController = null;
            this.readyPromise = Promise.resolve(false);
            this.transportFailurePromise = null;
            try { this.adapter?.close?.(); } catch (_error) { /* best effort */ }
            this.adapter = null;
            this.releaseAudio();
            this.microphoneOwner = null;
            this.activeResponseId = null;
            this.conversationId = null;
            this.sessionContext = Object.freeze({});
            this.userSpeaking = false;
            this.transcriptEvents = [];
            this.audioBuffers = [];
            this.muted = false;
            this.connectionState = "closed";
            this.transition(STATES.CLOSED);
            this.closed = true;
            if (!silent) trace("session-closed");
        }

        snapshot() {
            return {
                sessionId: this.sessionId,
                conversationId: this.conversationId,
                state: this.state,
                mode: this.mode,
                connectionState: this.connectionState,
                microphoneOwner: this.microphoneOwner,
                audioOwner: this.audioOwner,
                userSpeaking: this.userSpeaking,
                aiSpeaking: this.aiSpeaking,
                interruptionGeneration: this.interruptionGeneration,
                reconnectAttempts: this.reconnectAttempts,
                activeResponseId: this.activeResponseId,
                muted: this.muted,
            };
        }
    }

    window.VeyroVoiceSession = Object.freeze({
        create: function () { return new VoiceSessionController(); },
        states: STATES,
        maxReconnectAttempts: MAX_RECONNECT_ATTEMPTS,
        audioOwners: AUDIO_OWNERS,
        diagnostics: Object.freeze({
            record: recordDiagnostic,
            event: recordDiagnosticEvent,
            recent: function () { return diagnosticReports.map((report) => ({ ...report })); },
            events: function () { return diagnosticEvents.map((event) => ({ ...event })); },
            compare: diagnosticComparison,
            clear: function () {
                diagnosticReports.length = 0;
                diagnosticEvents.length = 0;
            },
            limit: DIAGNOSTIC_LIMIT,
            eventLimit: DIAGNOSTIC_EVENT_LIMIT,
        }),
    });
}());
