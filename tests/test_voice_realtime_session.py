from pathlib import Path

import pytest

from app import _voice_styled_messages
from services import realtime_voice
from services.speech_transcription import speech_transcription_capabilities


ROOT = Path(__file__).resolve().parents[1]
CONTROLLER = (ROOT / "static" / "voice_session_controller.js").read_text(encoding="utf-8")
REALTIME = (ROOT / "static" / "realtime_voice.js").read_text(encoding="utf-8")
VOICE = (ROOT / "static" / "voice_mode.js").read_text(encoding="utf-8")
CHAT = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
SPEECH = (ROOT / "static" / "speech_to_text.js").read_text(encoding="utf-8")
TEMPLATE = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")


def function_scope(source, start, end):
    return source.split(f"function {start}", 1)[1].split(f"function {end}", 1)[0]


def method_scope(source, start, end):
    return source.split(f"        {start} {{", 1)[1].split(f"        {end} {{", 1)[0]


def run_connection_scenario(page, stage):
    return page.evaluate("""async (stage) => {
        const provider = window.VeyroRealtimeVoiceProvider;
        provider.close();
        const originalFetch = window.fetch;
        const originalPeer = window.RTCPeerConnection;
        const mediaDevices = navigator.mediaDevices;
        const originalGetUserMedia = mediaDevices.getUserMedia;
        const counters = {
            microphoneRequests: 0, trackStops: 0, peerCreates: 0,
            peerCloses: 0, channelCreates: 0, channelCloses: 0,
            handlersCleared: false,
        };
        let lastPeer = null;
        let lastChannel = null;
        const track = {
            enabled: true,
            readyState: 'live',
            stop() { counters.trackStops += 1; this.readyState = 'ended'; },
        };
        const stream = new MediaStream();
        Object.defineProperty(stream, 'getTracks', { value: () => [track] });
        Object.defineProperty(stream, 'getAudioTracks', { value: () => [track] });
        const ownership = { owner: null, releases: 0 };
        const controller = {
            pinConversation() { return true; },
            ownAudio(owner) { if (ownership.owner && ownership.owner !== owner) return false; ownership.owner = owner; return true; },
            releaseAudio(owner) {
                if (owner && ownership.owner && ownership.owner !== owner) return false;
                ownership.owner = null;
                ownership.releases += 1;
                return true;
            },
            snapshot() { return { audioOwner: ownership.owner }; },
        };

        class FakePeerConnection {
            constructor() {
                counters.peerCreates += 1;
                if (stage === 'after-microphone') throw new Error('peer constructor failed');
                this.connectionState = 'new';
                lastPeer = this;
            }
            createDataChannel() {
                if (stage === 'after-peer') throw new Error('data channel failed');
                counters.channelCreates += 1;
                lastChannel = {
                    readyState: 'open', onopen: null, onmessage: null, onerror: null, onclose: null,
                    send() {},
                    close() { counters.channelCloses += 1; },
                };
                return lastChannel;
            }
            addTrack() {}
            async createOffer() { return { type: 'offer', sdp: 'test-offer' }; }
            async setLocalDescription() {}
            async setRemoteDescription() {
                queueMicrotask(() => {
                    if (stage === 'readiness') lastChannel?.onerror?.(new Event('error'));
                    else {
                        lastChannel?.onopen?.();
                        lastChannel?.onmessage?.({ data: JSON.stringify({ type: 'session.created' }) });
                    }
                });
            }
            close() {
                counters.peerCloses += 1;
                counters.handlersCleared = this.ontrack === null && this.onconnectionstatechange === null;
                this.connectionState = 'closed';
            }
        }

        Object.defineProperty(mediaDevices, 'getUserMedia', {
            configurable: true,
            value: async () => { counters.microphoneRequests += 1; return stream; },
        });
        window.RTCPeerConnection = FakePeerConnection;
        window.fetch = async (url) => {
            if (url === '/api/voice/realtime/session') {
                if (stage === 'before-microphone') {
                    return new Response('{}', { status: 503, headers: { 'Content-Type': 'application/json' } });
                }
                return new Response(JSON.stringify({
                    client_secret: 'test-ephemeral', model: 'test-realtime',
                    voice: 'test-voice', transport: 'webrtc',
                    session_identity: {
                        contract: 'veyro.session-identity.v1', token: 'test-token',
                        client_session_id: `failure-${stage}`, conversation_id: 401,
                    },
                }), { status: 200, headers: { 'Content-Type': 'application/json' } });
            }
            if (url === 'https://api.openai.com/v1/realtime/calls') {
                return new Response(stage === 'sdp' ? 'failed' : 'test-answer', {
                    status: stage === 'sdp' ? 503 : 200,
                    headers: { 'Content-Type': 'application/sdp' },
                });
            }
            throw new Error(`unexpected fetch ${url}`);
        };

        let errorName = null;
        try {
            await provider.connect({ sessionId: `failure-${stage}`, controller });
        } catch (error) {
            errorName = error.name || 'Error';
        } finally {
            counters.handlersCleared = counters.handlersCleared || Boolean(
                (!lastPeer || (lastPeer.ontrack === null && lastPeer.onconnectionstatechange === null))
                && (!lastChannel || (
                    lastChannel.onopen === null && lastChannel.onmessage === null
                    && lastChannel.onerror === null && lastChannel.onclose === null
                ))
            );
            provider.close();
            window.fetch = originalFetch;
            window.RTCPeerConnection = originalPeer;
            Object.defineProperty(mediaDevices, 'getUserMedia', {
                configurable: true,
                value: originalGetUserMedia,
            });
        }
        return { ...counters, errorName, audioOwner: ownership.owner };
    }""", stage)


