# Veyro Work-PDF closure audit — Mega Run 1

| # | Item | Final status |
|---:|---|---|
| 1 | Google OAuth | `BLOCKED_EXTERNAL` |
| 2 | Security and user-data isolation | `DONE` |
| 3 | Terms, privacy, and consent engineering | `DONE` |
| 4 | Admin dashboard | `DONE` |
| 5 | Chat, Recent Chats, and History | `DONE` |
| 6 | Composer accent | `DONE` |
| 7 | Responsive/static regression | `DONE_LOCAL_EXTERNAL_QA_REMAINS` |
| 8 | Vision/File/Chat E2E | `DONE` |
| 9 | Automated/two-user release gate | `DONE` |
| 10 | Monitoring, health, and rollback preparation | `DONE` |
| 11 | Private Alpha release gate | `BLOCKED_EXTERNAL` |
| 12 | Sizing and appearance | `DONE` |
| 13 | AI personality | `DONE` |
| 14 | Generate Prompt and Undo | `DONE` |
| 15 | Think | `DONE` |
| 16 | Generate Image icon | `DONE` |
| 17 | Image Viewer local QA | `DONE` |
| 18 | Recent Chat sizing | `DONE` |
| 19 | Sidebar Search | `DONE` |
| 20 | Professional Settings | `DONE` |
| 21 | Reminders/time/date/calculator | `DONE` |
| 22 | Mobile sidebar cleanup | `DONE` |
| 23 | Create Task | `DONE` |
| 24 | Deep Research local verification | `DONE` |
| 25 | Removed by user | `REMOVED` |
| 26 | Sent accent | `DONE` |
| 27 | Skills menu fix | `DONE` |

No numbered roadmap item is locally incomplete for a known non-SQL reason. The remaining local closure dependency is measured PostgreSQL-backed scaling/load evidence, not an unimplemented roadmap feature.

## Mega Run 2 PostgreSQL evidence

`POSTGRESQL_STAGE_B = COMPLETE_LOCAL_EVIDENCE`.

On 2026-09-02, repository-local dotenv loading verified the local application and disposable PostgreSQL targets without disclosing either connection value. Both accepted `SELECT 1`; the application target identity was `veyro_local` and the disposable target identity was `veyro_test`. Schema version 2 initialized idempotently on both. All 30 Veyro application tables, required indexes, foreign keys, and check constraints were present.

Real disposable-target CRUD covered authentication/users/consent, conversations/history, preferences/personality, tasks/reminders, owner-scoped attachments, audit events/reports/settings, and two-user isolation. Explicit rollback and 16 concurrent PostgreSQL writers passed with no duplicate identities. PostgreSQL-focused regression: 7 passed. SQLite compatibility/two-user/load contracts: 30 passed. Final SQLite regression: 659 passed with 136 subtests passed.

SQLite-to-PostgreSQL migration dry run read 5,264 rows across 30 tables without contacting PostgreSQL. Apply-mode verification against `veyro_test` migrated all 5,264 rows with zero count mismatches and synchronized 16 identity sequences while leaving the SQLite source unchanged. Exact checks covered all 30 single-column primary-key tables, 3,044 timestamp values, 37 foreign keys, 1,161 chat ownership joins, 75 attachment ownership joins, duplicate re-apply (0 inserted / 5,264 skipped), and post-migration sequence advancement. A deliberately failed initial apply was fully rolled back with zero destination application rows.

Evidence-backed fixes made during the run: PostgreSQL compatibility-row value access in sequence synchronization and history hydration; UTC transaction timezone during migration so SQLite UTC text retains its instant; load-harness conversation priming and phase-unique documentation-range client IPs; mock-only startup without a live OpenRouter credential; and an inert pytest-only SDK key. Normal provider routing/configuration remains unchanged.

| Mock-only PostgreSQL phase | Reached | Requests | RPS | p50 / p95 / p99 | Classification |
|---:|---:|---:|---:|---:|---|
| 10 VU | 10 | 1,480 | 21.29 | 284 / 1,432 / 1,701 ms | `PASS` |
| 25 VU | 25 | 1,700 | 21.90 | 685 / 3,351 / 4,182 ms | `PASS` |
| 50 VU | 50 | 1,900 | 19.08 | 1,485 / 7,470 / 8,978 ms | `DEGRADED` |
| 75 VU | 75 | 2,850 | 21.51 | 1,890 / 11,856 / 12,870 ms | `DEGRADED` |
| 100 VU | 49 | 2,454 | 21.61 | 1,232 / 7,372 / 11,690 ms | `FAIL` |

