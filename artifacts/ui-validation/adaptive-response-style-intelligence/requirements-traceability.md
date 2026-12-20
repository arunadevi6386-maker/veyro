# Requirements traceability

| Requirement area | Implementation/evidence |
|---|---|
| Audit before change | `response-style-audit.md`; prompt/app/renderer/tests inspected |
| Natural conversation | Existing canonical style plus per-turn tone/intent policy |
| English/Hindi/Roman Hindi/Hinglish | Profile language/script inference and 100-scenario suite |
| Context and follow-ups | Recent history signal for follow-up references; regeneration wired |
| Dynamic length | Explicit brief/detailed detection plus mode-aware proportion |
| Intelligent formatting | Structure guidance remains advisory; existing renderer preserved |
| Visual selection | Visual consideration/suppression guidance; no keyword component fabrication |
| Interactive components | Existing schemas/validation/renderers preserved and browser-tested |
| Numerical/data honesty | Existing evidence-grounded chart/table rules preserved |
| All five modes | Focused mode composition test and provider report |
| Streaming/typewriter/rendering | Existing full regression and Edge suites; typed stream uses built messages |
| Security | No user text inserted into system block; existing allowlists/sanitization retained |
| Provider honesty | Exact external blockers retained; no fabricated live results |
| Skipped tests | Node-dependent reasons documented below |

## Existing skipped tests

1. `tests.test_personalized_welcome::test_homepage_greeting_uses_only_the_first_name` — Node is required for the focused homepage greeting helper test.
2. `tests.test_smart_titles::test_frontend_apply_title_targets_only_the_requested_sidebar_row` — Node.js is unavailable.

Neither skip is applicable to the adaptive presentation implementation; neither
was deleted or weakened.
