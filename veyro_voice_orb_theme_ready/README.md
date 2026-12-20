# Veyro Voice Orb — Theme-Ready Design Reference (v3)

Standalone, **offline** modular demonstration derived from the previous Veyro Premium Liquid Orb design. No provider calls, server, login, or API key.

## How to open
Extract this ZIP and open `index.html` in Edge or Chrome. Try all 5 states (Idle, Listening, Thinking, Speaking, Error), Light/Dark/System, and a custom Appearance colour. The optional microphone input requires explicit browser permission. No network calls are made.

## Source files
- `veyro-voice-orb.js`: `window.VeyroVoiceOrb.create(host, options)` renderer. WebGL primary, Canvas fallback, theme colour/state adapter, cleanup.
- `veyro-voice-orb.css`: scoped styling, variable `--vy-orb-accent` bound by default to `--veyro-accent` (DEMO token only).
- `orb-texture.png`: original blue-violet visual identity.
- `index.html`: offline development demo, NOT a production template.

## Public integration API
```js
const orb = window.VeyroVoiceOrb.create(host, {assetBase:'/static/voice/orb/',state:'idle'});
orb.setState('listening'); // from actual controller, never from timers
orb.setInputLevel(0.4);  // actual existing mic RMS; only in listening
orb.setState('thinking');
orb.setState('speaking');
orb.setOutputLevel(0.5); // actual playback amplitude when available
orb.setAppearance({accent:'#b276e7',mode:'dark',strength:0.40}); // authoritative user Appearance
orb.syncAppearance();  // when the app changes CSS tokens/class
orb.destroy(); // on unmount; NEVER stop caller-owned microphone tracks
```

### Production requirements
1. **Before integrating, inspect** the real Veyro Appearance, theme CSS classes, saved accent tokens, and voice modal life cycle; adapt the demo `--veyro-accent` to the actual source of truth, no duplicate settings.
2. **Do not replace** existing lifecycle, WebRTC, VAD, TTS, mic, session or history implementations; this renderer is purely presentational.
3. Keep Veyro's blue/purple visual identity. Selected colour gently influences internal ribbons, glow, rim, and pulse (not all pixels). `error` remains visually distinguishable.
4. `setOutputLevel()` must receive real playback amplitude if available; never simulate levels in production or acquire/record microphone without an existing permission/stream.
5. Demo supports `prefers-reduced-motion` by rendering a frozen frame. Check actual CPU/GPU on devices and implement proper release/restore for WebGL context loss if adapting the renderer.
6. The demo CSS appearance token name is deliberately illustrative. **Codex must inspect and bind the actual app's saved Appearance preference** across all theme variants including system preference.
7. All actual provider use remains disallowed under the agreed ₹0 API testing limit.

## Scope
This is a theme-aware code reference and preview, NOT a drop-in guaranteed production integration. The actual Veyro repository was not accessible during package authoring. Codex must adapt and validate in the local worktree.