Every ready user received only controlled deterministic provider results. Database and auth/session error counters were zero throughout. The reported 429/503 counts were the planned mock provider outcomes, not unexpected HTTP failures. The 100-VU failure was 51 login read timeouts during concurrent bootstrap on the Windows Flask development server. `psutil` was unavailable; Windows captured an approximately 40 MB target working set during the 50-VU phase, but no normalized CPU percentage.

At the time of that earlier table, the baseline was `gthread`, 2 workers, 4
threads, and 30 seconds. Its former Windows-host limitation is historical only:
the final evidence below uses WSL2 Ubuntu and supersedes this pending
Gunicorn-capacity assessment.

The prior capacity assessment below is superseded by the final WSL/Gunicorn
retest. External Work-PDF blockers remained Google OAuth and private-alpha
external validation; item 25 remains `REMOVED`.

## Priority A final WSL/Gunicorn retest (2026-09-02)

`PRE_MASTER_TASK_1 = DONE_LOCAL`; `PRE_MASTER_TASK_2 = DONE_LOCAL`.

The original WSL/Gunicorn report at
`load_results/veyro-load-20260901T214744Z.json` showed p95/p99 latency of
6,231/9,490 ms with `gthread` 2 workers × 4 threads. Two bounded diagnostic
probes showed all route classes queueing while the Gunicorn master-and-worker
group remained CPU-idle. A direct local PostgreSQL timing probe measured a new
connection plus `SELECT 1` at 109.58 ms on average, versus 2.55 ms for a
reused connection. Repository methods open several independent connections on
the `/ask` path, so repeated WSL-to-Windows PostgreSQL handshakes were the
primary bottleneck; the eight request slots amplified queueing.

The minimal fix is a process-local, opt-in PostgreSQL connection pool. A lease
is exclusive to one repository operation/thread; `close()` rolls back any
open transaction before return, and failed resets discard the physical
connection. SQLite continues to use its existing connection path. The
local-load wrapper enables a bounded pool of 16 leases per worker and Gunicorn
was changed only after the diagnostic comparison to `gthread`, 2 workers × 8
threads, timeout 30 seconds. No provider behavior, request scenario, schema,
or user data was removed or weakened.

The single official final retest is
`load_results/veyro-load-20260901T221152Z.json` and its Markdown companion.
It used WSL2 Ubuntu, local PostgreSQL `veyro_local`, deterministic mock
provider only, 50 VUs, 120 seconds, 10-second ramp, 30-second timeout, and
master/worker process telemetry. All 50 users became ready. Of 6,400 requests,
6,400 matched their expected result with zero unexpected failures, zero
database failures, and zero auth/session failures. The planned mock outcomes
were 150 timeout-class 503s, 150 rate-limit 429s, and 150 5xx-class 503s.
Measured RPS was 47.28; p50/p95/p99 were 10/732/2,816 ms. Aggregate local
Gunicorn master-and-worker CPU averaged 0.05% (2.6% peak), peak RAM was
680,198,144 bytes across three processes. This local telemetry is not Railway
telemetry.

| Measure | Before | Official after | Change |
|---|---:|---:|---:|
| RPS | 17.35 | 47.28 | +172.5% |
| p50 | 1,342 ms | 10 ms | -99.3% |
| p95 | 6,231 ms | 732 ms | -88.3% |
| p99 | 9,490 ms | 2,816 ms | -70.3% |

`PRIORITY_A_50_VU_GATE_PASS`.
`CAN_VEYRO_SUPPORT_50_CONCURRENT_ACTIVE_USERS = YES` for the measured local
WSL/Gunicorn/PostgreSQL configuration only. It is not a production capacity
claim. The remaining Work-PDF external gates are Google OAuth verification,
real-device QA, and private-alpha/release validation; item 25 remains
`REMOVED`.

After the final result, the complete local suite ran once with the disposable
PostgreSQL integration target loaded privately: **660 passed, 136 subtests
passed** in 78.62 seconds. This supersedes the earlier 659-pass SQLite-only
count and preserves both SQLite and PostgreSQL coverage.

## NVIDIA/provider audit

