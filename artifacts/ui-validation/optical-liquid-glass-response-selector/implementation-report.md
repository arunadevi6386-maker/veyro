# Optical Liquid Glass Response Mode Selector

Scoped implementation for the existing Fast / Normal / Smart composer selector.

- Replaced the conventional progress-fill range UI with the approved 360×83 SVG scene: transparent rail, exactly three 2.5-unit dots, solid accent indicator, clipped 86×50 optical lens, rim gradients, inner rim, and curved reflections.
- Generated the approved 192×120 displacement texture once with canvas and connected it to an SVG `feImage` + `feDisplacementMap` filter. The sampled scene reuses the rendered rail/dots/indicator and excludes the lens itself.
- Added requestAnimationFrame interpolation for position, lens expansion/contraction, and liquid stretch; idle animation stops when settled.
- Added mouse, touch, pen, pointer cancellation, nearest-mode snapping, direct label buttons, keyboard arrows/Home/End/Enter, reduced-motion behavior, and deferred persistence until committed selection.
- Preserved `veyro-response-mode`, current request payloads, Think/Deep Research controls, theme/accent hooks, and all unrelated selectors.

The Edge screenshots in `screenshots/` are the visual verification evidence. They demonstrate the resting, expanded, and dragged lens states plus dark, monochrome, accent, and mobile layouts.
