"""Installed-Edge Voice smoke test using the browser's native CDP endpoint.

This intentionally avoids Playwright/Selenium and never uses a real microphone
or provider. It validates the actual page, DOM, and JavaScript state machine.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time

import pytest
import requests
from websockets.sync.client import connect as websocket_connect


EDGE_PATHS = (
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
)


def _edge_path():
    configured = os.environ.get("VEYRO_TEST_BROWSER_EXECUTABLE")
    candidates = (Path(configured),) if configured else EDGE_PATHS
    return next((path for path in candidates if path.is_file()), None)


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class CdpPage:
    def __init__(self, websocket_url):
        self.socket = websocket_connect(websocket_url, open_timeout=5, close_timeout=2)
        self.next_id = 0
        self.events = []
        target = self.call("Target.createTarget", {"url": "about:blank"})["targetId"]
        self.target_id = target
        self.session_id = self.call(
            "Target.attachToTarget", {"targetId": target, "flatten": True}
        )["sessionId"]
        for domain in ("Page", "Runtime", "Log", "Network"):
            self.call(f"{domain}.enable", session_id=self.session_id)

    def close(self):
        try:
            self.call("Target.closeTarget", {"targetId": self.target_id})
        finally:
            self.socket.close()

    def call(self, method, params=None, *, session_id=None, timeout=10):
        self.next_id += 1
        request_id = self.next_id
        payload = {"id": request_id, "method": method, "params": params or {}}
        if session_id:
            payload["sessionId"] = session_id
        self.socket.send(json.dumps(payload))
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            message = json.loads(self.socket.recv(timeout=max(0.1, deadline - time.monotonic())))
            if message.get("id") == request_id:
                if "error" in message:
                    raise AssertionError(f"CDP {method} failed: {message['error']}")
                return message.get("result", {})
            self.events.append(message)
        raise TimeoutError(f"Timed out waiting for CDP method {method}")

    def evaluate(self, expression, *, await_promise=True):
        result = self.call(
            "Runtime.evaluate",
            {
                "expression": expression,
                "awaitPromise": await_promise,
                "returnByValue": True,
                "userGesture": True,
            },
            session_id=self.session_id,
        )
        if result.get("exceptionDetails"):
            raise AssertionError(result["exceptionDetails"].get("text", "Browser evaluation failed"))
        return result.get("result", {}).get("value")

    def wait_for(self, expression, *, timeout=8):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.evaluate(f"Boolean({expression})"):
                return
            time.sleep(0.05)
        raise TimeoutError(f"Browser condition did not become true: {expression}")

    def runtime_errors(self):
        return [
            event for event in self.events
            if event.get("method") in {"Runtime.exceptionThrown"}
            or (
                event.get("method") == "Log.entryAdded"
                and event.get("params", {}).get("entry", {}).get("level") == "error"
            )
        ]


@pytest.fixture(scope="module")
def installed_edge_page():
    edge = _edge_path()
    if edge is None:
        pytest.skip("Installed Microsoft Edge was not found")
    port = _free_port()
    with tempfile.TemporaryDirectory(prefix="veyro-edge-cdp-", ignore_cleanup_errors=True) as profile:
        process = subprocess.Popen(
            [
                str(edge),
                "--headless=new",
                f"--remote-debugging-port={port}",
                "--remote-allow-origins=*",
                f"--user-data-dir={profile}",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-extensions",
                "--disable-sync",
                "--disable-background-networking",
                "--metrics-recording-only",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            version = None
            for _attempt in range(100):
                if process.poll() is not None:
                    raise RuntimeError("Installed Edge exited before exposing CDP")
                try:
                    response = requests.get(f"http://127.0.0.1:{port}/json/version", timeout=0.2)
                    if response.ok:
                        version = response.json()
                        break
                except requests.RequestException:
                    pass
                time.sleep(0.05)
            if not version:
                raise RuntimeError("Installed Edge did not expose CDP")
            page = CdpPage(version["webSocketDebuggerUrl"])
            yield page, version.get("Browser")
            page.close()
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


def test_installed_edge_runs_voice_ui_state_and_cleanup(
    installed_edge_page, server_url, browser_owner
):
    from app import app
    from database import create_conversation

    page, browser_version = installed_edge_page
    conversation_a = create_conversation(browser_owner, "Edge voice A")
    conversation_b = create_conversation(browser_owner, "Edge voice B")
    client = app.test_client()
    with client.session_transaction() as browser_session:
        browser_session["user_id"] = browser_owner
        browser_session["role"] = "user"
        browser_session["conversation_id"] = conversation_a
    cookie = client.get_cookie(app.config["SESSION_COOKIE_NAME"])
    assert cookie is not None
    page.call(
        "Network.setCookie",
        {"name": cookie.key, "value": cookie.value, "url": server_url},
        session_id=page.session_id,
    )
    page.call(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "window.__veyroEdgeConsoleErrors=[];const e=console.error.bind(console);console.error=(...a)=>{window.__veyroEdgeConsoleErrors.push(a.map(String).join(' '));e(...a);};"},
        session_id=page.session_id,
    )
    page.call("Page.navigate", {"url": server_url}, session_id=page.session_id)
    page.wait_for("document.readyState === 'complete'")
    page.wait_for("window.VeyroVoiceMode && window.VeyroVoiceSession")

    fallback_preference = page.evaluate("""(async () => {
        const waitForSave = async value => {
            for (let attempt = 0; attempt < 100; attempt += 1) {
                const controls = [...document.querySelectorAll('[data-voice-fallback-setting]')];
                if (window.VeyroPreferences.get('voice_fallback_mode') === value
                        && controls.every(control => !control.disabled)) return;
                await new Promise(resolve => setTimeout(resolve, 10));
            }
            throw new Error(`voice fallback preference did not settle on ${value}`);
        };
        const textOnly = document.querySelector('[data-voice-fallback-setting="text_only"]');
        const browser = document.querySelector('[data-voice-fallback-setting="browser"]');
        textOnly.click();
        await waitForSave('text_only');
        const selected = {
            mode: window.VeyroPreferences.get('voice_fallback_mode'),
            dataset: document.documentElement.dataset.voiceFallbackMode,
            textOnlyPressed: textOnly.getAttribute('aria-pressed'),
            browserPressed: browser.getAttribute('aria-pressed'),
        };
        browser.click();
        await waitForSave('browser');
        return {selected, restored: window.VeyroPreferences.get('voice_fallback_mode')};
    })()""")
    assert fallback_preference == {
        "selected": {
            "mode": "text_only",
            "dataset": "text_only",
            "textOnlyPressed": "true",
            "browserPressed": "false",
        },
        "restored": "browser",
    }

    chat_switch = page.evaluate(f"""(async () => {{
        await loadConversation({conversation_b});
        document.dispatchEvent(new CustomEvent('veyro:realtime-voice-event', {{detail:{{
            type:'turn-persisted',conversation_id:{conversation_a},user_message_id:900001,
            assistant_message_id:900002,user_transcript:'HIDDEN_EDGE_VOICE_USER',
            assistant_transcript:'HIDDEN_EDGE_VOICE_ASSISTANT',
        }}}}));
        await new Promise(resolve=>setTimeout(resolve,30));
        const hiddenRendered=document.getElementById('chat').textContent.includes('HIDDEN_EDGE_VOICE');
        await loadConversation({conversation_a});
        document.dispatchEvent(new CustomEvent('veyro:realtime-voice-event', {{detail:{{
            type:'turn-persisted',conversation_id:{conversation_a},user_message_id:900003,
            assistant_message_id:900004,user_transcript:'VISIBLE_EDGE_VOICE_USER',
            assistant_transcript:'VISIBLE_EDGE_VOICE_ASSISTANT',
        }}}}));
        await new Promise(resolve=>setTimeout(resolve,30));
        return {{hiddenRendered,visibleRendered:document.getElementById('chat').textContent.includes('VISIBLE_EDGE_VOICE')}};
    }})()""")
    assert chat_switch == {"hiddenRendered": False, "visibleRendered": True}

    fallback = page.evaluate("""(async () => {
        window.VeyroSpeechToText = {
            capabilities: async () => ({ realtime_voice_available: false, realtime_voice_full_duplex: false }),
            prepare() {},
            start: async () => {
                document.dispatchEvent(new CustomEvent('veyro:speech-statechange', {detail:{state:'listening'}}));
                return true;
            },
            cancel: () => true, setMuted: () => false, state: () => 'idle',
            hasRetainedMicrophone: () => false,
        };
        window.VeyroVoiceMode.open();
        for (let i=0;i<100 && window.VeyroVoiceMode.state() !== 'listening';i++) {
            await new Promise(resolve => setTimeout(resolve, 10));
        }
        const opened = {
            state: window.VeyroVoiceMode.state(),
            overlayHidden: document.getElementById('voiceModeOverlay').hidden,
            owner: window.VeyroVoiceDiagnostics.session()?.audioOwner,
        };
        window.VeyroVoiceMode.close();
        return {opened, closed: {
            state: window.VeyroVoiceMode.state(),
            overlayHidden: document.getElementById('voiceModeOverlay').hidden,
            owner: window.VeyroVoiceDiagnostics.session()?.audioOwner,
        }};
    })()""")
    assert fallback["opened"] == {"state": "listening", "overlayHidden": False, "owner": None}
    assert fallback["closed"]["overlayHidden"] is True
    assert fallback["closed"]["owner"] is None

    scheduled_tts = page.evaluate("""(async () => {
        const realFetch = window.fetch;
        const requests = [];
        const outputSources = [];
        const outputListener = event => outputSources.push(event.detail?.source || null);
        document.addEventListener('veyro:voice-output-level', outputListener);
        const makeWav = (seconds, frequency) => {
            const sampleRate = 24000;
            const frames = Math.round(sampleRate * seconds);
            const bytes = new ArrayBuffer(44 + frames * 2);
            const view = new DataView(bytes);
            const ascii = (offset, value) => [...value].forEach((char, index) =>
                view.setUint8(offset + index, char.charCodeAt(0)));
            ascii(0, 'RIFF'); view.setUint32(4, 36 + frames * 2, true); ascii(8, 'WAVE');
            ascii(12, 'fmt '); view.setUint32(16, 16, true); view.setUint16(20, 1, true);
            view.setUint16(22, 1, true); view.setUint32(24, sampleRate, true);
            view.setUint32(28, sampleRate * 2, true); view.setUint16(32, 2, true);
            view.setUint16(34, 16, true); ascii(36, 'data'); view.setUint32(40, frames * 2, true);
            const edge = Math.round(sampleRate * .04);
            for (let frame = 0; frame < frames; frame += 1) {
                const audible = frame >= edge && frame < frames - edge;
                const sample = audible ? Math.sin(2 * Math.PI * frequency * frame / sampleRate) * .18 : 0;
                view.setInt16(44 + frame * 2, Math.round(sample * 32767), true);
            }
            return new Blob([bytes], {type:'audio/wav'});
        };
        window.fetch = async (url, options={}) => {
            if (url === '/api/speech/synthesis') {
                const body = JSON.parse(options.body || '{}');
                requests.push(body);
                const frequency = requests.length === 1 ? 330 : 440;
                return new Response(makeWav(1.2, frequency), {status:200, headers:{
                    'Content-Type':'audio/wav', 'X-Veyro-Speech-Chunk':'0',
                    'X-Veyro-Speech-Chunk-Count':'1', 'X-Veyro-Speech-Engine':'edge-stable-engine',
                        'X-Veyro-Speech-Provider':'primary', 'X-Veyro-Voice-Profile':'female',
                        'X-Veyro-Provider-Voice':'Kore', 'X-Veyro-Speech-Language':'hinglish',
                        'X-Veyro-Speech-Style-Applied':'true',
                    'X-Veyro-Voice-Correlation-Id':body.correlation_id || '',
                }});
            }
            return realFetch(url, options);
        };
        try {
            window.VeyroVoiceSession.diagnostics.clear();
            window.VeyroVoiceMode.open();
            for (let i=0;i<100 && window.VeyroVoiceMode.state() !== 'listening';i++) {
                await new Promise(resolve => setTimeout(resolve, 10));
            }
            document.dispatchEvent(new CustomEvent('veyro:speech-transcript', {detail:{
                transcript:'Synthetic scheduling check', composerText:'Synthetic scheduling check'
            }}));
            document.dispatchEvent(new CustomEvent('veyro:ask-start', {detail:{
                requestId:77001, message:'Synthetic scheduling check', correlationId:'edge-scheduled-voice'
            }}));
            const stream = event => document.dispatchEvent(new CustomEvent('veyro:ask-stream-event', {
                detail:{requestId:77001,event}
            }));
            stream({type:'content_started',provider:'synthetic',model:'synthetic',provider_attempts:1});
            stream({type:'speakable',sequence:0,text:'The first sentence keeps a continuous voice.'});
            stream({type:'speakable',sequence:1,text:'The second sentence is prefetched without a media restart.'});
            for (let i=0;i<200 && window.VeyroVoiceDiagnostics.cloudAudio().sources.length < 2;i++) {
                await new Promise(resolve => setTimeout(resolve, 10));
            }
            const scheduled = window.VeyroVoiceDiagnostics.cloudAudio();
            await new Promise(resolve => setTimeout(resolve, 50));
            const neuralEngine = window.VeyroVoiceDiagnostics.engine();
            const pauseAccepted = window.VeyroVoiceMode.pause();
            await new Promise(resolve => setTimeout(resolve, 30));
            const paused = {
                accepted:pauseAccepted,
                state:window.VeyroVoiceMode.state(),
                context:window.VeyroVoiceDiagnostics.cloudAudio().contextState,
            };
            const resumeAccepted = await window.VeyroVoiceMode.resume();
            const resumed = {
                accepted:resumeAccepted,
                state:window.VeyroVoiceMode.state(),
                context:window.VeyroVoiceDiagnostics.cloudAudio().contextState,
            };
            document.dispatchEvent(new CustomEvent('veyro:ask-finished', {detail:{
                requestId:77001, success:true,
                reply:'The first sentence keeps a continuous voice. The second sentence is prefetched without a media restart.',
                voiceStreamedSpeech:true,
            }}));
            for (let i=0;i<400 && window.VeyroVoiceMode.state() !== 'listening';i++) {
                await new Promise(resolve => setTimeout(resolve, 10));
            }
            document.dispatchEvent(new CustomEvent('veyro:speech-transcript', {detail:{
                transcript:'Synthetic cancellation check', composerText:'Synthetic cancellation check'
            }}));
            document.dispatchEvent(new CustomEvent('veyro:ask-start', {detail:{
                requestId:77002, message:'Synthetic cancellation check', correlationId:'edge-cancel-voice'
            }}));
            const cancelStream = event => document.dispatchEvent(new CustomEvent('veyro:ask-stream-event', {
                detail:{requestId:77002,event}
            }));
            cancelStream({type:'content_started',provider:'synthetic',model:'synthetic',provider_attempts:1});
            cancelStream({type:'speakable',sequence:0,text:'This scheduled audio must stop immediately.'});
            for (let i=0;i<200 && window.VeyroVoiceDiagnostics.cloudAudio().sources.length < 1;i++) {
                await new Promise(resolve => setTimeout(resolve, 10));
            }
            for (let i=0;i<50 && window.VeyroVoiceMode.state() !== 'speaking';i++) {
                await new Promise(resolve => setTimeout(resolve, 10));
            }
            const beforeStop = window.VeyroVoiceDiagnostics.cloudAudio();
            window.VeyroVoiceMode.stop();
            const cancelled = {
                beforeStop,
                afterStop:window.VeyroVoiceDiagnostics.cloudAudio(),
                state:window.VeyroVoiceMode.state(),
                owner:window.VeyroVoiceDiagnostics.session()?.audioOwner,
            };
            return {
                requests, scheduled, neuralEngine, outputSources,
                events: window.VeyroVoiceSession.diagnostics.events().map(event => event.name),
                completedState:'listening', paused, resumed, cancelled,
            };
        } finally {
            window.VeyroVoiceMode.close();
            window.fetch = realFetch;
            document.removeEventListener('veyro:voice-output-level', outputListener);
        }
    })()""")
    assert len(scheduled_tts["requests"]) == 3
    assert scheduled_tts["requests"][0].get("voice_engine") is None
    assert scheduled_tts["requests"][1]["voice_engine"] == "edge-stable-engine"
    sources = scheduled_tts["scheduled"]["sources"]
    assert [source["key"] for source in sources] == ["stream:0", "stream:1"]
    assert sources[1]["startAt"] == pytest.approx(sources[0]["endAt"], abs=0.002)
    assert scheduled_tts["neuralEngine"]["activeEngine"] == "gemini"
    assert scheduled_tts["neuralEngine"]["model"] == "edge-stable-engine"
    assert scheduled_tts["neuralEngine"]["voiceProfile"] == "female"
    assert scheduled_tts["neuralEngine"]["providerVoice"] == "Kore"
    assert scheduled_tts["neuralEngine"]["language"] == "hinglish"
    assert scheduled_tts["neuralEngine"]["providerStyleApplied"] is True
    assert scheduled_tts["neuralEngine"]["providerSwitchOccurred"] is False
    assert scheduled_tts["events"].count("audio-scheduled") == 3
    assert scheduled_tts["events"].count("playback-ended") == 2
    assert "scheduled-cloud-tts" in scheduled_tts["outputSources"]
    assert scheduled_tts["completedState"] == "listening"
    assert scheduled_tts["paused"] == {"accepted": True, "state": "speaking_paused", "context": "suspended"}
    assert scheduled_tts["resumed"] == {"accepted": True, "state": "speaking", "context": "running"}
    assert len(scheduled_tts["cancelled"]["beforeStop"]["sources"]) == 1
    assert scheduled_tts["cancelled"]["afterStop"]["sources"] == []
    assert scheduled_tts["cancelled"]["state"] == "speaking_stopped"
    assert scheduled_tts["cancelled"]["owner"] is None

    browser_fallback_diag = page.evaluate("""(async () => {
        const realFetch = window.fetch;
        const realUtterance = window.SpeechSynthesisUtterance;
        const speech = window.speechSynthesis;
        const realSpeak = speech.speak;
        const realCancel = speech.cancel;
        const realGetVoices = speech.getVoices;
        let speakCount = 0;
        class FakeUtterance {
            constructor(text) { this.text=text; this.lang=''; this.voice=null; this.rate=1; this.pitch=1; this.volume=1; }
        }
        window.SpeechSynthesisUtterance = FakeUtterance;
        speech.getVoices = () => [{name:'Microsoft Fake Hindi',lang:'hi-IN',localService:true,default:true}];
        speech.speak = utterance => { speakCount += 1; setTimeout(() => utterance.onstart?.(), 0); };
        speech.cancel = () => {};
        window.fetch = async (url, options={}) => {
            if (url === '/api/speech/synthesis') {
                const body = JSON.parse(options.body || '{}');
                return new Response(JSON.stringify({
                    error:'Configured Gemini model is unavailable.',
                    error_code:'speech_synthesis_configuration_error', retryable:false,
                    fallback_reasons:['primary_configuration'],
                    browser_fallback:{allowed:true,text:body.text,chunk:0,chunk_count:1},
                }), {status:503,headers:{'Content-Type':'application/json'}});
            }
            return realFetch(url, options);
        };
        try {
            window.VeyroVoiceMode.open();
            for (let i=0;i<100 && window.VeyroVoiceMode.state() !== 'listening';i++) {
                await new Promise(resolve => setTimeout(resolve, 10));
            }
            document.dispatchEvent(new CustomEvent('veyro:speech-transcript', {detail:{
                transcript:'Fallback diagnostic check',composerText:'Fallback diagnostic check'
            }}));
            document.dispatchEvent(new CustomEvent('veyro:ask-start', {detail:{
                requestId:77003,message:'Fallback diagnostic check',correlationId:'edge-fallback-voice'
            }}));
            const stream = event => document.dispatchEvent(new CustomEvent('veyro:ask-stream-event', {
                detail:{requestId:77003,event}
            }));
            stream({type:'content_started',provider:'synthetic',model:'synthetic',provider_attempts:1});
            stream({type:'speakable',sequence:0,text:'This must use the authorized browser fallback.'});
            for (let i=0;i<200 && window.VeyroVoiceDiagnostics.engine().activeEngine !== 'browser';i++) {
                await new Promise(resolve => setTimeout(resolve, 10));
            }
            return {
                engine:window.VeyroVoiceDiagnostics.engine(), speakCount,
                speakerStatus:document.getElementById('voiceModeSpeakerStatus').textContent,
            };
        } finally {
            window.VeyroVoiceMode.close();
            window.fetch = realFetch;
            window.SpeechSynthesisUtterance = realUtterance;
            speech.speak = realSpeak;
            speech.cancel = realCancel;
            speech.getVoices = realGetVoices;
        }
    })()""")
    assert browser_fallback_diag["speakCount"] == 1
    assert browser_fallback_diag["engine"]["activeEngine"] == "browser"
    assert browser_fallback_diag["engine"]["model"] is None
    assert browser_fallback_diag["engine"]["errorCategory"] == "configuration_or_model"
    assert browser_fallback_diag["engine"]["fallbackReason"] == "primary_configuration"
    assert "Microsoft Fake Hindi" in browser_fallback_diag["engine"]["browserVoice"]
    assert browser_fallback_diag["engine"]["providerSwitchOccurred"] is False
    assert browser_fallback_diag["speakerStatus"].startswith("Windows/Browser fallback")

    orb_runtime = page.evaluate("""(async () => {
        window.VeyroVoiceMode.open();
        for (let i=0;i<100 && window.VeyroVoiceMode.state() !== 'listening';i++) {
            await new Promise(resolve => setTimeout(resolve, 10));
        }
        const sessionId = window.VeyroVoiceDiagnostics.session().sessionId;
        const root = document.documentElement;
        const originalTheme = root.dataset.theme;
        const originalPreference = root.dataset.themePreference;
        const originalAccent = root.style.getPropertyValue('--accent-color');
        const visual = state => document.dispatchEvent(new CustomEvent(
            'veyro:voice-session-statechange', {detail:{state, sessionId}}
        ));
        const states = {};
        for (const [sessionState, expected] of [
            ['idle','idle'], ['listening','listening'], ['processing','thinking'],
            ['ai_speaking','speaking'], ['error','error'], ['interrupting','listening'],
        ]) {
            visual(sessionState);
            await new Promise(resolve => requestAnimationFrame(resolve));
            const snapshot = window.VeyroVoiceDiagnostics.orb();
            states[sessionState] = {
                state: snapshot.state,
                hostState: document.getElementById('voiceModeOrb').dataset.voiceState,
                framePending: snapshot.framePending,
                rendererCount: document.querySelectorAll('#voiceModeOrb .vy-voice-orb-renderer').length,
                expected,
            };
        }
        visual('listening');
        document.dispatchEvent(new CustomEvent('veyro:speech-level', {detail:{rms:.08, muted:false}}));
        const inputLevel = window.VeyroVoiceDiagnostics.orb().inputLevel;
        document.dispatchEvent(new CustomEvent('veyro:voice-input-level', {
            detail:{sessionId, level:.71, rms:.095, source:'realtime-webrtc-microphone'}
        }));
        const realtimeInputLevel = window.VeyroVoiceDiagnostics.orb().inputLevel;
        visual('ai_speaking');
        document.dispatchEvent(new CustomEvent('veyro:voice-output-level', {
            detail:{sessionId, level:.64, rms:.085, source:'edge-test'}
        }));
        const outputLevel = window.VeyroVoiceDiagnostics.orb().outputLevel;
        root.dataset.themePreference = 'light';
        root.dataset.theme = 'light';
        root.style.setProperty('--accent-color', 'hsl(330 70% 55%)');
        window.dispatchEvent(new CustomEvent('veyro:appearance-changed'));
        const liveAppearance = window.VeyroVoiceDiagnostics.orb();
        const themeMatrix = {};
        for (const [preference, resolved] of [
            ['system', matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'],
            ['dark', 'dark'], ['light', 'light'], ['glass', 'glass'], ['monochrome', 'monochrome'],
        ]) {
            root.dataset.themePreference = preference;
            root.dataset.theme = resolved;
            window.dispatchEvent(new CustomEvent('veyro:appearance-changed'));
            await new Promise(resolve => requestAnimationFrame(resolve));
            themeMatrix[preference] = window.VeyroVoiceDiagnostics.orb().theme;
        }
        const accentMatrix = {};
        root.dataset.themePreference = 'dark';
        root.dataset.theme = 'dark';
        for (const value of ['#4f8cff', '#16a085', '#d9903d', '#cf6475', '#718096', 'rgb(120 70 220)', 'hsl(185 72% 42%)']) {
            root.style.setProperty('--accent-color', value);
            window.dispatchEvent(new CustomEvent('veyro:appearance-changed'));
            await new Promise(resolve => requestAnimationFrame(resolve));
            accentMatrix[value] = window.VeyroVoiceDiagnostics.orb().accent;
        }
        root.style.setProperty('--accent-color', 'not-a-colour');
        window.dispatchEvent(new CustomEvent('veyro:appearance-changed'));
        const invalidAccent = window.VeyroVoiceDiagnostics.orb().accent;
        root.dataset.themePreference = originalPreference;
        root.dataset.theme = originalTheme;
        if (originalAccent) root.style.setProperty('--accent-color', originalAccent);
        else root.style.removeProperty('--accent-color');
        window.dispatchEvent(new CustomEvent('veyro:appearance-changed'));
        window.VeyroVoiceMode.close();
        const closed = window.VeyroVoiceDiagnostics.orb();
        window.VeyroVoiceMode.open();
        await new Promise(resolve => setTimeout(resolve, 30));
        const reopened = {
            snapshot: window.VeyroVoiceDiagnostics.orb(),
            rendererCount: document.querySelectorAll('#voiceModeOrb .vy-voice-orb-renderer').length,
        };
        const canvas = document.querySelector('#voiceModeOrb canvas');
        canvas.dispatchEvent(new Event('webglcontextlost', {cancelable:true}));
        await new Promise(resolve => requestAnimationFrame(resolve));
        const contextLoss = window.VeyroVoiceDiagnostics.orb().renderer;
        window.VeyroVoiceMode.close();
        return {states, inputLevel, realtimeInputLevel, outputLevel, liveAppearance, themeMatrix, accentMatrix, invalidAccent,
            closed, reopened, contextLoss};
    })()""")
    assert all(
        result["state"] == result["expected"]
        and result["hostState"] == result["expected"]
        and result["rendererCount"] == 1
        for result in orb_runtime["states"].values()
    )
    assert orb_runtime["inputLevel"] == pytest.approx(0.6)
    assert orb_runtime["realtimeInputLevel"] == pytest.approx(0.71)
    assert orb_runtime["outputLevel"] == pytest.approx(0.64)
    assert orb_runtime["liveAppearance"]["theme"] == "light"
    assert orb_runtime["liveAppearance"]["accent"] == "hsl(330 70% 55%)"
    assert orb_runtime["themeMatrix"]["system"] in {"dark", "light"}
    assert {key: value for key, value in orb_runtime["themeMatrix"].items() if key != "system"} == {
        "dark": "dark", "light": "light", "glass": "glass", "monochrome": "monochrome",
    }
    assert orb_runtime["accentMatrix"] == {
        value: value for value in (
            "#4f8cff", "#16a085", "#d9903d", "#cf6475", "#718096",
            "rgb(120 70 220)", "hsl(185 72% 42%)",
        )
    }
    assert orb_runtime["invalidAccent"] == "#4f8cff"
    assert orb_runtime["closed"]["active"] is False
    assert orb_runtime["closed"]["framePending"] is False
    assert orb_runtime["reopened"]["snapshot"]["active"] is True
    assert orb_runtime["reopened"]["rendererCount"] == 1
    assert orb_runtime["contextLoss"] in {"canvas", "css"}

    realtime = page.evaluate("""(async () => {
        const realProvider = window.VeyroRealtimeVoiceProvider;
        let controller = null;
        let connects = 0;
        window.VeyroSpeechToText.capabilities = async () => ({
            realtime_voice_available: true, realtime_voice_full_duplex: true,
        });
        window.VeyroRealtimeVoiceProvider = {
            verified: true,
            connect: async options => { controller = options.controller; connects += 1; return true; },
            close() {}, cancelResponse() {}, setMuted() {}, pauseOutput() {}, resumeOutput() {},
        };
        window.VeyroVoiceMode.open();
        for (let i=0;i<100 && window.VeyroVoiceDiagnostics.session()?.mode !== 'realtime';i++) {
            await new Promise(resolve => setTimeout(resolve, 10));
        }
        const sessionId = window.VeyroVoiceDiagnostics.session().sessionId;
        const emit = (type, detail={}) => document.dispatchEvent(new CustomEvent(
            'veyro:realtime-voice-event', {detail:{type, sessionId, ...detail}}
        ));
        emit('response-started', {responseId:'edge-response'});
        const thinking = window.VeyroVoiceMode.state();
        controller.ownAudio('REALTIME_REMOTE_AUDIO');
        emit('playing', {responseId:'edge-response'});
        const speaking = window.VeyroVoiceMode.state();
        controller.releaseAudio('REALTIME_REMOTE_AUDIO');
        emit('output-complete', {responseId:'edge-response'});
        const listening = window.VeyroVoiceMode.state();
        emit('disconnected', {connectionState:'failed'});
        for (let i=0;i<100 && window.VeyroVoiceDiagnostics.session()?.connectionState !== 'ready';i++) {
            await new Promise(resolve => setTimeout(resolve, 10));
        }
        const recovered = window.VeyroVoiceDiagnostics.session();
        window.VeyroVoiceMode.close();
        window.VeyroRealtimeVoiceProvider = realProvider;
        return {thinking, speaking, listening, connects, recovered, final: window.VeyroVoiceDiagnostics.session()};
    })()""")
    assert realtime["thinking"] == "ai_thinking"
    assert realtime["speaking"] == "speaking"
    assert realtime["listening"] == "listening"
    assert realtime["connects"] >= 2
    assert realtime["recovered"]["audioOwner"] is None
    assert realtime["final"]["audioOwner"] is None

    for width, height, mobile, density in (
        (1280, 900, False, 1), (768, 1024, True, 1),
        (390, 844, True, 3), (360, 800, True, 1),
    ):
        page.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": width, "height": height, "deviceScaleFactor": density, "mobile": mobile},
            session_id=page.session_id,
        )
        responsive = page.evaluate("""(async () => {
            window.dispatchEvent(new Event('resize'));
            window.VeyroSpeechToText.capabilities = async () => ({
                realtime_voice_available: false, realtime_voice_full_duplex: false,
            });
            window.VeyroVoiceMode.open();
            await new Promise(resolve => setTimeout(resolve, 30));
            const panel = document.getElementById('voiceModePanel');
            const orb = document.getElementById('voiceModeOrb');
            const rect = panel.getBoundingClientRect();
            const orbRect = orb.getBoundingClientRect();
            const canvas = orb.querySelector('canvas');
            const result = {left:rect.left, right:rect.right, top:rect.top, bottom:rect.bottom,
                orbLeft:orbRect.left, orbRight:orbRect.right, orbTop:orbRect.top, orbBottom:orbRect.bottom,
                canvasWidth:canvas.width,
                width:innerWidth, height:innerHeight,
                overflowX:getComputedStyle(panel).overflowX};
            window.VeyroVoiceMode.close();
            return result;
        })()""")
        assert 0 <= responsive["left"] <= responsive["right"] <= responsive["width"]
        assert 0 <= responsive["top"] <= responsive["bottom"] <= responsive["height"]
        assert responsive["left"] <= responsive["orbLeft"] < responsive["orbRight"] <= responsive["right"]
        assert responsive["top"] <= responsive["orbTop"] < responsive["orbBottom"] <= responsive["bottom"]
        if width <= 480:
            assert responsive["canvasWidth"] <= round(
                (responsive["orbRight"] - responsive["orbLeft"]) * 1.5
            ) + 1

    page.call(
        "Emulation.setEmulatedMedia",
        {"features": [{"name": "prefers-reduced-motion", "value": "reduce"}]},
        session_id=page.session_id,
    )
    reduced_motion = page.evaluate("""(async () => {
        window.VeyroVoiceMode.open();
        for (let i=0;i<100 && window.VeyroVoiceMode.state() !== 'listening';i++) {
            await new Promise(resolve => setTimeout(resolve, 10));
        }
        await new Promise(resolve => setTimeout(resolve, 80));
        const result = window.VeyroVoiceDiagnostics.orb();
        window.VeyroVoiceMode.close();
        return result;
    })()""")
    assert reduced_motion["reducedMotion"] is True
    assert reduced_motion["framePending"] is False
    page.call(
        "Emulation.setEmulatedMedia",
        {"features": [{"name": "prefers-reduced-motion", "value": "no-preference"}]},
        session_id=page.session_id,
    )

    protocol = page.evaluate("""(async () => {
        const provider = window.VeyroRealtimeVoiceProvider;
        const originalFetch = window.fetch;
        const originalPeer = window.RTCPeerConnection;
        const originalPlay = document.getElementById('voiceModeRealtimeAudio').play;
        const mediaDevices = navigator.mediaDevices;
        const originalGetUserMedia = mediaDevices.getUserMedia;
        const channels = [];
        const peers = [];
        const eventTypes = [];
        const onEvent = event => eventTypes.push(event.detail?.type);
        document.addEventListener('veyro:realtime-voice-event', onEvent);
        const microphoneTrack = {enabled:true, readyState:'live', stop(){this.readyState='ended';}};
        const microphone = new MediaStream();
        Object.defineProperty(microphone, 'getTracks', {value:()=>[microphoneTrack]});
        Object.defineProperty(microphone, 'getAudioTracks', {value:()=>[microphoneTrack]});
        class FakePeerConnection {
            constructor(){this.connectionState='new';peers.push(this);}
            createDataChannel(){
                const channel={readyState:'open',sent:[],onopen:null,onmessage:null,onerror:null,onclose:null,
                    send(value){this.sent.push(JSON.parse(value));},close(){this.readyState='closed';}};
                channels.push(channel);return channel;
            }
            addTrack(){}
            async createOffer(){return {type:'offer',sdp:'edge-offer'};}
            async setLocalDescription(){}
            async setRemoteDescription(){
                const channel=channels[channels.length-1];
                queueMicrotask(()=>{channel.onopen?.();channel.onmessage?.({data:JSON.stringify({type:'session.created'})});});
            }
            close(){this.connectionState='closed';}
        }
        Object.defineProperty(mediaDevices,'getUserMedia',{configurable:true,value:async()=>microphone});
        window.RTCPeerConnection=FakePeerConnection;
        window.fetch=async url => {
            if(url==='/api/voice/realtime/session') return new Response(JSON.stringify({
                client_secret:'edge-ephemeral',model:'edge-model',voice:'edge-voice',transport:'webrtc',
                session_identity:{contract:'veyro.session-identity.v1',token:'edge-token',
                    client_session_id: window.__edgeSessionId,conversation_id:41},
            }),{status:200,headers:{'Content-Type':'application/json'}});
            if(url==='https://api.openai.com/v1/realtime/calls') return new Response('edge-answer',{status:200});
            return originalFetch(url);
        };
        const ownership={owner:null};
        const controller={
            pinConversation(){return true;},
            ownAudio(owner){if(ownership.owner&&ownership.owner!==owner)return false;ownership.owner=owner;return true;},
            releaseAudio(owner){if(owner&&ownership.owner&&ownership.owner!==owner)return false;ownership.owner=null;return true;},
            snapshot(){return {audioOwner:ownership.owner};},
        };
        const send=(channel,message)=>channel.onmessage?.({data:JSON.stringify(message)});
        let autoplay;
        let trackRecovery;
        try {
            window.__edgeSessionId='edge-protocol-autoplay';
            document.getElementById('voiceModeRealtimeAudio').play=()=>Promise.reject(
                new DOMException('gesture required','NotAllowedError')
            );
            await provider.connect({sessionId:window.__edgeSessionId,conversationId:41,controller});
            const autoplayChannel=channels[channels.length-1];
            send(autoplayChannel,{type:'response.created',response:{id:'edge-autoplay-response'}});
            await new Promise(resolve=>setTimeout(resolve,20));
            autoplay={
                owner:ownership.owner,
                cancel:autoplayChannel.sent.some(item=>item.type==='response.cancel'),
                clear:autoplayChannel.sent.some(item=>item.type==='output_audio_buffer.clear'),
                disconnected:eventTypes.includes('disconnected'),
            };
            provider.close();

            eventTypes.length=0;
            window.__edgeSessionId='edge-protocol-track';
            document.getElementById('voiceModeRealtimeAudio').play=()=>Promise.resolve();
            await provider.connect({sessionId:window.__edgeSessionId,conversationId:41,controller});
            const trackChannel=channels[channels.length-1];
            const peer=peers[peers.length-1];
            const remoteTrack={muted:false,readyState:'live',onmute:null,onended:null};
            const remoteStream=new MediaStream();
            peer.ontrack?.({track:remoteTrack,streams:[remoteStream]});
            send(trackChannel,{type:'input_audio_buffer.speech_stopped',item_id:'edge-input'});
            send(trackChannel,{type:'response.created',response:{id:'edge-track-response'}});
            send(trackChannel,{type:'response.output_audio.done',response_id:'edge-track-response'});
            send(trackChannel,{type:'response.done',response:{id:'edge-track-response',status:'completed'}});
            remoteTrack.onmute?.();
            await new Promise(resolve=>setTimeout(resolve,20));
            trackRecovery={
                owner:ownership.owner,
                clear:trackChannel.sent.some(item=>item.type==='output_audio_buffer.clear'),
                outputComplete:eventTypes.includes('output-complete'),
                disconnected:eventTypes.includes('disconnected'),
            };
            provider.close();
        } finally {
            document.removeEventListener('veyro:realtime-voice-event',onEvent);
            window.fetch=originalFetch;
            window.RTCPeerConnection=originalPeer;
            document.getElementById('voiceModeRealtimeAudio').play=originalPlay;
            Object.defineProperty(mediaDevices,'getUserMedia',{configurable:true,value:originalGetUserMedia});
            delete window.__edgeSessionId;
        }
        return {autoplay,trackRecovery};
    })()""")
    assert protocol["autoplay"] == {
        "owner": None, "cancel": True, "clear": True, "disconnected": True,
    }
    assert protocol["trackRecovery"] == {
        "owner": None, "clear": True, "outputComplete": True, "disconnected": True,
    }
    page.call("Page.navigate", {"url": f"{server_url}/?voice_debug=1"}, session_id=page.session_id)
    page.wait_for("document.readyState === 'complete'")
    page.wait_for("document.getElementById('voiceLatencyDiagnosticsPanel')")
    debug_panel = page.evaluate("""({
        title:document.querySelector('#voiceLatencyDiagnosticsPanel strong')?.textContent,
        engine:document.getElementById('voiceEngineActive')?.textContent,
        hasModel:Boolean(document.getElementById('voiceEngineModel')),
        body:document.getElementById('voiceLatencyDiagnosticsPanel')?.textContent,
    })""")
    assert debug_panel["title"] == "Voice Engine Diagnostics"
    assert debug_panel["engine"] == "none"
    assert debug_panel["hasModel"] is True
    assert "Fallback reason" in debug_panel["body"]
    assert page.evaluate("window.__veyroEdgeConsoleErrors") == []
    assert page.runtime_errors() == []
    assert browser_version and ("Edg/" in browser_version or "Edge/" in browser_version)