| Candidate | Status | Boundary |
|---|---|---|
| Nemotron 3.5 Lightning 30B-A3B | `VERIFIED` | Text and Think capability evidence exists; routing remains explicit readiness-gated. |
| DeepSeek V4 Pro 0813 | `IMPLEMENTED_BUT_GATED` | OpenAI-compatible adapter/catalog path exists; capability needs distinct live readiness before routing. |
| Kimi K3 | `IMPLEMENTED_BUT_GATED` | Catalog and compatible adapter path; no live capability verification. |
| Muse Glimmer 30B | `IMPLEMENTED_BUT_GATED` | Catalog and compatible adapter path; no live capability verification. |
| Nemotron 3 Ultra 550B-A55B | `IMPLEMENTED_BUT_GATED` | Registered as the heavy reasoning candidate; separate readiness gate. |
| Nemotron Parse | `IMPLEMENTED_BUT_GATED` | Bounded image-only parse payload adapter; no routing/live verification. |
| Nemotron 3 Embed 1B | `IMPLEMENTED_BUT_GATED` | Separate bounded embeddings adapter; retrieval is not coupled to answer routing. |
| Riva Translate 4B Instruct V2 | `IMPLEMENTED_BUT_GATED` | Bounded explicit-language payload adapter; no automatic language detection. |
| Nemotron Omni/video understanding | `EXTERNAL_CONTRACT_REQUIRED` | Catalog candidate lacks a sufficiently specific safe hosted upload contract. |
| Cosmos Reasoner | `EXTERNAL_CONTRACT_REQUIRED` | Hosted video-upload request contract is insufficient. |
| Cosmos video generation | `EXTERNAL_CONTRACT_REQUIRED` | Model card does not establish a safe public endpoint contract. |
| NVIDIA Content Safety | `EXTERNAL_CONTRACT_REQUIRED` | No concrete hosted contract was found in this repository; existing output safety remains active. |

No live provider call is made by this closure work. Conversational voice is not implemented.

## Pre-Master Tasks 3 and 4 closure (2026-09-02)

`PRE_MASTER_TASK_3 = DONE_LOCAL`. The provider boundary remains backend-only:
the common NVIDIA OpenAI-compatible client normalizes transport, 429, 5xx and
malformed-response errors; the router deduplicates attempts, bounds fallback
to eligible candidates, and applies cooldown after repeated transient failures.
Normal OpenRouter/Gemini/Cloudflare/BluesMinds candidates remain ordered ahead
of NVIDIA unless the explicit local Lightning canary is configured and every
readiness gate passes. Think uses a separate request class and bounded
reasoning budget; private reasoning is discarded at the NVIDIA response
boundary. Existing vision and Cloudflare image-generation paths are unchanged.

