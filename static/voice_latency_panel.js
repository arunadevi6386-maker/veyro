/* Local-only viewer for privacy-safe voice latency diagnostics. */
(function () {
    "use strict";

    const LOCAL_BENCHMARK_ORIGIN = "http://127.0.0.1:5001";
    const voiceDebug = new URLSearchParams(window.location.search).get("voice_debug") === "1";
    const localBenchmark = window.location.origin === LOCAL_BENCHMARK_ORIGIN;
    if (!voiceDebug && !localBenchmark) return;

    const METRICS = Object.freeze([
        ["totalFirstPlaybackMs", "First playback"],
        ["vadDelayMs", "VAD"],
        ["sttDelayMs", "STT"],
        ["llmTtftMs", "LLM TTFT"],
        ["speakableDelayMs", "Speakable"],
        ["ttsDelayMs", "TTS"],
        ["playbackStartupMs", "Playback start"],
        ["vadStopToPlaybackMs", "VAD stop to playback"],
    ]);

    function diagnosticsApi() {
        const api = window.VeyroVoiceSession?.diagnostics;
        return api && typeof api.recent === "function" ? api : null;
    }

    function safeNumber(value) {
        return Number.isFinite(value) && value >= 0 ? Math.round(value) : null;
    }

    function safeReports() {
        const reports = diagnosticsApi()?.recent?.() || [];
        return reports.map((report) => {
            const safe = {
                pipeline: report?.pipeline === "realtime" ? "realtime" : "fallback",
                playbackProxy: report?.playbackProxy === "remote_audio_energy"
                    ? "remote_audio_energy" : "media_playback_start",
            };
            METRICS.forEach(([key]) => {
                safe[key] = safeNumber(report?.[key]);
            });
            return safe;
        });
    }

    function safeEvents() {
        return (diagnosticsApi()?.events?.() || []).map((event) => ({
            name: typeof event?.name === "string" ? event.name : null,
            pipeline: event?.pipeline === "realtime" ? "realtime" : "fallback",
            observation: ["actual", "proxy", "estimated", "missing"].includes(event?.observation)
                ? event.observation : "missing",
            atMs: safeNumber(event?.atMs),
            valueMs: safeNumber(event?.valueMs),
            reason: typeof event?.reason === "string" ? event.reason : null,
        }));
    }

    function safeEngine() {
        const value = window.VeyroVoiceDiagnostics?.engine?.() || {};
        return {
            activeEngine: ["gemini", "browser", "realtime", "other", "none"].includes(value.activeEngine)
                ? value.activeEngine : "none",
            model: typeof value.model === "string" ? value.model.slice(0, 96) : null,
            provider: typeof value.provider === "string" ? value.provider.slice(0, 48) : null,
            voiceProfile: value.voiceProfile === "male" ? "male" : "female",
            providerVoice: typeof value.providerVoice === "string" ? value.providerVoice.slice(0, 80) : null,
            browserVoice: typeof value.browserVoice === "string" ? value.browserVoice.slice(0, 120) : null,
            fallbackReason: typeof value.fallbackReason === "string" ? value.fallbackReason.slice(0, 160) : null,
            errorCategory: typeof value.errorCategory === "string" ? value.errorCategory.slice(0, 64) : null,
            timeToFirstAudioMs: safeNumber(value.timeToFirstAudioMs),
            audioChunkCount: safeNumber(value.audioChunkCount) || 0,
            providerSwitchOccurred: value.providerSwitchOccurred === true,
            providerStyleApplied: value.providerStyleApplied === true,
            language: typeof value.language === "string" ? value.language.slice(0, 24) : null,
            status: typeof value.status === "string" ? value.status.slice(0, 32) : "idle",
        };
    }

    function formatLatency(value) {
        return Number.isFinite(value) ? `${value} ms` : "—";
    }

    const panel = document.createElement("aside");
    panel.id = "voiceLatencyDiagnosticsPanel";
    panel.className = "voice-latency-diagnostics";
    panel.setAttribute("aria-label", "Local voice latency diagnostics");
    panel.innerHTML = `
        <div class="voice-latency-diagnostics__header">
            <div>
                <span class="voice-latency-diagnostics__eyebrow">Developer only</span>
                <strong>Voice Engine Diagnostics</strong>
            </div>
            <span class="voice-latency-diagnostics__local" title="Enabled by voice_debug=1">voice_debug=1</span>
        </div>
        <div id="voiceEngineTruth" class="voice-engine-truth" data-engine="none" role="status" aria-live="polite">
            <strong id="voiceEngineTruthLabel">No audible speech yet</strong>
            <span id="voiceEngineTruthDetail">Start a Voice Mode response to identify the real output engine.</span>
        </div>
        <dl class="voice-engine-facts">
            <div><dt>Active speech engine</dt><dd id="voiceEngineActive">None</dd></div>
            <div><dt>Exact TTS model</dt><dd id="voiceEngineModel">—</dd></div>
            <div><dt>Voice profile / provider voice</dt><dd id="voiceEngineVoice">—</dd></div>
            <div><dt>Fallback reason</dt><dd id="voiceEngineFallback">None</dd></div>
            <div><dt>Time to first audio</dt><dd id="voiceEngineFirstAudio">—</dd></div>
            <div><dt>Audible chunks</dt><dd id="voiceEngineChunks">0</dd></div>
            <div><dt>Provider switch</dt><dd id="voiceEngineSwitch">No</dd></div>
            <div><dt>Language / neural style</dt><dd id="voiceEngineLanguage">—</dd></div>
        </dl>
        <div class="voice-latency-diagnostics__summary" aria-live="polite">
            <span><strong id="voiceLatencyTurnCount">0</strong> recorded voice turns</span>
            <span><strong id="voiceLatencyMeasurementCount">0</strong> available latency measurements</span>
        </div>
        <div class="voice-latency-diagnostics__actions">
            <button id="voiceLatencyViewReports" type="button" aria-expanded="false" aria-controls="voiceLatencyReportDetails">
                View Voice Latency Reports
            </button>
            <button id="voiceLatencyCopyReports" type="button">Copy Reports as JSON</button>
            <button id="voiceLatencyClearReports" type="button">Clear Reports</button>
        </div>
        <p id="voiceLatencyPanelStatus" class="voice-latency-diagnostics__status" role="status" aria-live="polite"></p>
        <div id="voiceLatencyReportDetails" class="voice-latency-diagnostics__details" hidden>
            <div class="voice-latency-diagnostics__availability" id="voiceLatencyAvailability"></div>
            <div class="voice-latency-diagnostics__table-wrap">
                <table>
                    <thead>
                        <tr>
                            <th scope="col">Turn</th>
                            <th scope="col">Pipeline</th>
                            <th scope="col">First playback</th>
                            <th scope="col">VAD</th>
                            <th scope="col">STT</th>
                            <th scope="col">LLM TTFT</th>
                            <th scope="col">TTS</th>
                            <th scope="col">Playback start</th>
                            <th scope="col">Proxy</th>
                        </tr>
                    </thead>
                    <tbody id="voiceLatencyReportRows"></tbody>
                </table>
            </div>
            <p class="voice-latency-diagnostics__note">
                First playback is a browser playback-event proxy, not measured acoustic audio onset.
            </p>
        </div>
    `;
    document.body.appendChild(panel);

    const turnCount = panel.querySelector("#voiceLatencyTurnCount");
    const measurementCount = panel.querySelector("#voiceLatencyMeasurementCount");
    const viewButton = panel.querySelector("#voiceLatencyViewReports");
    const copyButton = panel.querySelector("#voiceLatencyCopyReports");
    const clearButton = panel.querySelector("#voiceLatencyClearReports");
    const status = panel.querySelector("#voiceLatencyPanelStatus");
    const details = panel.querySelector("#voiceLatencyReportDetails");
    const availability = panel.querySelector("#voiceLatencyAvailability");
    const rows = panel.querySelector("#voiceLatencyReportRows");
    const engineTruth = panel.querySelector("#voiceEngineTruth");
    const engineTruthLabel = panel.querySelector("#voiceEngineTruthLabel");
    const engineTruthDetail = panel.querySelector("#voiceEngineTruthDetail");
    const engineActive = panel.querySelector("#voiceEngineActive");
    const engineModel = panel.querySelector("#voiceEngineModel");
    const engineVoice = panel.querySelector("#voiceEngineVoice");
    const engineFallback = panel.querySelector("#voiceEngineFallback");
    const engineFirstAudio = panel.querySelector("#voiceEngineFirstAudio");
    const engineChunks = panel.querySelector("#voiceEngineChunks");
    const engineSwitch = panel.querySelector("#voiceEngineSwitch");
    const engineLanguage = panel.querySelector("#voiceEngineLanguage");

    function renderEngine() {
        const engine = safeEngine();
        engineTruth.dataset.engine = engine.activeEngine;
        const labels = {
            gemini: "Gemini neural speech is audible",
            browser: "Windows/Browser fallback is audible — not neural",
            realtime: "Realtime neural speech is audible",
            other: "Other speech engine is audible",
            none: "No audible speech yet",
        };
        engineTruthLabel.textContent = labels[engine.activeEngine];
        engineTruthDetail.textContent = engine.activeEngine === "browser"
            ? `Cloud failure: ${engine.errorCategory || "unknown"}. ${engine.fallbackReason || "No reason supplied."}`
            : engine.activeEngine === "gemini"
            ? `${engine.model || "Gemini model unavailable"} · actual decoded cloud audio`
            : engine.activeEngine === "realtime"
            ? `${engine.model || "Realtime model unavailable"} · remote WebRTC audio`
            : "Start a Voice Mode response to identify the real output engine.";
        engineActive.textContent = engine.activeEngine === "browser"
            ? "Browser / Windows speechSynthesis" : engine.activeEngine;
        engineModel.textContent = engine.model || (engine.activeEngine === "browser" ? "N/A (OS speech)" : "—");
        engineVoice.textContent = engine.browserVoice
            || [engine.voiceProfile, engine.providerVoice].filter(Boolean).join(" / ") || "—";
        engineFallback.textContent = [engine.errorCategory, engine.fallbackReason].filter(Boolean).join(" · ") || "None";
        engineFirstAudio.textContent = formatLatency(engine.timeToFirstAudioMs);
        engineChunks.textContent = String(engine.audioChunkCount);
        engineSwitch.textContent = engine.providerSwitchOccurred ? "YES" : "No";
        engineLanguage.textContent = [engine.language, engine.providerStyleApplied ? "Gemini speech_metadata applied" : null]
            .filter(Boolean).join(" / ") || "—";
    }

    function availableCount(reports) {
        return reports.reduce((total, report) => total + METRICS.reduce(
            (count, [key]) => count + (Number.isFinite(report[key]) ? 1 : 0),
            0,
        ), 0);
    }

    function renderAvailability(reports) {
        availability.replaceChildren();
        METRICS.forEach(([key, label]) => {
            const item = document.createElement("span");
            const count = reports.filter((report) => Number.isFinite(report[key])).length;
            item.textContent = `${label}: ${count}/${reports.length}`;
            availability.appendChild(item);
        });
    }

    function renderRows(reports) {
        rows.replaceChildren();
        if (!reports.length) {
            const row = document.createElement("tr");
            const cell = document.createElement("td");
            cell.colSpan = 9;
            cell.className = "voice-latency-diagnostics__empty";
            cell.textContent = "No completed voice latency reports yet.";
            row.appendChild(cell);
            rows.appendChild(row);
            return;
        }

        reports.forEach((report, index) => {
            const row = document.createElement("tr");
            const values = [
                String(index + 1),
                report.pipeline,
                formatLatency(report.totalFirstPlaybackMs),
                formatLatency(report.vadDelayMs),
                formatLatency(report.sttDelayMs),
                formatLatency(report.llmTtftMs),
                formatLatency(report.ttsDelayMs),
                formatLatency(report.playbackStartupMs),
                report.playbackProxy === "remote_audio_energy" ? "Audio energy" : "Playback event",
            ];
            values.forEach((value) => {
                const cell = document.createElement("td");
                cell.textContent = value;
                row.appendChild(cell);
            });
            rows.appendChild(row);
        });
    }

    function refresh() {
        renderEngine();
        const reports = safeReports();
        turnCount.textContent = String(reports.length);
        measurementCount.textContent = String(availableCount(reports));
        if (!details.hidden) {
            renderAvailability(reports);
            renderRows(reports);
        }
        return reports;
    }

    async function copyReports() {
        const reports = refresh();
        const json = JSON.stringify({
            engine: safeEngine(),
            reports,
            events: safeEvents(),
            comparison: diagnosticsApi()?.compare?.() || {},
        }, null, 2);
        try {
            if (!navigator.clipboard?.writeText) throw new Error("clipboard_api_unavailable");
            await navigator.clipboard.writeText(json);
        } catch (_error) {
            const textarea = document.createElement("textarea");
            textarea.value = json;
            textarea.setAttribute("readonly", "");
            textarea.className = "voice-latency-diagnostics__copy-helper";
            document.body.appendChild(textarea);
            textarea.select();
            const copied = document.execCommand("copy");
            textarea.remove();
            if (!copied) {
                status.textContent = "Copy failed. Select View Voice Latency Reports and try again.";
                return;
            }
        }
        status.textContent = `Copied ${reports.length} privacy-safe reports as JSON.`;
    }

    viewButton.addEventListener("click", () => {
        const willOpen = details.hidden;
        details.hidden = !willOpen;
        viewButton.setAttribute("aria-expanded", String(willOpen));
        viewButton.textContent = willOpen ? "Hide Voice Latency Reports" : "View Voice Latency Reports";
        status.textContent = willOpen ? "Showing privacy-safe timing measurements." : "Reports hidden.";
        refresh();
    });

    copyButton.addEventListener("click", () => { void copyReports(); });
    clearButton.addEventListener("click", () => {
        diagnosticsApi()?.clear?.();
        status.textContent = "Voice latency reports cleared from this browser tab.";
        refresh();
    });

    document.addEventListener("veyro:voice-engine-diagnostics", renderEngine);
    refresh();
    window.setInterval(refresh, 1000);
}());