def run_realtime_turn_scenario(page, scenario):
    return page.evaluate("""async (scenario) => {
        window.VeyroVoiceMode.close();
        const originalFetch = window.fetch;
        const originalPeer = window.RTCPeerConnection;
        const originalSpeech = window.VeyroSpeechToText;
        const originalPlay = HTMLMediaElement.prototype.play;
        const originalPause = HTMLMediaElement.prototype.pause;
        const mediaDevices = navigator.mediaDevices;
        const originalGetUserMedia = mediaDevices.getUserMedia;
        const counters = {
            credentialRequests: 0, trackStops: 0, peerCloses: 0,
            channelCloses: 0, fallbackStarts: 0, persistenceRequests: 0,
            persistedBodies: [],
        };
        const peers = [];
        const channels = [];
        const tracks = [];

        function microphoneStream() {
            const track = {
                enabled: true, readyState: 'live',
                stop() { counters.trackStops += 1; this.readyState = 'ended'; },
            };
            tracks.push(track);
            const stream = new MediaStream();
            Object.defineProperty(stream, 'getTracks', { value: () => [track] });
            Object.defineProperty(stream, 'getAudioTracks', { value: () => [track] });
            return stream;
        }

        class FakePeerConnection {
            constructor() { this.connectionState = 'new'; peers.push(this); }
            createDataChannel() {
                const channel = {
                    readyState: 'open', onopen: null, onmessage: null, onerror: null, onclose: null,
                    sent: [], send(value) { this.sent.push(JSON.parse(value)); },
                    close() { counters.channelCloses += 1; this.readyState = 'closed'; },
                };
                channels.push(channel);
                return channel;
            }
            addTrack() {}
            async createOffer() { return { type: 'offer', sdp: 'test-offer' }; }
            async setLocalDescription() {}
            async setRemoteDescription() {
                const channel = channels[channels.length - 1];
                queueMicrotask(() => {
                    channel.onopen?.();
                    channel.onmessage?.({ data: JSON.stringify({ type: 'session.created' }) });
                });
            }
            close() { counters.peerCloses += 1; this.connectionState = 'closed'; }
        }

        Object.defineProperty(mediaDevices, 'getUserMedia', {
            configurable: true,
            value: async () => microphoneStream(),
        });
        window.RTCPeerConnection = FakePeerConnection;
        window.VeyroSpeechToText = {
            prepare() {},
            capabilities: async () => ({
                realtime_voice_available: true,
                realtime_voice_full_duplex: true,
            }),
            start: async () => {
                counters.fallbackStarts += 1;
                document.dispatchEvent(new CustomEvent('veyro:speech-statechange', {
                    detail: { state: 'listening' },
                }));
                return true;
            },
            cancel: () => true,
            setMuted: () => false,
            state: () => 'idle',
            hasRetainedMicrophone: () => false,
        };
        HTMLMediaElement.prototype.play = function () {
            return scenario === 'autoplay-blocked'
                ? Promise.reject(new DOMException('Playback requires a gesture', 'NotAllowedError'))
                : Promise.resolve();
        };
        HTMLMediaElement.prototype.pause = function () {};
        window.fetch = async (url, options = {}) => {
            if (url === '/api/voice/realtime/session') {
                counters.credentialRequests += 1;
                if (['disconnect-fallback', 'microphone-loss-fallback'].includes(scenario)
                    && counters.credentialRequests > 1) {
                    return new Response('{}', { status: 503, headers: { 'Content-Type': 'application/json' } });
                }
                const requested = JSON.parse(options.body || '{}');
                return new Response(JSON.stringify({
                    client_secret: 'test-ephemeral', model: 'test-realtime',
                    voice: 'test-voice', transport: 'webrtc',
                    session_identity: {
                        contract: 'veyro.session-identity.v1', token: 'test-token',
                        client_session_id: requested.client_session_id, conversation_id: 401,
                    },
                }), { status: 200, headers: { 'Content-Type': 'application/json' } });
            }
            if (url === '/api/voice/realtime/turn') {
                counters.persistenceRequests += 1;
                counters.persistedBodies.push(JSON.parse(options.body || '{}'));
                return new Response(JSON.stringify({ success: true, conversation_id: 401 }), {
                    status: 200, headers: { 'Content-Type': 'application/json' },
                });
            }
            if (url === 'https://api.openai.com/v1/realtime/calls') {
                return new Response('test-answer', { status: 200, headers: { 'Content-Type': 'application/sdp' } });
            }
            return originalFetch(url);
        };

        const waitFor = async (predicate, label) => {
            for (let attempt = 0; attempt < 200; attempt += 1) {
                if (predicate()) return;
                await new Promise(resolve => setTimeout(resolve, 5));
            }
            throw new Error(`timed out waiting for ${label}`);
        };
        const sendProviderEvent = (message, channel = channels[0]) => {
            channel.onmessage?.({ data: JSON.stringify(message) });
        };

        let result;
        try {
            window.VeyroVoiceMode.open();
            await waitFor(
                () => window.VeyroVoiceDiagnostics.session()?.mode === 'realtime',
                'realtime session',
            );
            const channel = channels[0];
            sendProviderEvent({ type: 'input_audio_buffer.speech_stopped', item_id: 'input-lifecycle' }, channel);
            sendProviderEvent({ type: 'response.created', response: { id: 'resp-lifecycle' } }, channel);

            if (scenario === 'completed' || scenario === 'delayed-completion') {
                sendProviderEvent({ type: 'response.output_audio.delta', response_id: 'resp-lifecycle', delta: 'audio' }, channel);
                sendProviderEvent({ type: 'response.output_audio.done', response_id: 'resp-lifecycle' }, channel);
                sendProviderEvent({ type: 'response.done', response: { id: 'resp-lifecycle', status: 'completed' } }, channel);
                const afterResponseDone = {
                    owner: window.VeyroVoiceDiagnostics.session()?.audioOwner,
                    ui: window.VeyroVoiceMode.state(),
                };
                if (scenario === 'delayed-completion') {
                    await new Promise(resolve => setTimeout(resolve, 30));
                }
                const beforeOutputStopped = {
                    owner: window.VeyroVoiceDiagnostics.session()?.audioOwner,
                    ui: window.VeyroVoiceMode.state(),
                };
                sendProviderEvent({ type: 'output_audio_buffer.stopped', response_id: 'resp-lifecycle' }, channel);
                await waitFor(
                    () => window.VeyroVoiceDiagnostics.session()?.audioOwner === null,
                    'audio release',
                );
                result = {
                    afterResponseDone,
                    beforeOutputStopped,
                    afterOutputStopped: {
                        owner: window.VeyroVoiceDiagnostics.session()?.audioOwner,
                        ui: window.VeyroVoiceMode.state(),
                    },
                };
            } else if (scenario === 'stopped-before-done') {
                sendProviderEvent({ type: 'output_audio_buffer.stopped', response_id: 'resp-lifecycle' }, channel);
                const afterOutputStopped = {
                    owner: window.VeyroVoiceDiagnostics.session()?.audioOwner,
                    ui: window.VeyroVoiceMode.state(),
                };
                sendProviderEvent({ type: 'response.done', response: { id: 'resp-lifecycle', status: 'completed' } }, channel);
                await waitFor(() => window.VeyroVoiceMode.state() === 'listening', 'reordered completion');
                result = {
                    afterOutputStopped,
                    afterResponseDone: {
                        owner: window.VeyroVoiceDiagnostics.session()?.audioOwner,
                        ui: window.VeyroVoiceMode.state(),
                    },
                };
            } else if (scenario === 'stale-events') {
                sendProviderEvent({ type: 'input_audio_buffer.speech_stopped', item_id: 'input-current' }, channel);
                sendProviderEvent({ type: 'response.created', response: { id: 'resp-current' } }, channel);
                sendProviderEvent({ type: 'response.done', response: { id: 'resp-stale', status: 'completed' } }, channel);
                sendProviderEvent({ type: 'output_audio_buffer.stopped', response_id: 'resp-stale' }, channel);
                result = {
                    owner: window.VeyroVoiceDiagnostics.session()?.audioOwner,
                    ui: window.VeyroVoiceMode.state(),
                };
            } else if (scenario === 'stale-input' || scenario === 'duplicate-transcript-events') {
                if (scenario === 'stale-input') {
                    sendProviderEvent({
                        type: 'conversation.item.input_audio_transcription.delta',
                        item_id: 'input-stale', event_id: 'event-stale', delta: 'WRONG',
                    }, channel);
                } else {
                    const duplicate = {
                        type: 'conversation.item.input_audio_transcription.delta',
                        item_id: 'input-lifecycle', event_id: 'event-duplicate', delta: 'Hello',
                    };
                    sendProviderEvent(duplicate, channel);
                    sendProviderEvent(duplicate, channel);
                }
                sendProviderEvent({
                    type: 'conversation.item.input_audio_transcription.completed',
                    item_id: 'input-lifecycle', event_id: 'event-user-final', transcript: 'Hello final',
                }, channel);
                sendProviderEvent({
                    type: 'response.output_audio_transcript.done',
                    response_id: 'resp-lifecycle', event_id: 'event-assistant-final', transcript: 'Answer final',
                }, channel);
                sendProviderEvent({ type: 'response.output_audio.done', response_id: 'resp-lifecycle' }, channel);
                sendProviderEvent({ type: 'response.done', response: { id: 'resp-lifecycle', status: 'completed' } }, channel);
                sendProviderEvent({ type: 'output_audio_buffer.stopped', response_id: 'resp-lifecycle' }, channel);
                await waitFor(() => counters.persistenceRequests === 1, 'isolated transcript persistence');
                result = { persistedBody: counters.persistedBodies[0] };
            } else if (scenario === 'missing-output-stop-track-muted') {
                const remote = microphoneStream();
                const remoteTrack = remote.getAudioTracks()[0];
                peers[0].ontrack?.({ track: remoteTrack, streams: [remote] });
                sendProviderEvent({ type: 'response.output_audio.done', response_id: 'resp-lifecycle' }, channel);
                sendProviderEvent({ type: 'response.done', response: { id: 'resp-lifecycle', status: 'completed' } }, channel);
                remoteTrack.onmute?.();
                await waitFor(() => counters.credentialRequests > 1, 'track recovery reconnect');
                result = {
                    owner: window.VeyroVoiceDiagnostics.session()?.audioOwner,
                    clearSent: channel.sent.some(item => item.type === 'output_audio_buffer.clear'),
                    credentialRequests: counters.credentialRequests,
                };
            } else if (scenario === 'autoplay-blocked') {
                await waitFor(() => counters.credentialRequests > 1, 'autoplay recovery reconnect');
                result = {
                    owner: window.VeyroVoiceDiagnostics.session()?.audioOwner,
                    cancelSent: channel.sent.some(item => item.type === 'response.cancel'),
                    clearSent: channel.sent.some(item => item.type === 'output_audio_buffer.clear'),
                    credentialRequests: counters.credentialRequests,
                };
            } else if (['assistant-late', 'user-late', 'partial-final', 'duplicate-completion'].includes(scenario)) {
                if (scenario === 'assistant-late') {
                    sendProviderEvent({
                        type: 'conversation.item.input_audio_transcription.completed',
                        item_id: 'input-lifecycle', transcript: 'Hello final',
                    }, channel);
                } else if (scenario === 'user-late') {
                    sendProviderEvent({
                        type: 'response.output_audio_transcript.done',
                        response_id: 'resp-lifecycle', transcript: 'Answer final',
                    }, channel);
                } else if (scenario === 'partial-final') {
                    sendProviderEvent({
                        type: 'conversation.item.input_audio_transcription.delta',
                        item_id: 'input-lifecycle', delta: 'Hello par',
                    }, channel);
                    sendProviderEvent({
                        type: 'response.output_audio_transcript.delta',
                        response_id: 'resp-lifecycle', delta: 'Answer par',
                    }, channel);
                } else {
                    sendProviderEvent({
                        type: 'conversation.item.input_audio_transcription.completed',
                        item_id: 'input-lifecycle', transcript: 'Hello final',
                    }, channel);
                    sendProviderEvent({
                        type: 'response.output_audio_transcript.done',
                        response_id: 'resp-lifecycle', transcript: 'Answer final',
                    }, channel);
                }
                sendProviderEvent({ type: 'response.done', response: { id: 'resp-lifecycle', status: 'completed' } }, channel);
                sendProviderEvent({ type: 'output_audio_buffer.stopped', response_id: 'resp-lifecycle' }, channel);
                await new Promise(resolve => setTimeout(resolve, 0));
                const beforeLateFinal = counters.persistenceRequests;
                if (scenario === 'assistant-late' || scenario === 'partial-final') {
                    if (scenario === 'partial-final') {
                        sendProviderEvent({
                            type: 'conversation.item.input_audio_transcription.completed',
                            item_id: 'input-lifecycle', transcript: 'Hello final',
                        }, channel);
                    }
                    sendProviderEvent({
                        type: 'response.output_audio_transcript.done',
                        response_id: 'resp-lifecycle', transcript: 'Answer final',
                    }, channel);
                } else if (scenario === 'user-late') {
                    sendProviderEvent({
                        type: 'conversation.item.input_audio_transcription.completed',
                        item_id: 'input-lifecycle', transcript: 'Hello final',
                    }, channel);
                } else {
                    sendProviderEvent({ type: 'response.done', response: { id: 'resp-lifecycle', status: 'completed' } }, channel);
                    sendProviderEvent({ type: 'output_audio_buffer.stopped', response_id: 'resp-lifecycle' }, channel);
                    sendProviderEvent({
                        type: 'response.output_audio_transcript.done',
                        response_id: 'resp-lifecycle', transcript: 'Answer final',
                    }, channel);
                }
                await waitFor(() => counters.persistenceRequests === 1, 'one persisted turn');
                result = {
                    beforeLateFinal,
                    persistenceRequests: counters.persistenceRequests,
                    persistedBody: counters.persistedBodies[0],
                };
            } else if (scenario === 'interrupted') {
                sendProviderEvent({ type: 'input_audio_buffer.speech_started' }, channel);
                sendProviderEvent({ type: 'response.done', response: { id: 'resp-lifecycle', status: 'cancelled' } }, channel);
                sendProviderEvent({ type: 'output_audio_buffer.stopped', response_id: 'resp-lifecycle' }, channel);
                result = {
                    owner: window.VeyroVoiceDiagnostics.session()?.audioOwner,
                    ui: window.VeyroVoiceMode.state(),
                    cancelSent: channel.sent.some(item => item.type === 'response.cancel'),
                    clearSent: channel.sent.some(item => item.type === 'output_audio_buffer.clear'),
                    persistenceRequests: counters.persistenceRequests,
                };
            } else if (scenario === 'disconnect-fallback' || scenario === 'microphone-loss-fallback') {
                if (scenario === 'microphone-loss-fallback') {
                    tracks[0].readyState = 'ended';
                    tracks[0].onended?.();
                } else {
                    peers[0].connectionState = 'disconnected';
                    peers[0].onconnectionstatechange?.();
                }
                await waitFor(
                    () => window.VeyroVoiceDiagnostics.session()?.mode === 'fallback'
                        && counters.fallbackStarts === 1,
                    'standard fallback',
                );
                result = {
                    owner: window.VeyroVoiceDiagnostics.session()?.audioOwner,
                    mode: window.VeyroVoiceDiagnostics.session()?.mode,
                    ui: window.VeyroVoiceMode.state(),
                    fallbackStarts: counters.fallbackStarts,
                    credentialRequests: counters.credentialRequests,
                    trackStops: counters.trackStops,
                    peerCloses: counters.peerCloses,
                };
            }
        } finally {
            window.VeyroVoiceMode.close();
            window.fetch = originalFetch;
            window.RTCPeerConnection = originalPeer;
            window.VeyroSpeechToText = originalSpeech;
            HTMLMediaElement.prototype.play = originalPlay;
            HTMLMediaElement.prototype.pause = originalPause;
            Object.defineProperty(mediaDevices, 'getUserMedia', {
                configurable: true,
                value: originalGetUserMedia,
            });
        }
        return { ...result, counters };
    }""", scenario)


