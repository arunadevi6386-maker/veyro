# Adaptive Response Style & Presentation Intelligence

Date: 2026-12-15 (Asia/Calcutta)

## Outcome

The existing Veyro prompt, structured-response registry, safe Markdown renderer,
streaming finalizer, attachment/vision path, PDF path, and optical selector were
preserved. The missing application-side layer was per-turn presentation analysis:
the canonical prompt described adaptation, but the request did not provide
bounded context about the current language, intent, length, tone, or visual need.

`services/presentation_intelligence.py` now infers that policy without a provider
call and emits a short advisory block. It never chooses or fabricates a chart,
image, form, source, URL, or answer. Explicit user constraints take priority.
Neutral requests omit the block and reuse the existing canonical prompt object,
preserving the established route contract.

## Files changed for this task

- `services/presentation_intelligence.py` — bounded profile and prompt block.
- `services/prompts.py` — optional `presentation_context` composition.
- `app.py` — normal/streamed/vision/regeneration wiring.
- `tests/test_adaptive_response_style.py` — 100-scenario deterministic suite.

Existing optical, multimodal, PDF, renderer, provider, security, and UI changes
remain in the dirty worktree and were not reset or redesigned.

## Verification

- Focused adaptive/prompt/renderer/mode/regeneration suites: 156 + 102 passed
  across the two focused runs; one existing Google SDK deprecation warning.
- The complete adaptive file, including the live app prompt-builder assertion,
  reran at 105 passed.
- Edge browser coverage (structured response desktop/mobile, optical selector,
  and global liquid toggle): 11 passed.
- Security/renderer/structured-response focused validation: 38 passed.
- Python compilation and `git diff --check`: clean; Git only reported the
  workspace's existing LF/CRLF normalization warnings.
- Full post-change regression: **1,734 passed, 2 skipped, 207 subtests passed**
  in 13:54, with one existing Google SDK deprecation warning. The suite includes
  the 104 new adaptive tests.

No production deployment, push, voice development, or widget redesign was done.
