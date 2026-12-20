# AI intelligence implementation journal

Local development only. Production NOT DEPLOYED. Existing dirty worktree and previous artifacts preserved.

## 2026-12-14 — Inspection
- Read the complete owner brief. No applicable AGENTS.md found in workspace/ancestor directories.
- Baseline includes many pre-existing modified/untracked files; changes in this batch will be recorded separately.
- Current task: reproduce image sending and streamed PDF defects, inspect provider recovery and response registry.
- Confirmed by source inspection: streamed PDF completion returns an empty generated_files list; single-image branch bypasses mode/context composition; vision routing lacks Gemini and does not quarantine authentication failures; PDF renderer silently falls back to Helvetica and does not enable Indic shaping.
- Existing response schema handles options, charts and attachment visuals; forms/calculators/tables/graph diagrams need extensions.
- Completed: scope/configuration/source inspection; previous reports preserved.
- Tests: not yet executed in this batch.
- External blockers: previous OpenRouter 401 / Gemini 429 need current evidence; not yet classified as current.
- Next: real Edge reproduction with disposable local data, then focused provider/PDF/structured-response fixes.

## Remaining
Provider live matrix, component schema and rendering, attachment follow-up, PDF rendering and downloads, focused tests, audit, final regression, screenshots, traceability and final reports.

## 2026-12-15 — Continuation
- Preserved the interrupted worktree and reviewed the prior baseline, live, PDF, and browser artifacts before editing.
- Fixed provider cooldown recovery: when all otherwise-eligible candidates are cooling down, the router permits one bounded recovery probe instead of returning a stale 503. Authentication quarantine remains strict.
- Completed Edge browser verification after making the mobile persistence assertion deterministic: 6/6 tests pass.
- Fixed structured-response canonicalization for provider-emitted direct calculator/form/preview/table/diagram fences and recognized JSON tool objects; arbitrary JSON remains untouched.
- Hardened reference URL parsing against invalid ports and DNS-resolution errors.
- Focused intelligence/upstream suites: 38 passed. Full regression was started; its final result is recorded in `final-regression.log` and `final-regression.xml`.
- Live component probe confirms calculator and reference-image requests return HTTP 200; reference results contain stored image IDs and HTTPS source attribution.
- Genuine live provider blockers remain documented in `provider-diagnosis.md`; no provider failure was fabricated or bypassed.
- Final Edge-backed regression: 1,628 passed, 2 skipped, 207 subtests passed. After the final fence-spacing parser fix, 85 focused backend tests and 6 Edge tests passed; direct live Tavily retrieval returned three normalized attributed images.

## 2026-12-15 — Adaptive response style continuation
- Audited the existing canonical prompt, mode blocks, context builder, structured renderer, streaming finalizer, vision context, regeneration path, and prior regression artifacts.
- Confirmed the main gap was static presentation guidance rather than missing schemas or renderer capability.
- Added `services/presentation_intelligence.py`, a bounded deterministic per-turn profile for language/script, tone, intent, proportional length, structure, visual restraint, explicit constraints, and follow-up context.
- Wired the optional profile into normal text, typed streaming, vision context, and regeneration while preserving the canonical prompt object for neutral requests.
- Added 100 distinct scenario coverage and mode composition tests. Focused result: 156 + 102 passed in the two runs; Edge result: 11 passed.
- Created `artifacts/ui-validation/adaptive-response-style-intelligence/` with audit, examples, evaluation, provider, traceability, browser evidence, and regression placeholders.
- Remaining: complete one post-change full regression, independent diff/security pass, and record its exact result in the adaptive evidence directory.
- Clean post-change full regression completed: 1,734 passed, 2 skipped, 207 subtests, one existing Google SDK deprecation warning, 13:54. The earlier transient browser failures were preserved in `initial-regression-with-transient-browser-failures.log` and both isolated reruns passed.
- Added the final live prompt-builder assertion after the full run; the complete adaptive test file reran 105 passed. Production code was unchanged by this test-only addition.