def test_transcription_socket_is_not_misadvertised_as_full_duplex_voice(monkeypatch):
    monkeypatch.setattr(realtime_voice, "OPENAI_API_KEY", "")
    capabilities = speech_transcription_capabilities()
    assert capabilities["voice_capability_contract"] == "veyro.voice.capabilities.v1"
    assert capabilities["live_transcription_available"] == capabilities["available"]
    assert capabilities["live_transcription_transport"] == "websocket"
    assert capabilities["live_transport"] == "websocket"
    assert capabilities["live_interim"] == capabilities["available"]
    assert capabilities["realtime_voice_available"] is False
    assert capabilities["realtime_voice_full_duplex"] is False
    assert capabilities["realtime_voice_status"] == "not_configured"
    assert capabilities["realtime_voice_reason"] == "openai_realtime_not_configured"


def test_configured_realtime_capability_is_explicit_without_activating_it(monkeypatch):
    monkeypatch.setattr(realtime_voice, "OPENAI_API_KEY", "test-only-no-network")
    capabilities = realtime_voice.realtime_voice_capabilities()
    assert capabilities["realtime_voice_status"] == "available"
    assert capabilities["realtime_voice_available"] is True
    assert capabilities["realtime_voice_full_duplex"] is True
    assert capabilities["realtime_voice_reason"] is None


