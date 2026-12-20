/* OpenAI Realtime WebRTC transport. The standard API key never enters this file. */
(function () {
    "use strict";

    const debug = new URLSearchParams(window.location.search).get("voice_debug") === "1";
    const audio = document.getElementById("voiceModeRealtimeAudio");
    const REALTIME_AUDIO_OWNER = "REALTIME_REMOTE_AUDIO";
    const MAX_PERSISTENCE_ATTEMPTS = 3;
    const PERSISTENCE_RETRY_DELAYS_MS = Object.freeze([250, 1000]);
    const state = {
        generation: 0,
        sessionId: null,
        pc: null,
        channel: null,
        microphone: null,
        remoteStream: null,
        remoteTrack: null,
        controller: null,
        activeResponseId: null,
        playbackResponseId: null,
        currentTurn: null,
        turns: new Map(),
        ignoredResponses: new Set(),
        muted: false,
        closing: false,
        audioContext: null,
        audioAnalyser: null,
        audioMonitorFrame: null,
        inputAudioContext: null,
        inputAudioAnalyser: null,
        inputMonitorFrame: null,
        connectionAbortController: null,
        sessionIdentity: null,
    };

    function trace(event, detail = {}) {
        const observation = event === "playing" ? "proxy"
            : event === "transport-playing" ? "estimated" : "actual";
        window.VeyroVoiceSession?.diagnostics?.event?.({
            name: event,
            pipeline: "realtime",
            observation,
            atMs: performance.now(),
            valueMs: Number(detail.latencyMs),
            reason: detail.reason || detail.code || detail.status || detail.connectionState || null,
        });
        if (debug) console.debug(`[VOICE RT] ${event}`, detail);
    }

    function emit(type, detail = {}) {
        document.dispatchEvent(new CustomEvent("veyro:realtime-voice-event", {
            detail: { type, sessionId: state.sessionId, ...detail },
        }));
    }

    function id() {
        if (window.crypto?.randomUUID) return window.crypto.randomUUID();
        return `rt-${Date.now()}-${Math.random().toString(16).slice(2)}`;
    }

    function safeJson(event) {
        try { return JSON.parse(event.data); } catch (_error) { return null; }
    }

    function send(payload) {
        if (state.channel?.readyState !== "open") return false;
        state.channel.send(JSON.stringify(payload));
        return true;
    }

    function mostRecentTurn(predicate) {
        return Array.from(state.turns.values()).reverse().find(predicate) || null;
    }

    function createTurn(inputItemId = null) {
        const turnId = id();
        const turn = {
            turnId,
            correlationId: `realtime-${turnId}`.slice(0, 96),
            responseId: null,
            inputItemId,
            userTranscript: "",
            assistantTranscript: "",
            userTranscriptFinal: false,
            assistantTranscriptFinal: false,
            speechStoppedAt: performance.now(),
            responseStartedAt: null,
            firstAudioPacketAt: null,
            playbackRequestedAt: null,
            playingAt: null,
            responseComplete: false,
            outputComplete: false,
            completionEmitted: false,
            processedEventIds: new Set(),
            interrupted: false,
            persistenceRequested: false,
            persistenceComplete: false,
            persistenceAttempts: 0,
            persistenceRetryTimer: null,
            sessionIdentity: state.sessionIdentity ? { ...state.sessionIdentity } : null,
        };
        state.turns.set(turn.turnId, turn);
        state.currentTurn = turn;
        return turn;
    }

    function turnForResponse(responseId) {
        // A provider response id is authoritative. Never redirect an event with
        // an unknown/stale id onto the current turn.
        if (responseId) return mostRecentTurn((turn) => turn.responseId === responseId);
        return state.currentTurn || mostRecentTurn((turn) => !turn.responseComplete);
    }

    function turnForInput(itemId) {
        if (itemId) {
            const exact = mostRecentTurn((turn) => turn.inputItemId === itemId);
            if (exact) return exact;
            const unbound = state.currentTurn && !state.currentTurn.inputItemId
                && !state.currentTurn.userTranscriptFinal ? state.currentTurn : null;
            if (!unbound) return null;
            unbound.inputItemId = itemId;
            return unbound;
        }
        return state.currentTurn || mostRecentTurn((candidate) => !candidate.userTranscriptFinal);
    }

    function claimProviderEvent(turn, message) {
        if (!turn) return false;
        const eventId = typeof message?.event_id === "string" ? message.event_id.slice(0, 200) : "";
        if (!eventId) return true;
        if (turn.processedEventIds.has(eventId)) {
            trace("duplicate-event", { reason: String(message.type || "unknown") });
            return false;
        }
        turn.processedEventIds.add(eventId);
        if (turn.processedEventIds.size > 128) {
            turn.processedEventIds.delete(turn.processedEventIds.values().next().value);
        }
        return true;
    }

    async function persistTurn(turn) {
        if (!turn || turn.persistenceRequested || turn.persistenceComplete || turn.interrupted
            || !turn.responseComplete || !turn.outputComplete
            || !turn.userTranscriptFinal || !turn.assistantTranscriptFinal
            || !turn.sessionIdentity?.token || !turn.userTranscript.trim()
            || !turn.assistantTranscript.trim()) return;
        turn.persistenceRequested = true;
        turn.persistenceAttempts += 1;
        try {
            const response = await fetch("/api/voice/realtime/turn", {
                method: "POST",
                headers: { "Content-Type": "application/json", Accept: "application/json" },
                body: JSON.stringify({
                    turn_id: turn.turnId,
                    response_id: turn.responseId,
                    session_token: turn.sessionIdentity.token,
                    client_session_id: turn.sessionIdentity.clientSessionId,
                    conversation_id: turn.sessionIdentity.conversationId,
                    user_transcript: turn.userTranscript.trim(),
                    assistant_transcript: turn.assistantTranscript.trim(),
                    interrupted: false,
                }),
            });
            const payload = response.ok ? await response.json() : {};
            if (!response.ok) {
                const error = new Error("Realtime turn persistence failed");
                error.retryable = response.status === 429 || response.status >= 500;
                throw error;
            }
            turn.persistenceComplete = true;
            turn.persistenceRetryTimer = null;
            emit("turn-persisted", {
                sessionId: turn.sessionIdentity.clientSessionId,
                ...payload,
            });
        } catch (error) {
            turn.persistenceRequested = false;
            const retryable = error?.retryable !== false;
            if (
                retryable
                && !turn.interrupted
                && turn.persistenceAttempts < MAX_PERSISTENCE_ATTEMPTS
            ) {
                const delay = PERSISTENCE_RETRY_DELAYS_MS[turn.persistenceAttempts - 1];
                turn.persistenceRetryTimer = window.setTimeout(() => {
                    turn.persistenceRetryTimer = null;
                    void persistTurn(turn);
                }, delay);
                emit("persistence-retry", {
                    sessionId: turn.sessionIdentity?.clientSessionId || state.sessionId,
                    turnId: turn.turnId,
                    attempt: turn.persistenceAttempts + 1,
                });
                return;
            }
            emit("persistence-error", {
                sessionId: turn.sessionIdentity?.clientSessionId || state.sessionId,
                turnId: turn.turnId,
            });
        }
    }

    function reportPerformance(turn) {
        if (!turn || turn.performanceReported || !Number.isFinite(turn.playingAt)) return;
        turn.performanceReported = true;
        const relative = (value) => Number.isFinite(value)
            ? Math.max(0, Math.round(value - turn.speechStoppedAt)) : null;
        const report = {
            correlationId: turn.correlationId,
            pipeline: "realtime",
            vadDelayMs: null,
            sttDelayMs: null,
            llmTtftMs: null,
            speakableDelayMs: null,
            ttsDelayMs: Number.isFinite(turn.firstAudioPacketAt) && Number.isFinite(turn.responseStartedAt)
                ? Math.max(0, Math.round(turn.firstAudioPacketAt - turn.responseStartedAt)) : null,
            playbackStartupMs: Number.isFinite(turn.playbackRequestedAt)
                ? Math.max(0, Math.round(turn.playingAt - turn.playbackRequestedAt)) : null,
            totalFirstPlaybackMs: null,
            vadStopToPlaybackMs: relative(turn.playingAt),
            playbackProxy: "remote_audio_energy",
        };
        window.VeyroVoiceSession?.diagnostics?.record?.(report);
        if (debug) console.debug("[VOICE REALTIME PERF]", report);
    }

    function markRemotePlaybackStarted(turn) {
        if (!turn || turn.playingAt || turn.interrupted || state.closing) return false;
        if (state.controller?.snapshot?.().audioOwner !== REALTIME_AUDIO_OWNER) return false;
        turn.playingAt = performance.now();
        trace("playing", { responseId: turn.responseId, proxy: "remote_audio_energy" });
        emit("playing", { responseId: turn.responseId, proxy: "remote_audio_energy" });
        reportPerformance(turn);
        return true;
    }

    function stopRemoteEnergyMonitor() {
        if (state.audioMonitorFrame !== null) cancelAnimationFrame(state.audioMonitorFrame);
        state.audioMonitorFrame = null;
        state.audioAnalyser = null;
        document.dispatchEvent(new CustomEvent("veyro:voice-output-level", {
            detail: { sessionId: state.sessionId, level: 0, rms: 0, source: "realtime-webrtc" },
        }));
        const context = state.audioContext;
        state.audioContext = null;
        if (context && context.state !== "closed") void context.close().catch(() => {});
    }

    function startRemoteEnergyMonitor(stream, generation) {
        stopRemoteEnergyMonitor();
        const AudioContextClass = window.AudioContext || window.webkitAudioContext;
        if (!AudioContextClass || !stream) return false;
        try {
            const context = new AudioContextClass();
            const analyser = context.createAnalyser();
            const source = context.createMediaStreamSource(stream);
            const silent = context.createGain();
            analyser.fftSize = 512;
            silent.gain.value = 0;
            source.connect(analyser);
            analyser.connect(silent);
            silent.connect(context.destination);
            state.audioContext = context;
            state.audioAnalyser = analyser;
            const samples = new Uint8Array(analyser.fftSize);
            let lastVisualLevelAt = 0;
            const inspect = () => {
                if (generation !== state.generation || state.closing || state.audioAnalyser !== analyser) return;
                analyser.getByteTimeDomainData(samples);
                let energy = 0;
                for (let index = 0; index < samples.length; index += 1) {
                    const normalized = (samples[index] - 128) / 128;
                    energy += normalized * normalized;
                }
                const rms = Math.sqrt(energy / samples.length);
                const visualLevelAt = performance.now();
                if (visualLevelAt - lastVisualLevelAt >= 33) {
                    lastVisualLevelAt = visualLevelAt;
                    document.dispatchEvent(new CustomEvent("veyro:voice-output-level", {
                        detail: {
                            sessionId: state.sessionId,
                            level: Math.min(1, Math.max(0, rms * 7.5)),
                            rms,
                            source: "realtime-webrtc",
                        },
                    }));
                }
                const turn = turnForResponse(state.activeResponseId) || state.currentTurn;
                if (rms >= 0.008 && Number.isFinite(turn?.firstAudioPacketAt)) {
                    markRemotePlaybackStarted(turn);
                }
                state.audioMonitorFrame = requestAnimationFrame(inspect);
            };
            state.audioMonitorFrame = requestAnimationFrame(inspect);
            return true;
        } catch (_error) {
            stopRemoteEnergyMonitor();
            return false;
        }
    }

    function stopMicrophoneEnergyMonitor() {
        if (state.inputMonitorFrame !== null) cancelAnimationFrame(state.inputMonitorFrame);
        state.inputMonitorFrame = null;
        state.inputAudioAnalyser = null;
        document.dispatchEvent(new CustomEvent("veyro:voice-input-level", {
            detail: { sessionId: state.sessionId, level: 0, rms: 0, source: "realtime-webrtc-microphone" },
        }));
        const context = state.inputAudioContext;
        state.inputAudioContext = null;
        if (context && context.state !== "closed") void context.close().catch(() => {});
    }

    function startMicrophoneEnergyMonitor(stream, generation) {
        stopMicrophoneEnergyMonitor();
        const AudioContextClass = window.AudioContext || window.webkitAudioContext;
        if (!AudioContextClass || !stream) return false;
        try {
            const context = new AudioContextClass();
            const analyser = context.createAnalyser();
            const source = context.createMediaStreamSource(stream);
            const silent = context.createGain();
            analyser.fftSize = 256;
            analyser.smoothingTimeConstant = 0.68;
            silent.gain.value = 0;
            source.connect(analyser);
            analyser.connect(silent);
            silent.connect(context.destination);
            state.inputAudioContext = context;
            state.inputAudioAnalyser = analyser;
            const samples = new Uint8Array(analyser.fftSize);
            let lastVisualLevelAt = 0;
            const inspect = () => {
                if (generation !== state.generation || state.closing
                    || state.inputAudioAnalyser !== analyser) return;
                analyser.getByteTimeDomainData(samples);
                let energy = 0;
                for (let index = 0; index < samples.length; index += 1) {
                    const normalized = (samples[index] - 128) / 128;
                    energy += normalized * normalized;
                }
                const rms = state.muted ? 0 : Math.sqrt(energy / samples.length);
                const visualLevelAt = performance.now();
                if (visualLevelAt - lastVisualLevelAt >= 33) {
                    lastVisualLevelAt = visualLevelAt;
                    document.dispatchEvent(new CustomEvent("veyro:voice-input-level", {
                        detail: {
                            sessionId: state.sessionId,
                            level: Math.min(1, Math.max(0, rms * 7.5)),
                            rms,
                            source: "realtime-webrtc-microphone",
                        },
                    }));
                }
                state.inputMonitorFrame = requestAnimationFrame(inspect);
            };
            void context.resume?.().catch(() => {});
            state.inputMonitorFrame = requestAnimationFrame(inspect);
            return true;
        } catch (_error) {
            stopMicrophoneEnergyMonitor();
            return false;
        }
    }

    function requestRealtimePlayback(turn) {
        if (!audio || !turn || state.closing) return false;
        if (!state.controller?.ownAudio?.(REALTIME_AUDIO_OWNER)) {
            trace("audio-owner-rejected", { owner: REALTIME_AUDIO_OWNER });
            return false;
        }
        state.playbackResponseId = turn.responseId;
        if (!turn.playbackRequestedAt) turn.playbackRequestedAt = performance.now();
        void state.audioContext?.resume?.().catch(() => {});
        const playback = audio.play();
        if (playback?.catch) {
            void playback.catch((error) => {
                if (state.closing || turn.interrupted
                    || state.playbackResponseId !== turn.responseId) return;
                trace("playback-blocked", { reason: error?.name || "play-rejected" });
                interruptActiveResponse("playback-blocked");
                emit("disconnected", { connectionState: "playback-blocked" });
            });
        }
        return true;
    }

    function handleRemoteTrackUnavailable(reason, generation) {
        if (generation !== state.generation || state.closing) return;
        const responseId = state.playbackResponseId || state.activeResponseId;
        if (!responseId) return;
        const turn = turnForResponse(responseId);
        if (turn?.responseComplete && turn.audioGenerationComplete && !turn.interrupted) {
            send({ type: "output_audio_buffer.clear" });
            completeRemoteOutput(turn, reason);
        } else {
            interruptActiveResponse(reason);
        }
        trace("remote-track-unavailable", { reason });
        emit("disconnected", { connectionState: reason });
    }

    function finalizeCompletedTurn(turn, reason = "buffer-stopped") {
        if (!turn || turn.completionEmitted || turn.interrupted || state.closing
            || !turn.responseComplete || !turn.outputComplete) return false;
        turn.completionEmitted = true;
        trace("output-complete", { responseId: turn.responseId, reason });
        emit("output-complete", { responseId: turn.responseId, reason });
        void persistTurn(turn);
        return true;
    }

    function completeRemoteOutput(turn, reason = "buffer-stopped") {
        if (!turn || turn.interrupted || state.closing) return false;
        if (turn.outputComplete) return finalizeCompletedTurn(turn, reason);
        if (state.playbackResponseId && turn.responseId !== state.playbackResponseId) return false;
        turn.outputComplete = true;
        turn.outputStoppedAt = performance.now();
        if (state.playbackResponseId === turn.responseId) {
            if (audio) audio.pause();
            state.controller?.releaseAudio?.(REALTIME_AUDIO_OWNER);
            state.playbackResponseId = null;
        }
        if (state.activeResponseId === turn.responseId && turn.responseComplete) {
            state.activeResponseId = null;
        }
        trace("output-stopped", { responseId: turn.responseId, reason });
        return finalizeCompletedTurn(turn, reason);
    }

    function interruptActiveResponse(reason = "user-speech") {
        const responseId = state.activeResponseId;
        if (!responseId) {
            const owned = state.controller?.snapshot?.().audioOwner === REALTIME_AUDIO_OWNER;
            if (owned) {
                const turn = state.currentTurn;
                if (turn) turn.interrupted = true;
                send({ type: "output_audio_buffer.clear" });
                if (audio) audio.pause();
                state.controller?.releaseAudio?.(REALTIME_AUDIO_OWNER);
                state.playbackResponseId = null;
                trace("interrupted", { reason, buffered: true });
                emit("interrupted", { responseId: null, reason });
            }
            return owned;
        }
        const turn = turnForResponse(responseId);
        if (turn) turn.interrupted = true;
        state.ignoredResponses.add(responseId);
        send({ type: "response.cancel", response_id: responseId });
        send({ type: "output_audio_buffer.clear" });
        if (audio) audio.pause();
        state.controller?.releaseAudio?.(REALTIME_AUDIO_OWNER);
        state.playbackResponseId = null;
        state.activeResponseId = null;
        trace("interrupted", { reason });
        emit("interrupted", { responseId, reason });
        return true;
    }

    function handleServerEvent(message, generation) {
        if (!message || generation !== state.generation || state.closing) return;
        const type = message.type;
        if (type === "session.created" || type === "session.updated") {
            emit(type === "session.created" ? "session-created" : "session-updated");
            return;
        }
        if (type === "input_audio_buffer.speech_started") {
            trace("speech-started");
            interruptActiveResponse("native-vad");
            emit("speech-started");
            return;
        }
        if (type === "input_audio_buffer.speech_stopped") {
            const turn = createTurn(message.item_id || null);
            trace("speech-stopped", { turnId: turn.turnId });
            emit("speech-stopped", { turnId: turn.turnId });
            return;
        }
        if (type === "conversation.item.input_audio_transcription.delta") {
            const turn = turnForInput(message.item_id || null);
            if (!claimProviderEvent(turn, message)) return;
            if (turn && typeof message.delta === "string") turn.userTranscript += message.delta;
            emit("user-transcript-partial", { transcript: turn?.userTranscript || "" });
            return;
        }
        if (type === "conversation.item.input_audio_transcription.completed") {
            const turn = turnForInput(message.item_id || null);
            if (!claimProviderEvent(turn, message)) return;
            if (turn) {
                const finalTranscript = typeof message.transcript === "string" ? message.transcript : "";
                turn.userTranscript = finalTranscript;
                turn.userTranscriptFinal = Boolean(finalTranscript.trim());
            }
            emit("user-transcript-final", { transcript: turn?.userTranscript || "" });
            void persistTurn(turn);
            return;
        }
        if (type === "response.created") {
            const responseId = message.response?.id || message.response_id || null;
            const turn = state.currentTurn || createTurn();
            turn.responseId = responseId;
            turn.responseStartedAt = performance.now();
            state.activeResponseId = responseId;
            trace("response-started", { responseId });
            emit("response-started", { responseId });
            if (!requestRealtimePlayback(turn)) interruptActiveResponse("audio-owner-rejected");
            return;
        }
        const responseId = message.response_id || message.response?.id || state.activeResponseId;
        if (responseId && state.ignoredResponses.has(responseId)) {
            if (type === "response.done") {
                state.ignoredResponses.delete(responseId);
                trace("cancellation-acknowledged", {
                    responseId,
                    status: message.response?.status || "cancelled",
                });
            }
            return;
        }
        const turn = type === "output_audio_buffer.stopped"
            ? turnForResponse(responseId || state.playbackResponseId)
            : turnForResponse(responseId);
        if (type === "response.output_audio.delta") {
            if (turn && !turn.firstAudioPacketAt) {
                turn.firstAudioPacketAt = performance.now();
                trace("first-audio", { responseId });
                emit("first-audio", { responseId });
            }
            return;
        }
        if (type === "response.output_audio_transcript.delta") {
            if (!claimProviderEvent(turn, message)) return;
            if (turn && typeof message.delta === "string") turn.assistantTranscript += message.delta;
            emit("assistant-transcript-partial", { transcript: turn?.assistantTranscript || "" });
            return;
        }
        if (type === "response.output_audio_transcript.done") {
            if (!claimProviderEvent(turn, message)) return;
            if (turn) {
                const finalTranscript = typeof message.transcript === "string" ? message.transcript : "";
                turn.assistantTranscript = finalTranscript;
                turn.assistantTranscriptFinal = Boolean(finalTranscript.trim());
            }
            emit("assistant-transcript-final", { transcript: turn?.assistantTranscript || "" });
            void persistTurn(turn);
            return;
        }
        if (type === "response.output_audio.done") {
            if (turn) turn.audioGenerationComplete = true;
            emit("audio-generation-complete", { responseId });
            return;
        }
        if (type === "response.done") {
            const status = message.response?.status || "completed";
            if (turn) {
                turn.responseComplete = status === "completed";
                turn.interrupted = turn.interrupted || status === "cancelled" || status === "incomplete";
            }
            if (state.activeResponseId === responseId) state.activeResponseId = null;
            if (status !== "completed") {
                if (audio) audio.pause();
                state.controller?.releaseAudio?.(REALTIME_AUDIO_OWNER);
                state.playbackResponseId = null;
                emit("interrupted", { responseId, reason: `response-${status}` });
            }
            trace("response-ended", { responseId, status });
            emit("response-ended", { responseId, status });
            if (status === "completed") finalizeCompletedTurn(turn, "response-and-buffer-complete");
            void persistTurn(turn);
            return;
        }
        if (type === "output_audio_buffer.stopped") {
            completeRemoteOutput(turn, "buffer-stopped");
            return;
        }
        if (type === "error") {
            if (turn) turn.interrupted = true;
            if (audio) audio.pause();
            state.controller?.releaseAudio?.(REALTIME_AUDIO_OWNER);
            if (!responseId || state.playbackResponseId === responseId) state.playbackResponseId = null;
            if (!responseId || state.activeResponseId === responseId) state.activeResponseId = null;
            trace("provider-error", { code: message.error?.code || "realtime_error" });
            emit("provider-error", { code: message.error?.code || "realtime_error" });
        }
    }

    function stopMicrophone(stream) {
        stream?.getTracks?.().forEach((track) => {
            track.onended = null;
            try { track.stop(); } catch (_error) { /* already stopped */ }
        });
    }

    function closePeerResources(pc, channel) {
        if (channel) {
            channel.onopen = null;
            channel.onmessage = null;
            channel.onerror = null;
            channel.onclose = null;
            try { channel.close(); } catch (_error) { /* already closed */ }
        }
        if (pc) {
            pc.ontrack = null;
            pc.onconnectionstatechange = null;
            try { pc.close(); } catch (_error) { /* already closed */ }
        }
    }

    function teardownPeer({ keepMicrophone = false, cancelPending = true } = {}) {
        if (cancelPending) {
            state.connectionAbortController?.abort();
            state.connectionAbortController = null;
        }
        stopRemoteEnergyMonitor();
        stopMicrophoneEnergyMonitor();
        if (state.remoteTrack) {
            state.remoteTrack.onmute = null;
            state.remoteTrack.onended = null;
            state.remoteTrack = null;
        }
        closePeerResources(state.pc, state.channel);
        state.channel = null;
        state.pc = null;
        state.remoteStream = null;
        if (audio) {
            audio.pause();
            audio.srcObject = null;
        }
        if (!keepMicrophone) {
            stopMicrophone(state.microphone);
            state.microphone = null;
        }
        state.controller?.releaseAudio?.(REALTIME_AUDIO_OWNER);
        state.playbackResponseId = null;
        state.activeResponseId = null;
        state.currentTurn = null;
        state.turns.clear();
        state.ignoredResponses.clear();
    }

    async function connect({
        sessionId, conversationId = null, controller, reconnect = false, context = {},
    } = {}) {
        state.closing = false;
        const generation = ++state.generation;
        state.sessionId = sessionId;
        state.controller = controller || state.controller;
        // Every connection attempt owns a fresh capture/peer set. This makes a
        // failed or superseded attempt independently disposable before either
        // another realtime attempt or standard Voice fallback starts.
        teardownPeer({ keepMicrophone: false, cancelPending: true });
        const connectionController = new AbortController();
        state.connectionAbortController = connectionController;
        state.sessionIdentity = null;
        let attemptMicrophone = null;
        let attemptPc = null;
        let attemptChannel = null;
        const assertCurrentAttempt = () => {
            if (generation !== state.generation || state.closing || connectionController.signal.aborted) {
                throw new DOMException("Stale connection", "AbortError");
            }
        };
        trace(reconnect ? "reconnecting" : "credential-request", reconnect ? { attempt: true } : {});

        try {
            const credentialResponse = await fetch("/api/voice/realtime/session", {
                method: "POST",
                headers: { "Content-Type": "application/json", Accept: "application/json" },
                body: JSON.stringify({
                    client_session_id: sessionId,
                    conversation_id: Number.isSafeInteger(Number(conversationId))
                        && Number(conversationId) > 0 ? Number(conversationId) : null,
                    response_mode: ["fast", "normal", "smart"].includes(context?.response_mode)
                        ? context.response_mode : "normal",
                    think_enabled: context?.think_enabled === true,
                    deep_research_enabled: context?.deep_research_enabled === true,
                }),
                cache: "no-store",
                signal: connectionController.signal,
            });
            const credential = credentialResponse.ok ? await credentialResponse.json() : {};
            if (!credentialResponse.ok || !credential.client_secret) throw new Error("Realtime credential unavailable");
            const identity = credential.session_identity;
            if (
                !identity
                || identity.contract !== "veyro.session-identity.v1"
                || typeof identity.token !== "string"
                || identity.client_session_id !== sessionId
                || !Number.isSafeInteger(Number(identity.conversation_id))
                || Number(identity.conversation_id) <= 0
                || !state.controller?.pinConversation?.(identity.conversation_id, sessionId)
            ) throw new Error("Realtime session identity unavailable");
            state.sessionIdentity = Object.freeze({
                token: identity.token,
                clientSessionId: identity.client_session_id,
                conversationId: Number(identity.conversation_id),
            });
            assertCurrentAttempt();

            attemptMicrophone = await navigator.mediaDevices.getUserMedia({
                audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
            });
            assertCurrentAttempt();
            state.microphone = attemptMicrophone;
            startMicrophoneEnergyMonitor(attemptMicrophone, generation);
            let microphoneLossReported = false;
            attemptMicrophone.getAudioTracks().forEach((track) => {
                track.enabled = !state.muted;
                track.onended = () => {
                    if (microphoneLossReported || generation !== state.generation || state.closing
                        || state.microphone !== attemptMicrophone) return;
                    microphoneLossReported = true;
                    trace("microphone-ended", { reason: "capture-track-ended" });
                    emit("disconnected", { connectionState: "microphone-ended" });
                };
            });

            attemptPc = new RTCPeerConnection();
            assertCurrentAttempt();
            attemptChannel = attemptPc.createDataChannel("oai-events");
            state.pc = attemptPc;
            state.channel = attemptChannel;
            attemptMicrophone.getTracks().forEach((track) => attemptPc.addTrack(track, attemptMicrophone));
            attemptPc.ontrack = (event) => {
                if (generation !== state.generation || state.closing) return;
                state.remoteTrack = event.track;
                event.track.onmute = () => handleRemoteTrackUnavailable("remote-track-muted", generation);
                event.track.onended = () => handleRemoteTrackUnavailable("remote-track-ended", generation);
                state.remoteStream = event.streams[0] || new MediaStream([event.track]);
                if (audio) {
                    audio.srcObject = state.remoteStream;
                    audio.autoplay = false;
                    startRemoteEnergyMonitor(state.remoteStream, generation);
                    if (state.activeResponseId) requestRealtimePlayback(turnForResponse(state.activeResponseId));
                }
            };
            attemptChannel.onmessage = (event) => handleServerEvent(safeJson(event), generation);

            let sessionCreated = false;
            let dataOpen = false;
            let readyResolve;
            let readyReject;
            const ready = new Promise((resolve, reject) => { readyResolve = resolve; readyReject = reject; });
            const abortReady = () => readyReject(new DOMException("Realtime connection cancelled", "AbortError"));
            connectionController.signal.addEventListener("abort", abortReady, { once: true });
            const resolveIfReady = () => { if (sessionCreated && dataOpen) readyResolve(); };
            attemptChannel.onopen = () => { dataOpen = true; resolveIfReady(); };
            const originalHandler = attemptChannel.onmessage;
            attemptChannel.onmessage = (event) => {
                const message = safeJson(event);
                if (message?.type === "session.created") { sessionCreated = true; resolveIfReady(); }
                originalHandler(event);
            };
            attemptChannel.onerror = () => readyReject(new Error("Realtime data channel failed"));
            attemptPc.onconnectionstatechange = () => {
                if (generation !== state.generation || state.closing) return;
                if (["failed", "disconnected"].includes(attemptPc.connectionState)) {
                    emit("disconnected", { connectionState: attemptPc.connectionState });
                }
            };

            trace("connecting", { model: credential.model, transport: credential.transport });
            const offer = await attemptPc.createOffer();
            assertCurrentAttempt();
            await attemptPc.setLocalDescription(offer);
            assertCurrentAttempt();
            const sdpResponse = await fetch("https://api.openai.com/v1/realtime/calls", {
                method: "POST",
                headers: {
                    Authorization: `Bearer ${credential.client_secret}`,
                    "Content-Type": "application/sdp",
                },
                body: offer.sdp,
                signal: connectionController.signal,
            });
            if (!sdpResponse.ok) throw new Error("Realtime negotiation failed");
            await attemptPc.setRemoteDescription({ type: "answer", sdp: await sdpResponse.text() });
            assertCurrentAttempt();
            const timeout = window.setTimeout(() => readyReject(new Error("Realtime session readiness timeout")), 10_000);
            try { await ready; } finally {
                window.clearTimeout(timeout);
                connectionController.signal.removeEventListener("abort", abortReady);
            }
            assertCurrentAttempt();
            trace("connected", { model: credential.model });
            trace("session-ready", { voice: credential.voice });
            emit("session-ready", { model: credential.model, voice: credential.voice });
            return true;
        } catch (error) {
            closePeerResources(attemptPc, attemptChannel);
            stopMicrophone(attemptMicrophone);
            if (state.pc === attemptPc) state.pc = null;
            if (state.channel === attemptChannel) state.channel = null;
            if (state.microphone === attemptMicrophone) state.microphone = null;
            if (generation === state.generation) {
                stopRemoteEnergyMonitor();
                stopMicrophoneEnergyMonitor();
                if (state.remoteTrack) {
                    state.remoteTrack.onmute = null;
                    state.remoteTrack.onended = null;
                    state.remoteTrack = null;
                }
                state.remoteStream = null;
                if (audio) {
                    audio.pause();
                    audio.srcObject = null;
                }
                state.controller?.releaseAudio?.(REALTIME_AUDIO_OWNER);
                state.playbackResponseId = null;
                state.activeResponseId = null;
                state.currentTurn = null;
                state.turns.clear();
                state.ignoredResponses.clear();
                state.sessionIdentity = null;
            }
            throw error;
        } finally {
            if (state.connectionAbortController === connectionController) {
                state.connectionAbortController = null;
            }
        }
    }

    if (audio) {
        audio.addEventListener("playing", () => {
            trace("transport-playing", { responseId: state.activeResponseId });
        });
    }

    const verified = Boolean(window.RTCPeerConnection && navigator.mediaDevices?.getUserMedia && audio);
    window.VeyroRealtimeVoiceProvider = Object.freeze({
        verified,
        connect,
        cancelResponse: interruptActiveResponse,
        setMuted(muted) {
            state.muted = muted === true;
            state.microphone?.getAudioTracks?.().forEach((track) => { track.enabled = !state.muted; });
            if (state.muted) {
                document.dispatchEvent(new CustomEvent("veyro:voice-input-level", {
                    detail: {
                        sessionId: state.sessionId,
                        level: 0,
                        rms: 0,
                        source: "realtime-webrtc-microphone",
                    },
                }));
            }
        },
        pauseOutput() { audio?.pause(); },
        resumeOutput() {
            const turn = turnForResponse(state.activeResponseId) || state.currentTurn;
            if (audio?.srcObject && state.controller?.snapshot?.().audioOwner === REALTIME_AUDIO_OWNER) {
                if (turn && !turn.playbackRequestedAt) turn.playbackRequestedAt = performance.now();
                void state.audioContext?.resume?.().catch(() => {});
                void audio.play().catch((error) => {
                    if (!turn || state.closing || turn.interrupted) return;
                    trace("playback-blocked", { reason: error?.name || "play-rejected" });
                    interruptActiveResponse("playback-blocked");
                    emit("disconnected", { connectionState: "playback-blocked" });
                });
            }
        },
        close() {
            state.closing = true;
            state.generation += 1;
            interruptActiveResponse("close");
            teardownPeer({ keepMicrophone: false });
            state.controller = null;
            state.sessionId = null;
            state.sessionIdentity = null;
            state.currentTurn = null;
            state.turns.clear();
            state.ignoredResponses.clear();
            state.activeResponseId = null;
        },
    });
}());
