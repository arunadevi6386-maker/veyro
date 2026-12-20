# VEYRO VOICE 2.0 — PREMIUM THEME-REACTIVE LIQUID ORB
## One-shot implementation, integration, comprehensive tests and final report

**Role:** Senior Frontend/Graphics Engineer, Web Audio Engineer, Accessibility Engineer, and Veyro Regression Lead.

**Mission:** In this existing Veyro repository, properly integrate a production-quality *premium liquid Voice Orb* whose internal animation reacts to the actual states `idle`, `listening`, `thinking`, `speaking`, and `error`, and whose accents respond immediately to the user's chosen **Appearance colour and every available theme**. Complete source investigation, integration, tests and summary within **one task**. Do not simply paste in an isolated HTML demo.

**Design reference:** The supplied `veyro_voice_orb_theme_ready.zip` contains an original offline module: `veyro-voice-orb.js`, `veyro-voice-orb.css`, `orb-texture.png`, `index.html` and `OPEN-VEYRO-THEME-DEMO.html`. Study it and reuse/adapt the good parts when available; actual Veyro repository settings, DOM, event lifecycle and CSS tokens are the authoritative source. If reference files are not accessible, implement from this contract without inventing repo-specific paths.

## A. Non-negotiable safety and scope

1. Work **only locally**. Do not commit, push, deploy, reset, stash, clean, or change production configuration. Preserve all existing tracked/untracked modifications, user data, DB, chats, sessions and settings.
2. No API/provider calls, paid usage or internet requests. **₹0 live-provider test budget**, including OpenAI, Gemini, OpenRouter, TTS and STT.
3. No dependency installs, server restarts or existing process termination without permission. Use existing isolated tests and installed Edge/CDP when appropriate. Do not change architecture unrelated to the Orb.
4. This task is purely **Visual Orb Integration**. Do not rewrite Speech-to-Text, LLM, TTS, WebRTC or the underlying Voice architecture; preserve existing signed session identity, history persistence, output ownership, interruptions and recovery.
5. Inspect and adapt, not overwrite: first inspect git status (read only), existing voice modal/orb markup, `static/voice_mode.js`, `static/voice_session_controller.js`, `static/realtime_voice.js`, `static/voice_mode.css`, `static/monochrome_theme.css`, all other appearance/theme files, template state and related tests. Confirm actual names/paths before changing anything. Handle multiple simultaneous branches/worktree changes carefully; touch only relevant files.

## B. Visual design and five-state animation

Retain Veyro's recognisable **blue/violet flowing-glass spherical Orb**, with visible *inside* motion, not just a static image rotating or outer circles moving.

- `idle`: calm, subtle breathing light inside; very low GPU usage.
- `listening`: living cyan/blue internal fluid ripples reacting smoothly to **actual measured microphone intensity**; do not open another microphone just for the UI.
- `thinking`: organic flowing violet/blue current, light knots drifting, elegant smooth motion; no jarring spinner or video loop.
- `speaking`: internal ribbons, caustics and dimensional glow dynamically responding to **actual output audio amplitude**, when available from Veyro's authorized playback path. Do not pretend simulated amplitude is real. If no compatible audio meter exists, retain a restrained non-fake animation without altering output routing.
- `error`: restrained visually distinct state plus accessible text. Preserve readable error status and user retry controls.
- `interruption`, reconnecting and transition events: map to appropriate visual state safely, cancelling stale state changes; animate `speaking -> listening` promptly, no double Orb, no dead state.
- Smooth state transitions, no flash/flicker, no page jump, no visual overlay blocking Voice buttons.
- Use WebGL/Canvas or equivalent lightweight browser capabilities; no mandatory remote media, autoplay MP4, heavy graphics library, external font/CDN or new paid services.

## C. All themes + user-selected Appearance colour (critical)

**Inspect the real Appearance implementation before coding**: identify every existing light, dark, monochrome, system, branded, custom or other theme variant, accent palette setting, persistence path and theme-change event.

Implement a **single source of truth**:

- The Orb reads the application's already saved/active Appearance theme + accent. Never invent an Orb-only duplicate preference, silently overwrite Appearance settings, or hard-code a list of colours that drifts out of sync.
- When user changes Appearance colour (e.g. pink, teal, green, purple or any valid supported value) the Orb visibly changes *some of its interior ribbons, rim highlights, halo, accent pulses and subtly its lighting* **immediately**, with no refresh/restart, while retaining its core blue-violet brand identity.
- Theme **light/dark/system** and **all repo variants** must be respected; ensure visible, elegant Orb on bright/light backgrounds and dark surfaces. In high-contrast/monochrome mode keep semantics and sufficient surrounding text contrast.
- Keep the five Voice states distinct even if colour-blind or selected colour resembles a state colour; motion, shape and text must convey state. Error remains identifiable regardless of user-selected accent.
- Use actual existing CSS variables or the app's appearance state/event. If the supplied reference token `--veyro-accent` differs from the repository, **replace the demo token mapping with the correct repo token**. Use a narrowly scoped `--vy-orb-accent` as an implementation hook only if necessary.
- Handle dynamic changes without leaking MutationObservers/listeners; restore system preference changes via media-query subscription; avoid stale values after modal close/reopen or chat switch.
- Ensure valid CSS colours including hex/rgb/hsl and the colour formats used by the app, and define a safe fallback for invalid/unset colours.
- Keep selected colour tint intentionally moderate. Do **not** colourize the entire Orb into a flat solid disk or remove its blue/purple texture.