def test_session_controller_loads_before_voice_mode_and_has_complete_state_model():
    assert TEMPLATE.index("voice_session_controller.js") < TEMPLATE.index("voice_mode.js")
    for state in (
        "IDLE", "CONNECTING", "LISTENING", "USER_SPEAKING", "PROCESSING",
        "AI_SPEAKING", "INTERRUPTING", "RECONNECTING", "ERROR", "CLOSED",
    ):
        assert f'{state}: "' in CONTROLLER
    for owned_field in (
        "sessionId", "connectionState", "microphoneOwner", "audioOwner",
        "interruptionGeneration", "reconnectAttempts", "activeResponseId",
        "transcriptEvents", "audioBuffers",
    ):
        assert f"this.{owned_field}" in CONTROLLER


def test_realtime_selection_requires_both_server_capability_and_verified_adapter():
    selector = method_scope(CONTROLLER, "async selectExecutionPath()", "transition(nextState)")
    assert "capabilities.realtime_voice_available === true" in selector
    assert "capabilities.realtime_voice_full_duplex === true" in selector
    assert "adapter?.verified === true" in selector
    assert 'this.mode = "fallback"' in selector
    assert 'trace("fallback-mode"' in selector


def test_connection_cleanup_contract_is_abortable_idempotent_and_partial_safe():
    teardown = function_scope(REALTIME, "teardownPeer({ keepMicrophone = false, cancelPending = true } = {})", "connect({")
    connection = REALTIME.split("async function connect({", 1)[1].split(
        "window.VeyroRealtimeVoiceProvider", 1
    )[0]
    for cleanup in (
        "state.connectionAbortController?.abort()",
        "closePeerResources(state.pc, state.channel)",
        "stopMicrophone(state.microphone)",
        "state.controller?.releaseAudio?.(REALTIME_AUDIO_OWNER)",
        "state.turns.clear()",
        "state.ignoredResponses.clear()",
    ):
        assert cleanup in teardown
    assert 'signal: connectionController.signal' in connection
    assert "assertCurrentAttempt()" in connection
    assert "closePeerResources(attemptPc, attemptChannel)" in connection
    assert "stopMicrophone(attemptMicrophone)" in connection
    assert "if (state.pc === attemptPc) state.pc = null" in connection
    assert "if (state.microphone === attemptMicrophone) state.microphone = null" in connection
    assert "adapter.close?.()" in CONTROLLER