| Internal key / capability | Hosted model ID | Status | Adapter / router / fallback / tests | Live status or blocker |
|---|---|---|---|---|
| `nvidia_nemotron_35_lightning` text, chat, reasoning | `nvidia/nemotron-3.5-lightning-30b-a3b` | `VERIFIED_LIVE` | Common chat adapter; optional explicit canary; bounded existing-provider fallback; provider/readiness/response-contract tests | Historical text and Think verification is encoded capability-by-capability; current routing still requires configured, healthy, explicitly enabled readiness. |
| `nvidia_deepseek_v4_pro` text/reasoning/coding | `deepseek-ai/deepseek-v4-pro-0813` | `IMPLEMENTED_AND_GATED` | Common chat adapter and reasoning candidate; no automatic fallback promotion; router/readiness tests | Capability-specific live verification and explicit routing enablement absent. |
| `nvidia_nemotron_3_ultra` text/reasoning/coding | `nvidia/nemotron-3-ultra-550b-a55b` | `IMPLEMENTED_AND_GATED` | Common chat adapter and reasoning candidate; router/readiness tests | Capability-specific live verification and explicit routing enablement absent. |
| `nvidia_kimi_k3` vision/multimodal | `moonshotai/kimi-k3` | `IMPLEMENTED_AND_GATED` | OpenAI-compatible vision payload and capability route; vision/router tests | No independent live vision verification. |
| `nvidia_muse_glimmer` vision/multimodal | `meta/muse-glimmer-30b` | `IMPLEMENTED_AND_GATED` | OpenAI-compatible vision payload and capability route; vision/router tests | No independent live vision verification. |
| `nvidia_nemotron_embed` embedding | `nvidia/nemotron-3-embed-1b` | `IMPLEMENTED_AND_GATED` | Bounded dedicated embeddings adapter, never answer routing; adapter/readiness tests | No live capability verification or user-routing enablement. |
| `nvidia_riva_translate` translation | `nvidia/riva-translate-4b-instruct-v2` | `IMPLEMENTED_AND_GATED` | Explicit-language bounded payload; specialist route and adapter tests | No live capability verification; no automatic language detection. |
| `nvidia_nemotron_parse` document parse/OCR | `nvidia/nemotron-parse` | `IMPLEMENTED_AND_GATED` | Bounded PNG/JPEG payload; capability router and adapter tests | No live capability verification; ordinary attachment ownership remains unchanged. |
| `nvidia_cosmos3_nano_reasoner` video understanding | `nvidia/cosmos3-nano-reasoner` | `EXTERNAL_ACCESS_REQUIRED` | Registered but non-routable unless eligible; router tests | Safe hosted video-upload request contract is unavailable. |
| `nvidia_cosmos3_nano` video generation | `nvidia/cosmos3-nano` | `EXTERNAL_ACCESS_REQUIRED` | Registered but non-routable; existing video provider behavior retained | Public generation endpoint/payload contract is insufficient. |
| `nvidia_flux_2_klein` image generation | `black-forest-labs/flux.2-klein-4b` | `EXTERNAL_ACCESS_REQUIRED` | Catalog-only; existing Cloudflare image generation preserved and tested | Preview contract is restricted to example-image editing; no safe Veyro route is assumed. |
| `nvidia_canary_1b_asr` ASR/voice | none | `DEFERRED_BY_USER` | No route or adapter is enabled; catalog test confirms local API unavailability | Voice is explicitly out of scope and deferred by user. |
| NVIDIA Content Safety | none | `EXTERNAL_ACCESS_REQUIRED` | Existing output-safety boundary remains active; no NVIDIA safety route added | No supported hosted contract is represented in the repository. |

Task 3 focused combined regression: **175 passed, 9 subtests passed**. It
covered NVIDIA adapter/error contracts, capability readiness, canary gating,
existing provider ordering and fallback bounds, Think privacy, vision,
image-generation preservation, and auth/ownership paths. All tests were
mocked or local; no live provider traffic occurred.

`TASK_4_CODE_READY = YES`. Normal registration, duplicate handling, invalid
credentials, secure session creation/persistence, logout, protected routes,
and owner scoping are covered by local tests. Google OAuth now has mocked
coverage for success, state replay/missing state, cancellation, token failure,
missing verified identity, existing-account linking, new-account consent,
duplicate prevention, secure session creation, and safe fixed redirects.
Mocks do not prove Google-hosted browser OAuth.

`PRE_MASTER_TASK_4 = WAITING_FOR_MANUAL_GOOGLE_OAUTH`. The remaining external
gate is one local browser flow using an already-authorized Google OAuth client
and redirect URI; no production Google Cloud or Railway setting was changed.

Final consolidated local regression for Tasks 3 and 4: **665 passed, 136
subtests passed** in 80.01 seconds. This supersedes the earlier 660-pass
baseline; the additional coverage is mocked Google OAuth callback behavior.

## Pre-Master Tasks 5 and 6 closure (2026-09-02)

`PRE_MASTER_TASK_5 = DONE_LOCAL`; `PRE_MASTER_TASK_6 = DONE_LOCAL`.

The Task 5 source review and two-user tests found no remaining owner-scope or
authorization defect in the reviewed user-facing paths. Authentication derives
the owner from the server session; request body/query user IDs are not used as
authorization substitutes. Missing and foreign resources use the same safe
denial/not-found style where applicable and do not expose private content.

| Resource boundary | Two-user / authorization evidence |
|---|---|
| Conversations, messages, history, search | Listing, opening, rename, delete, bulk-delete, sources, and guessed IDs are owner-filtered; foreign conversation access is denied. |
| Attachments and generated files | Attachment metadata joins chats and owner conversations before file resolution; server-generated storage keys are traversal-checked; another user receives no image/file access. |
| Settings, profile, subscription | Reads and updates use only the authenticated user ID; preferences/personality do not cross accounts. |
| Tasks and reminders | List/read/update/delete all include owner scope; foreign and guessed IDs return safe not-found responses. |
| Session and utilities | Protected routes reject logged-out sessions; logout clears user/conversation session state; utilities use the authenticated identity. |
| Admin | Server-side database role/permission checks defeat manipulated session roles; normal users cannot invoke admin APIs or self-promote. |

