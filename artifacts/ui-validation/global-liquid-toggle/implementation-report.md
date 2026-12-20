# Veyro global liquid motion toggle

All 12 eligible switch definitions now use the shared component. No eligible legacy switches remain. [Pre-implementation inventory](inventory.md)

| Surface | Switches replaced |
| --- | ---: |
| General Settings | 3 |
| Typewriter Settings | 4 |
| Keyboard Shortcuts Settings | 1 |
| Code Appearance | 2 |
| Response controls | 2 |

The Fast, Normal, and Smart selector and the segmented controls for visibility, density, layout, theme, and Voice retain their existing UI and handlers. The same applies to ordinary checkboxes, dialog selectors, response cards, and action buttons. The Think and Deep Research popover still closes on activation. Reopening it shows the updated state.

## Edge verification

Microsoft Edge 159.0.4402.55 exercised the component at 1440 × 900 and with an emulated 360 × 780 mobile viewport and touch input. The browser verified accessible names and states, keyboard activation and visible focus, disabled controls, reduced motion, account preference persistence after reload, and theme and accent changes. A second run on the review server verified the mobile response controls and Think persistence. [Desktop Settings](screenshots/settings-typewriter-desktop.png) · [Mobile Settings](screenshots/settings-general-mobile.png) · [Code Appearance](screenshots/code-appearance.png) · [Desktop response controls](screenshots/response-capabilities.png) · [Mobile response controls](screenshots/response-capabilities-mobile.png) · [Review server check](local-edge-smoke.json)

The shared geometry measured 74 × 36 px for the track and 34 × 28 px for the solid `#FFFFFF` thumb, with a 4 px inset and 32 px of travel. The current accent painted the ON state across Dark, Light, Glass, Monochrome, and System themes. A second accent applied to the same mounted control. The OFF state used a neutral gray. [Theme measurements](theme-metrics.json) · [Monochrome screenshot](screenshots/settings-theme-monochrome.png)

Edge sampled the Web Animations API at all five keyframes in both directions. Each transition ran for 240 ms and reached a maximum horizontal scale of 1.35. The pointer-down phase measured 65 ms and reached 1.12 × 0.90. The track's color transition measured 140 ms. When interrupted, the next animation started at the exact rendered position and scale, then settled at the latest checked state. The 0% ON frame shows the pressed pose carried into the move. [Measured timing and transforms](animation-metrics.json) · [Pointer-down screenshot](screenshots/thumb-pressed.png)

| Progress | ON | OFF |
| --- | --- | --- |
| 0% | [Start](screenshots/switch-on-000.png) | [Start](screenshots/switch-off-000.png) |
| 24% | [Stretch](screenshots/switch-on-024.png) | [Stretch](screenshots/switch-off-024.png) |
| 63% | [Overshoot](screenshots/switch-on-063.png) | [Overshoot](screenshots/switch-off-063.png) |
| 82% | [Rebound](screenshots/switch-on-082.png) | [Rebound](screenshots/switch-off-082.png) |
| 100% | [Settled](screenshots/switch-on-100.png) | [Settled](screenshots/switch-off-100.png) |

## Changed files

| File | Change |
| --- | --- |
| [static/liquid_toggle.css](../../../static/liquid_toggle.css) | Shared geometry, theme tokens, focus, and reduced motion |
| [static/liquid_toggle.js](../../../static/liquid_toggle.js) | Shared pointer and keyboard feedback, motion and retargeting |
| [templates/index_v2.html](../../../templates/index_v2.html) | Shared track markup and migrated workspace switches |
| [static/script_v2.js](../../../static/script_v2.js) | Shared template for the dynamic Code Appearance switches |
| [static/style_v2.css](../../../static/style_v2.css) | Removed legacy switch styling and fitted the shared tracks |
| [static/monochrome_theme.css](../../../static/monochrome_theme.css) | Removed the legacy thumb and track overrides |
| [tests/test_liquid_toggle_browser.py](../../../tests/test_liquid_toggle_browser.py) | Edge checks for switch coverage, motion, and interaction |
| [tests/test_settings.py](../../../tests/test_settings.py) | Updated the Settings CSS contract for the shared switch |
| [tests/test_monochrome_theme.py](../../../tests/test_monochrome_theme.py) | Verified the opaque white thumb and selected accent in Monochrome |

## Regression and delivery

The first regression run identified a focus-ring mismatch in the four existing Code Appearance checks. The component now draws the focus ring on the visible track. All four original checks passed after this fix, with their assertions intact. [Initial regression results](full-before-focus-fix.xml) · [Code Appearance retest](code-focus-verification.log)

| Suite | Tests passed | Subtests passed | Failures | Skips |
| --- | ---: | ---: | ---: | ---: |
| [Focused](focused-regression.xml) | 112 | 0 | 0 | 0 |
| [Full regression](full-regression.xml) | 1,600 | 207 | 0 | 0 |

The full regression run took 14 minutes 41 seconds. All 269 source files in the full regression snapshot matched the workspace at the start of the run. The earlier batch snapshot differs in one pre-existing timing wait in its browser test. [Full regression log](full-regression.log) · [Source snapshot verification](qa-snapshot-integrity.json)

Task 12 remains separately tracked. The prior live verification recorded HTTP 401 from OpenRouter and HTTP 429 from Gemini 3 Flash Preview. This UI work made no live provider requests. [Previous provider verification](../master-implementation-3/known-issues.md)

The isolated, offline review app is available at [http://127.0.0.1:5161/](http://127.0.0.1:5161/). Production status is **NOT DEPLOYED**.