def test_response_generation_completion_does_not_release_audible_output():
    response_done = REALTIME.rsplit('if (type === "response.done")', 1)[1].split(
        'if (type === "output_audio_buffer.stopped")', 1
    )[0]
    output_stopped = REALTIME.split('if (type === "output_audio_buffer.stopped")', 1)[1].split(
        'if (type === "error")', 1
    )[0]
    assert "completeRemoteOutput" not in response_done
    assert "finalizeCompletedTurn" in response_done
    assert "completeRemoteOutput(turn" in output_stopped
    assert "state.playbackResponseId" in REALTIME
    assert 'emit("output-complete"' in REALTIME
    assert 'detail.type === "output-complete"' in VOICE
    assert "setState(STATE.LISTENING" in VOICE.split(
        'detail.type === "output-complete"', 1
    )[1].split('detail.type === "interrupted"', 1)[0]


def test_realtime_completion_requires_both_response_and_transport_boundaries():
    finalizer = function_scope(
        REALTIME, 'finalizeCompletedTurn(turn, reason = "buffer-stopped")',
        'completeRemoteOutput(turn, reason = "buffer-stopped")',
    )
    output = function_scope(
        REALTIME, 'completeRemoteOutput(turn, reason = "buffer-stopped")',
        'interruptActiveResponse(reason = "user-speech")',
    )
    assert "!turn.responseComplete || !turn.outputComplete" in finalizer
    assert "turn.completionEmitted" in finalizer
    assert "return finalizeCompletedTurn(turn, reason)" in output
    assert "state.controller?.releaseAudio?.(REALTIME_AUDIO_OWNER)" in output


def test_stale_response_ids_and_microphone_loss_are_state_aware():
    response_lookup = function_scope(REALTIME, "turnForResponse(responseId)", "turnForInput(itemId)")
    microphone = REALTIME.split("let microphoneLossReported = false", 1)[1].split(
        "attemptPc = new RTCPeerConnection()", 1
    )[0]
    stop = function_scope(REALTIME, "stopMicrophone(stream)", "closePeerResources(pc, channel)")
    assert "if (responseId) return mostRecentTurn" in response_lookup
    assert "|| state.currentTurn" not in response_lookup.split("if (responseId)", 1)[1].split("return state.currentTurn", 1)[0]
    assert "track.onended = () =>" in microphone
    assert 'emit("disconnected", { connectionState: "microphone-ended" })' in microphone
    assert "track.onended = null" in stop


def test_input_item_ids_and_provider_event_ids_isolate_transcript_updates():
    input_lookup = function_scope(REALTIME, "turnForInput(itemId)", "claimProviderEvent(turn, message)")
    dedupe = function_scope(REALTIME, "claimProviderEvent(turn, message)", "persistTurn(turn)")
    assert "if (itemId)" in input_lookup
    assert "if (!unbound) return null" in input_lookup
    assert "unbound.inputItemId = itemId" in input_lookup
    assert "turn.processedEventIds.has(eventId)" in dedupe
    assert "turn.processedEventIds.size > 128" in dedupe


def test_reconnect_preserves_the_immutable_realtime_context_snapshot():
    reconnect = method_scope(CONTROLLER, "async reconnect()", "close({ silent = false } = {})")
    assert "this.sessionContext" in reconnect
    assert "context: this.sessionContext" in reconnect
    assert "this.sessionContext = Object.freeze" in CONTROLLER
    assert "voiceSessionConfig()" in CHAT
    assert "response_mode: normaliseResponseMode(responseMode)" in CHAT
    assert "context: window.VeyroConversationContext?.voiceSessionConfig?.()" in VOICE
    connection = REALTIME.split("async function connect({", 1)[1].split(
        "window.VeyroRealtimeVoiceProvider", 1
    )[0]
    for field in ("response_mode", "think_enabled", "deep_research_enabled"):
        assert field in connection


def test_track_loss_and_autoplay_rejection_use_state_aware_cleanup_not_a_completion_timer():
    recovery = function_scope(
        REALTIME, "handleRemoteTrackUnavailable(reason, generation)",
        'finalizeCompletedTurn(turn, reason = "buffer-stopped")',
    )
    playback = function_scope(REALTIME, "requestRealtimePlayback(turn)", "handleRemoteTrackUnavailable(reason")
    assert "turn?.responseComplete && turn.audioGenerationComplete" in recovery
    assert "completeRemoteOutput(turn, reason)" in recovery
    assert 'emit("disconnected"' in recovery
    assert 'trace("playback-blocked"' in playback
    assert 'interruptActiveResponse("playback-blocked")' in playback
    assert "setTimeout" not in recovery


def test_realtime_persistence_waits_for_both_final_transcripts_and_pinned_identity():
    persist = function_scope(REALTIME, "persistTurn(turn)", "reportPerformance(turn)")
    assert "turn.userTranscriptFinal" in persist
    assert "turn.assistantTranscriptFinal" in persist
    assert "turn.responseComplete" in persist
    assert "turn.outputComplete" in persist
    assert "turn.interrupted" in persist
    assert "turn.sessionIdentity?.token" in persist
    assert "session_token: turn.sessionIdentity.token" in persist
    assert "conversation_id: turn.sessionIdentity.conversationId" in persist
    assert "client_session_id: turn.sessionIdentity.clientSessionId" in persist
    assert "MAX_PERSISTENCE_ATTEMPTS" in persist
    assert "PERSISTENCE_RETRY_DELAYS_MS" in persist
    assert "error?.retryable !== false" in persist