PostgreSQL relevance was rechecked on the disposable `veyro_test` target.
The new real pool test intentionally left a write uncommitted, returned the
sole pooled lease, then proved the next lease could not observe it. This
confirms rollback/reset between requests; the pool is exclusive per lease and
does not share transaction or user state. Existing PostgreSQL transaction,
schema, and concurrent-writer tests remain included in the local suite.

Task 6 automated lifecycle evidence is:

`upload -> validated normalized image -> server-generated private storage key
-> owner-scoped attachment metadata -> vision/chat request -> user and
assistant message persistence -> conversation history hydration ->
owner-checked image fetch`.

Valid images and documents retain type/size/content validation; unsafe paths,
missing attachments, foreign attachment IDs, invalid files, and oversized
requests fail safely. Multi-image and legacy single-image behavior remain
covered. Existing OpenRouter vision remains available, NVIDIA stays additive
and capability-gated, and Cloudflare image generation is preserved. Mocked
timeout, 429, unavailable, malformed-result, and 5xx paths keep the Flask
process healthy and persist no fabricated assistant error or duplicate reply.

Focused Tasks 5/6 regression: **181 passed, 89 subtests passed**. It included
two-user conversation/chat/attachment/settings/tasks/reminders cases, admin
authorization, session protection, upload/history/image retrieval, vision,
provider-failure consistency, SQLite compatibility, and disposable PostgreSQL
pool isolation. No live provider traffic was used.

Final consolidated local regression for Tasks 5 and 6: **666 passed, 136
subtests passed** in 82.84 seconds. This supersedes the earlier 665-pass
baseline; the added test is the real PostgreSQL pooled-lease reset check.

## PRE-MASTER FREEZE — Tasks 7 through 13 (2026-09-02)

`PRE_MASTER_ACTIONABLE_WORK = COMPLETE`.
`PRE_MASTER_FREEZE = PASS_PENDING_MANUAL_DEVICE_QA`.

### Task 7 — browser and real-device readiness

Automated/static coverage exercises authentication and protected redirects,
Google callback contracts, chat/history/sidebar search, attachments and
owner-scoped retrieval, settings/personality, tasks/reminders/utilities, admin
authorization, responsive sidebar behavior, and mobile visual-viewport,
keyboard, composer, resize/orientation, and attachment presentation contracts.
No agent physically tested an iPhone or Android device. One consolidated manual
device pass remains below; no local responsive blocker was found.

Focused Task 7–13 verification: **168 passed, 80 subtests passed**. It covered
the browser/mobile contracts, Google callback states, admin health/authorization,
attachments, settings/tasks/history/sidebar behavior, Gunicorn configuration,
load-harness contracts, and disposable PostgreSQL integration.

### Strict Technical Handoff 100-VU burst

`load_results/veyro-load-20260901T225555Z.json` and its Markdown companion are
the one short final burst using WSL2, Gunicorn `gthread` 2 workers x 8 threads,
the local PostgreSQL application target, pool-16, and deterministic mock
providers only. It used 100 VUs, 30 seconds of scenario time, a 10-second
ramp, and a 30-second timeout. All **100/100** users became ready; **3,800 /
3,800** requests matched expected outcomes at **81.98 RPS**. p50/p95/p99 were
**13 / 2,305 / 4,010 ms**. Unexpected, database, and auth/session failures
were all **0**. The prescribed mock outcomes were timeout **100**, 429 **100**,
and 5xx **100** (HTTP 4xx/5xx: **100/200**). Aggregate local Gunicorn process
CPU averaged **0.02%** (peak **1.0%**), peak RAM was **552,407,040 bytes**
across three processes. The target remained healthy after the burst. This is a
graceful-local-burst handoff check, not a production 100-user capacity claim.

### Task 8 — monitoring, health, and rollback

`/health` is a database-readiness signal: it performs `SELECT 1`, returns
sanitized `ok`/`unhealthy` status, and stays available during maintenance.
The protected admin health endpoint reports bounded per-process request/error
window data, persisted provider status aggregates, schema/backend status, and
safe process metadata. It neither returns credentials nor request/provider
content. The runtime-window scope and local Gunicorn CPU/RAM samples are
explicitly local telemetry, not Railway/fleet telemetry.