## D. Integration contract and architecture

Follow existing actual voice state as authoritative: do not use demo timers to decide listening/thinking/speaking.

Aim for a small graphics module exposing a stable interface conceptually equivalent to:

```js
const orb = VeyroVoiceOrb.create(host, { assetBase, state: 'idle' });
orb.setState('listening');
orb.setInputLevel(0.32);   // read-only preexisting mic RMS/meter
orb.setState('thinking');
orb.setState('speaking');
orb.setOutputLevel(0.54);  // authorized existing playback RMS where available
orb.setAppearance({ mode: 'dark', accent: '#9b70e8', strength: 0.4 });
orb.syncAppearance();
orb.destroy();
```

Adapt names and integration to repository conventions. Map all real Voice controller transitions, including standard/realtime paths, opening, closing, errors, acknowledgments, interruptions, recovery, reconnects, minimized mode, and chat switching. Do not interfere with mic track ownership, TTS audio queue, Realtime/WebRTC event ordering, or browser speech. Orb component must **never call `.stop()` on mic tracks owned by Veyro**, trigger provider calls, record audio, or save raw audio.

Handle cleanup: `requestAnimationFrame`, GPU textures/programs/buffers, audio analyser connections if used, observers, listeners, DOM nodes. Limit device pixel ratio, pause when hidden/offscreen, honor `prefers-reduced-motion`, and degrade gracefully when WebGL is unavailable/context is lost. Respect low-end Android/iPhone battery and smooth UI under load.

Security/accessibility: canvas decorative with an accessible visible status; support `aria-live` on Voice status text when existing UI uses it; honour CSP/resource paths, no XSS, no new remote dependency, no modification to raw user data.

## E. Verification / regression gate (must execute with existing tools)

1. **Repository source inspection** and mapping of state owners and ALL existing Appearance themes.
2. JS syntax and focused component unit tests. Where present, run existing Orb/Voice UI tests.
3. Test every Orb state (`idle`, `listening`, `thinking`, `speaking`, `error`); verify transitions (especially barge-in/cancel) and modal close/reopen; prevent 2 simultaneous renderer loops and stale callbacks.
4. Theme matrix: every app theme, light/dark/system, every built-in accent setting, custom accent (if supported), and a change **while Voice Mode remains open**. Ensure colour visibly updates and style persists on reopen.
5. Test no/muted microphone, no output meter, hidden tab, high DPI, reduced motion, WebGL blocked, context loss, fallback Canvas, invalid accent, rapid theme toggling and repeated open/close.
6. Responsive snapshots/smoke tests on desktop (~1280 px), iPhone (~390 px), Android (~360 px) and tablet (~768 px). Check alignment, overflow, clipping and controls.
7. No unexpected console errors, no new unauthorized API calls, no audio regression, no TTS playback interruption introduced by graphics, no regression to Chat/History/Settings/voice routing.
8. Prefer already installed Edge CDP and local isolated tooling if broader Playwright isn't available. Do not install packages. If a required real-device/browser test cannot be executed, report it clearly as **NOT VERIFIED**, never claim passed.
9. Test files added for each defect fixed so issues do not recur. Run relevant broader tests only if isolated/non-destructive.

## F. Definition of Done

- Orb has **visibly animated inner fluid** in all states.
- Appearance selected colour influences multiple Orb visual elements in every current supported theme and changes live, without compromising the blue/purple brand.
- Both existing Voice paths drive the same renderer correctly; no duplicate/fake state controller.
- Resource cleanup and reduced-motion fallbacks are safe.
- Existing functionality and security/permissions remain intact.
- Evidence-based tests pass where run. No claim of successful hardware/provider testing without actual measurement.

## G. Final completion report (single response)

Provide: current source mapping; design/appearance token mapping; exact edited/added files; how states are wired; how colour changes propagate; accessibility/performance/fallback details; tests run with **actual counts** and skips; screenshots/artifacts where available; remaining unverified real-device cases; any blocked requirements; local manual smoke-test instructions; explicit confirmation that no provider call/deploy/commit or destructive Git action occurred. Do not ask for another routine prompt or defer an ordinary part of this task.

**Do not implement unrelated Voice architecture packages here.** Complete this visual and theme integration end to end in one safe local task.