def test_late_transcript_events_recheck_persistence_without_treating_partials_as_final():
    assert "userTranscriptFinal: false" in REALTIME
    assert "assistantTranscriptFinal: false" in REALTIME
    user_final = REALTIME.split(
        'type === "conversation.item.input_audio_transcription.completed"', 1
    )[1].split('type === "response.created"', 1)[0]
    assistant_final = REALTIME.split(
        'type === "response.output_audio_transcript.done"', 1
    )[1].split('type === "response.output_audio.done"', 1)[0]
    response_done = REALTIME.rsplit('if (type === "response.done")', 1)[1].split(
        'type === "output_audio_buffer.stopped"', 1
    )[0]
    assert 'typeof message.transcript === "string"' in user_final
    assert "turn.userTranscriptFinal = Boolean(finalTranscript.trim())" in user_final
    assert "void persistTurn(turn)" in user_final
    assert 'typeof message.transcript === "string"' in assistant_final
    assert "turn.assistantTranscriptFinal = Boolean(finalTranscript.trim())" in assistant_final
    assert "void persistTurn(turn)" in assistant_final
    assert "void persistTurn(turn)" in response_done


def test_persisted_turn_does_not_visually_redirect_a_switched_chat():
    handler = CHAT.split(
        'document.addEventListener("veyro:realtime-voice-event"', 1
    )[1].split("const siteAnnouncement", 1)[0]
    assert "persistedConversationId" in handler
    assert "conversationIsVisible" in handler
    assert "if (!conversationIsVisible)" in handler
    hidden_branch = handler.split("if (!conversationIsVisible)", 1)[1].split(
        "const alreadyRendered", 1
    )[0]
    assert "loadConversations()" in hidden_branch
    assert "addMessage(" not in hidden_branch


def test_interruption_and_disconnect_cleanup_cannot_share_realtime_output_with_fallback():
    interruption = function_scope(REALTIME, "interruptActiveResponse(reason = \"user-speech\")", "handleServerEvent(message")
    reconnect = method_scope(CONTROLLER, "async reconnect()", "close({ silent = false } = {})")
    assert "state.playbackResponseId = null" in interruption
    assert "state.controller?.releaseAudio?.(REALTIME_AUDIO_OWNER)" in interruption
    fallback = reconnect.split('this.mode = "fallback"', 1)[1]
    assert fallback.index("this.adapter?.close?.()") < fallback.index('this.microphoneOwner = "voice-session"')
    assert fallback.index("this.releaseAudio()") < fallback.index('transition(STATES.LISTENING)')


@pytest.mark.parametrize(
    ("stage", "microphone_requests", "track_stops", "peer_closes", "channel_closes"),
    [
        ("before-microphone", 0, 0, 0, 0),
        ("after-microphone", 1, 1, 0, 0),
        ("after-peer", 1, 1, 1, 0),
        ("sdp", 1, 1, 1, 1),
        ("readiness", 1, 1, 1, 1),
    ],
)
def test_partial_realtime_connection_failures_release_every_acquired_resource(
    ui, stage, microphone_requests, track_stops, peer_closes, channel_closes,
):
    page, _client, errors = ui
    result = run_connection_scenario(page, stage)
    assert result["errorName"]
    assert result["microphoneRequests"] == microphone_requests
    assert result["trackStops"] == track_stops
    assert result["peerCloses"] == peer_closes
    assert result["channelCloses"] == channel_closes
    assert result["handlersCleared"] is True
    assert result["audioOwner"] is None
    assert errors == []


def test_successful_realtime_cleanup_is_idempotent(ui):
    page, _client, errors = ui
    result = page.evaluate("""async () => {
        const provider = window.VeyroRealtimeVoiceProvider;
        provider.close();
        const originalFetch = window.fetch;
        const originalPeer = window.RTCPeerConnection;
        const mediaDevices = navigator.mediaDevices;
        const originalGetUserMedia = mediaDevices.getUserMedia;
        const counters = { trackStops: 0, peerCloses: 0, channelCloses: 0 };
        const track = { enabled: true, stop() { counters.trackStops += 1; } };
        const stream = new MediaStream();
        Object.defineProperty(stream, 'getTracks', { value: () => [track] });
        Object.defineProperty(stream, 'getAudioTracks', { value: () => [track] });
        let channel;
        class FakePeerConnection {
            constructor() { this.connectionState = 'new'; }
            createDataChannel() {
                channel = {
                    readyState: 'open', onopen: null, onmessage: null, onerror: null, onclose: null,
                    send() {}, close() { counters.channelCloses += 1; },
                };
                return channel;
            }
            addTrack() {}
            async createOffer() { return { type: 'offer', sdp: 'offer' }; }
            async setLocalDescription() {}
            async setRemoteDescription() {
                queueMicrotask(() => {
                    channel.onopen?.();
                    channel.onmessage?.({ data: JSON.stringify({ type: 'session.created' }) });
                });
            }
            close() { counters.peerCloses += 1; }
        }
        Object.defineProperty(mediaDevices, 'getUserMedia', {
            configurable: true, value: async () => stream,
        });
        window.RTCPeerConnection = FakePeerConnection;
        window.fetch = async (url) => url === '/api/voice/realtime/session'
            ? new Response(JSON.stringify({
                client_secret: 'test-ephemeral', model: 'test', voice: 'test', transport: 'webrtc',
                session_identity: {
                    contract: 'veyro.session-identity.v1', token: 'test-token',
                    client_session_id: 'idempotent-cleanup', conversation_id: 401,
                },
            }), { status: 200, headers: { 'Content-Type': 'application/json' } })
            : new Response('answer', { status: 200 });
        const controller = {
            pinConversation() { return true; },
            releaseAudio() { return true; },
            snapshot() { return { audioOwner: null }; },
        };
        try {
            await provider.connect({ sessionId: 'idempotent-cleanup', controller });
            provider.close();
            provider.close();
        } finally {
            window.fetch = originalFetch;
            window.RTCPeerConnection = originalPeer;
            Object.defineProperty(mediaDevices, 'getUserMedia', {
                configurable: true, value: originalGetUserMedia,
            });
        }
        return counters;
    }""")
    assert result == {"trackStops": 1, "peerCloses": 1, "channelCloses": 1}
    assert errors == []