One PostgreSQL-specific admin-health defect was found and fixed: two unnamed
aggregate columns collided in the compatibility-row mapping. Explicit aliases
now keep both counters addressable, with disposable PostgreSQL coverage.
`ROLLBACK_CHECKLIST.md` now distinguishes application rollback from database
restore and requires backup, count/FK/sequence validation before destructive
data recovery. No production failure, shutdown, Railway telemetry, or rollback
was simulated or claimed.

### Task 9 — production release preparation

`PRODUCTION_MIGRATION_CHECKLIST.md` now records the proven local PostgreSQL
schema/migration evidence, safe SQLite migration preflight/apply sequence,
durable-storage caveat, deliberate production pool/Gunicorn configuration,
secret-safe environment checklist, ordered smoke sequence, and rollback
boundary. It expressly does not authorize a deploy, production migration,
Railway change, or Google OAuth change. The successful local pool-enabled 2 x
8 configuration is an evidence-backed production measurement starting point,
not an automatic production setting.

### Task 10 — old roadmap closure matrix

| # | Current source-of-truth status |
|---:|---|
| 1 | `DONE_CODE_EXTERNAL_QA_REMAINS` |
| 2 | `DONE` |
| 3 | `DONE` |
| 4 | `DONE` |
| 5 | `DONE` |
| 6 | `DONE` |
| 7 | `DONE_CODE_EXTERNAL_QA_REMAINS` |
| 8 | `DONE` |
| 9 | `DONE` |
| 10 | `DONE` |
| 11 | `DONE_CODE_EXTERNAL_QA_REMAINS` |
| 12 | `DONE` |
| 13 | `DONE` |
| 14 | `DONE` |
| 15 | `DONE` |
| 16 | `DONE` |
| 17 | `DONE_CODE_EXTERNAL_QA_REMAINS` |
| 18 | `DONE` |
| 19 | `DONE` |
| 20 | `DONE` |
| 21 | `DONE` |
| 22 | `DONE_CODE_EXTERNAL_QA_REMAINS` |
| 23 | `DONE` |
| 24 | `DONE` |
| 25 | `REMOVED` |
| 26 | `DONE` |
| 27 | `DONE` |

Item 25 remains **REMOVED BY USER** and was not reintroduced.

### Task 11 — release-blocker sweep

Focused source, PostgreSQL, health, authentication/authorization, attachment,
migration, startup/Gunicorn, deterministic-provider, and responsive-contract
review found no remaining known `CRITICAL` or `HIGH` local defect. The sole
reproducible PostgreSQL health issue found in this sweep was corrected above.
There are no accepted Medium release blockers. Low/external items are physical
device evidence and post-approval production observability, neither of which
is fabricated as local verification.

### Task 12 — private alpha gate

`PRIVATE_ALPHA_READY_AFTER_MANUAL_DEVICE_QA` for local code evidence. Priority
A 50-VU and strict 100-VU mock-burst evidence, Priority B boundaries, auth,
isolation, consent/admin, chat/history, attachments, migration preparation,
monitoring, rollback, and local regression are complete. Voice remains
explicitly deferred; gated NVIDIA external contracts are not current routing
requirements. Production deployment/HTTPS smoke and real-device evidence
remain outside this local run and require approval.

### Task 13 — authoritative freeze boundary

All actionable local infrastructure and roadmap work through Tasks 1–13 is
closed. Existing uncommitted WIP remains preserved. No credential value is in
these records. The only remaining pre-Master evidence is the consolidated
physical-device/manual pass below; later production deployment is intentionally
deferred until after Master PDF Phase 12 and explicit approval. Final full
PostgreSQL-plus-SQLite regression: **667 passed, 136 subtests passed** in
80.71 seconds.

### One consolidated manual device checklist

1. **Desktop (Chrome/Edge/Firefox):** use the approved live Google-login path,
   confirm session persistence/logout, normal and long chat/history/search,
   one image/file attachment and viewer, and settings/sidebar.
2. **iPhone Safari:** login, chat send/loading/error, keyboard-visible composer
   and orientation/resize, sidebar open/close, attachment/viewer/history, and
   logout.
3. **Android Chrome:** repeat the iPhone core flow (login, composer/keyboard,
   sidebar, attachment/viewer/history, logout).

Do this once after the approved hosting context is available; do not alter
Google OAuth settings merely to perform it.