@pytest.mark.parametrize("scenario", ["completed", "delayed-completion"])
def test_realtime_response_waits_for_actual_output_stop_before_listening(ui, scenario):
    page, _client, errors = ui
    result = run_realtime_turn_scenario(page, scenario)
    assert result["afterResponseDone"]["owner"] == "REALTIME_REMOTE_AUDIO"
    assert result["afterResponseDone"]["ui"] != "listening"
    assert result["beforeOutputStopped"] == result["afterResponseDone"]
    assert result["afterOutputStopped"] == {"owner": None, "ui": "listening"}
    assert errors == []


def test_reordered_output_stop_waits_for_response_completion_before_listening(ui):
    page, _client, errors = ui
    result = run_realtime_turn_scenario(page, "stopped-before-done")
    assert result["afterOutputStopped"]["owner"] is None
    assert result["afterOutputStopped"]["ui"] != "listening"
    assert result["afterResponseDone"] == {"owner": None, "ui": "listening"}
    assert errors == []


def test_stale_realtime_events_do_not_complete_current_response(ui):
    page, _client, errors = ui
    result = run_realtime_turn_scenario(page, "stale-events")
    assert result["owner"] == "REALTIME_REMOTE_AUDIO"
    assert result["ui"] != "listening"
    assert errors == []


@pytest.mark.parametrize("scenario", ["stale-input", "duplicate-transcript-events"])
def test_realtime_transcript_events_are_isolated_and_deduplicated(ui, scenario):
    page, _client, errors = ui
    result = run_realtime_turn_scenario(page, scenario)
    assert result["persistedBody"]["user_transcript"] == "Hello final"
    assert result["persistedBody"]["assistant_transcript"] == "Answer final"
    assert errors == []


def test_missing_output_stop_recovers_only_after_verified_remote_track_loss(ui):
    page, _client, errors = ui
    result = run_realtime_turn_scenario(page, "missing-output-stop-track-muted")
    assert result["owner"] is None
    assert result["clearSent"] is True
    assert result["credentialRequests"] > 1
    assert errors == []


def test_autoplay_rejection_cancels_remote_audio_before_recovery(ui):
    page, _client, errors = ui
    result = run_realtime_turn_scenario(page, "autoplay-blocked")
    assert result["owner"] is None
    assert result["cancelSent"] is True
    assert result["clearSent"] is True
    assert result["credentialRequests"] > 1
    assert errors == []


def test_interrupted_realtime_response_releases_output_and_ignores_late_completion(ui):
    page, _client, errors = ui
    result = run_realtime_turn_scenario(page, "interrupted")
    assert result["owner"] is None
    assert result["ui"] == "listening"
    assert result["cancelSent"] is True
    assert result["clearSent"] is True
    assert result["persistenceRequests"] == 0
    assert errors == []


@pytest.mark.parametrize("scenario", ["assistant-late", "user-late", "partial-final"])
def test_realtime_turn_waits_for_late_final_transcripts(ui, scenario):
    page, _client, errors = ui
    result = run_realtime_turn_scenario(page, scenario)
    assert result["beforeLateFinal"] == 0
    assert result["persistenceRequests"] == 1
    assert result["persistedBody"]["user_transcript"] == "Hello final"
    assert result["persistedBody"]["assistant_transcript"] == "Answer final"
    assert result["persistedBody"]["conversation_id"] == 401
    assert errors == []


def test_duplicate_realtime_completion_events_request_persistence_once(ui):
    page, _client, errors = ui
    result = run_realtime_turn_scenario(page, "duplicate-completion")
    assert result["persistenceRequests"] == 1
    assert errors == []


def test_disconnect_during_speech_cleans_realtime_before_standard_fallback(ui):
    page, _client, errors = ui
    result = run_realtime_turn_scenario(page, "disconnect-fallback")
    assert result["mode"] == "fallback"
    assert result["owner"] is None
    assert result["ui"] == "listening"
    assert result["fallbackStarts"] == 1
    assert result["credentialRequests"] == 3
    assert result["trackStops"] == 1
    assert result["peerCloses"] >= 1
    assert errors == []


def test_microphone_permission_loss_uses_bounded_recovery_then_safe_fallback(ui):
    page, _client, errors = ui
    result = run_realtime_turn_scenario(page, "microphone-loss-fallback")
    assert result["mode"] == "fallback"
    assert result["owner"] is None
    assert result["ui"] == "listening"
    assert result["fallbackStarts"] == 1
    assert result["trackStops"] == 1
    assert errors == []


def test_reconnect_is_bounded_and_exhaustion_returns_to_fallback():
    reconnect = method_scope(CONTROLLER, "async reconnect()", "close({ silent = false } = {})")
    assert "MAX_RECONNECT_ATTEMPTS = 2" in CONTROLLER
    assert "this.reconnectAttempts < MAX_RECONNECT_ATTEMPTS" in reconnect
    assert 'this.mode = "fallback"' in reconnect
    assert 'reason: "reconnect_exhausted"' in reconnect


def test_voice_session_reuses_one_microphone_with_echo_protection():
    assert "retainMicrophone: true" in VOICE
    assert "usableRetainedSpeechStream() || await navigator.mediaDevices.getUserMedia" in SPEECH
    assert SPEECH.count("navigator.mediaDevices.getUserMedia") == 1
    for constraint in ("echoCancellation: true", "noiseSuppression: true", "autoGainControl: true"):
        assert constraint in SPEECH
    assert "monitorSpeechLevels" in SPEECH
    assert "hasRetainedMicrophone" in SPEECH
    assert 'new CustomEvent("veyro:speech-interim"' in SPEECH
    assert 'document.addEventListener("veyro:speech-interim"' in VOICE


def test_confident_barge_in_invalidates_audio_and_request_before_new_listening():
    barge = function_scope(VOICE, "interruptForUserSpeech(detectedAt, threshold)", "speechServiceError(response)")
    for action in (
        'sessionController?.interrupt()', 'abortOwnedAsk("barge-in")',
        "operationId += 1", "releasePlayback()", "void startRecording()",
    ):
        assert action in barge
    assert barge.index('abortOwnedAsk("barge-in")') < barge.index("releasePlayback()")
    assert barge.index("releasePlayback()") < barge.index("void startRecording()")
    assert 'voiceTrace("barge-in"' in barge
    assert 'voiceTrace("response-cancelled"' in barge


def test_echo_guard_is_stricter_during_ai_playback():
    assert "SPEAKING_MIN_THRESHOLD: 0.060" in VOICE
    assert "THINKING_MIN_THRESHOLD: 0.032" in VOICE
    assert "SPEAKING_CONFIRM_MS: 220" in VOICE
    assert "SPEAKING_ATTACK_GUARD_MS: 140" in VOICE
    assert "THINKING_CONFIRM_MS: 180" in VOICE


def test_audio_has_one_central_owner_and_all_cleanup_paths_release_it():
    assert "if (this.audioOwner && this.audioOwner !== owner) return false" in CONTROLLER
    release = function_scope(VOICE, "releasePlayback()", "abortOwnedAsk(reason)")
    assert "sessionController?.releaseAudio()" in release
    assert "ownAudio(AUDIO_OWNERS.CLOUD_TTS)" in VOICE
    assert "ownAudio(AUDIO_OWNERS.BROWSER_SPEECH)" in VOICE
    assert 'voiceTrace("audio-owner-rejected"' in VOICE


def test_audio_owner_acquisition_rejection_and_cleanup_are_deterministic(ui):
    page, _client, errors = ui
    result = page.evaluate("""() => {
        const owners = window.VeyroVoiceSession.audioOwners;
        const controller = window.VeyroVoiceSession.create();
        controller.closed = false;
        controller.sessionId = "ownership-test";
        const cloud = controller.ownAudio(owners.CLOUD_TTS);
        const rejected = controller.ownAudio(owners.BROWSER_SPEECH);
        const wrongRelease = controller.releaseAudio(owners.BROWSER_SPEECH);
        const cloudRelease = controller.releaseAudio(owners.CLOUD_TTS);
        const browser = controller.ownAudio(owners.BROWSER_SPEECH);
        controller.interrupt();
        return {
            cloud, rejected, wrongRelease, cloudRelease, browser,
            finalOwner: controller.snapshot().audioOwner,
            generation: controller.snapshot().interruptionGeneration,
        };
    }""")
    assert result == {
        "cloud": True,
        "rejected": False,
        "wrongRelease": False,
        "cloudRelease": True,
        "browser": True,
        "finalOwner": None,
        "generation": 1,
    }
    assert errors == []


def test_latency_contract_uses_monotonic_stage_boundaries_and_bounded_private_storage():
    assert "performance.now()" in VOICE
    assert 'markTiming("t6", diagnostics.ttsObjectUrlReadyAt)' in VOICE
    assert 'markTiming("t7", diagnostics.audioPlayCalledAt)' in VOICE
    assert 'markTiming("t8", diagnostics.audiblePlaybackStartedAt)' in VOICE
    assert "DIAGNOSTIC_LIMIT = 20" in CONTROLLER
    assert "full transcript" not in CONTROLLER.lower()
    assert "DIAGNOSTIC_EVENT_LIMIT = 120" in CONTROLLER
    assert "recordDiagnosticEvent" in CONTROLLER
    assert "diagnosticComparison" in CONTROLLER
    assert "transcript" not in CONTROLLER.split("function recordDiagnosticEvent", 1)[1].split(
        "function median", 1
    )[0].lower()
    assert 'pipeline: "realtime"' in REALTIME
    assert 'pipeline: "fallback"' in VOICE
    assert 'trace("provider-error"' in REALTIME
    assert "recordDiagnosticEvent" in CONTROLLER.split("function trace(event, detail = {})", 1)[1].split(
        "function createSessionId", 1
    )[0]


def test_missing_latency_events_remain_unknown_and_diagnostics_are_bounded(ui):
    page, _client, errors = ui
    reports = page.evaluate("""() => {
        const diagnostics = window.VeyroVoiceSession.diagnostics;
        diagnostics.clear();
        for (let index = 0; index < 25; index += 1) {
            diagnostics.record({
                correlationId: `voice-test-${index}`,
                pipeline: "fallback",
                vadDelayMs: index,
                sttDelayMs: null,
            });
        }
        return diagnostics.recent();
    }""")
    assert len(reports) == 20
    assert reports[0]["correlationId"] == "voice-test-5"
    assert reports[-1]["sttDelayMs"] is None
    assert "transcript" not in reports[-1]
    assert errors == []


def test_mute_stop_and_close_cover_microphone_request_and_audio_owners():
    assert 'id="voiceModeMute"' in TEMPLATE
    mute = function_scope(VOICE, "toggleMute()", "stopAudio()")
    stop = function_scope(VOICE, "stopAudio()", "retry()")
    close = function_scope(VOICE, "close()", "showError(message")
    assert "VeyroSpeechToText?.setMuted" in mute
    assert "clearBargeInMonitor()" in mute
    assert 'abortOwnedAsk("stop")' in stop
    assert "VeyroSpeechToText?.cancel" in stop
    assert 'abortOwnedAsk("close")' in close
    assert "hasRetainedMicrophone" in close
    assert "sessionController?.close()" in close


def test_interruption_metric_and_required_debug_events_are_present():
    assert "interruptionLatencyMs" in VOICE
    assert "diagnostics.interruptT0" in VOICE
    assert "diagnostics.interruptT1" in VOICE
    for event in (
        "listening", "user-speech-start", "user-speech-end", "response-start",
        "first-audio", "playing", "barge-in", "response-cancelled",
        "response-ended", "listening-resumed",
    ):
        assert f'voiceTrace("{event}"' in VOICE
    for event in ("session-connect", "session-ready", "reconnecting", "fallback-mode"):
        assert f'trace("{event}"' in CONTROLLER


def test_voice_response_style_is_scoped_and_does_not_mutate_typed_messages():
    typed_messages = [
        {"role": "system", "content": "Base behavior."},
        {"role": "user", "content": "Explain queues."},
    ]
    styled = _voice_styled_messages(typed_messages)
    assert typed_messages[0]["content"] == "Base behavior."
    assert styled is not typed_messages
    assert styled[0]["content"].startswith("Base behavior.")
    assert "Voice Mode" in styled[0]["content"]
    assert "Answer directly in the first sentence" in styled[0]["content"]
    assert "do not" in styled[0]["content"]
    assert "natural spoken sentences" in styled[0]["content"]
    assert styled[1] == typed_messages[1]
