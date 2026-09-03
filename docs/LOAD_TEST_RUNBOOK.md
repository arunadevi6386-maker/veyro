# Veyro load-test runbook

`LOAD_HARNESS = READY`.

The harness exercises authenticated Flask/database routes with a deterministic provider. It does not send normal load traffic to OpenRouter, NVIDIA, Cloudflare, Gemini, BluesMinds, or any other live provider.

## Preconditions

Use an isolated database/environment only. Do not run this against production or Railway.

Start the local WSL target through the dotenv-loading wrapper. It reads the
repository-local `.env` inside the child process, verifies the non-secret
application database identity, forces deterministic mock mode, and never
prints connection values:

```powershell
wsl.exe -d Ubuntu --cd '/mnt/c/.../ai-website' -- bash -lc `
  'WEB_CONCURRENCY=2 GUNICORN_THREADS=8 GUNICORN_TIMEOUT=30 `
   ~/.venvs/veyro-perf/bin/python tools/run_local_mock_gunicorn.py'
```

The wrapper sets both mock switches, so text and vision provider calls use fixed
outcomes only for that target process. With either switch absent, normal
routing is unchanged. `LIVE_PROVIDER_CALLS` is off by default. It also enables
a bounded, per-worker PostgreSQL pool of 16 exclusive leases. On `close`, each
lease rolls back any open transaction before reuse; SQLite never uses this
pool.

## Run phased load

After the separate PostgreSQL track reports ready, run all target phases (replace the duration to suit the measurement window):

```powershell
python tools/load_test.py --base-url http://127.0.0.1:8000 --phases 10,25,50,75,100 --duration 120 --server-pid <gunicorn-parent-or-worker-pid>
```

Or run one phase:

```powershell
python tools/load_test.py --phases 50 --duration 120
```

Reports are written to ignored `load_results/` as JSON and Markdown. Pass `--results-dir` to choose another local output directory.

Each virtual user registers, logs in, creates/opens a conversation, sends normal text, reloads history, reads settings/sidebar/history/reminders/tasks/utilities, creates a deterministic task, stores and owner-reads a tiny test image, then cycles controlled provider success, timeout, 429, and 5xx outcomes. The mock outcomes use the normal `/ask` route and persistence behavior.

The harness sends distinct documentation-network `X-Forwarded-For` addresses so existing registration/IP rate limiting does not make a 100-user test artificially fail. That header behavior is for an isolated test target only.

## Result interpretation

The JSON report is the source of record. It captures total/success/failure requests, RPS, p50/p95/p99, HTTP 4xx/5xx, controlled provider timeout/429/5xx counts, database error headers, auth/session failures, route/status counts, grouped endpoint latency, and bounded failure samples. `--server-pid` samples the local Gunicorn master plus descendants when `psutil` is available; it is not Railway telemetry.

The current harness keeps `actual_50_user_capacity` as a conservative legacy
sentinel. Capacity is decided from the complete report and its documented
acceptance criteria, never by editing an emitted result file.

## Priority A local acceptance record (2026-09-02)

The official WSL/Gunicorn/PostgreSQL result is
`load_results/veyro-load-20260901T221152Z.json` (with matching Markdown). It
used 50 VUs, a 120-second duration, a 10-second ramp, 30-second request
timeout, `gthread` with 2 workers × 8 threads, the deterministic provider, and
the local `veyro_local` application database. It reached 50/50 ready users:
6,400 expected requests completed with zero unexpected, database, or
auth/session failures; p95/p99 were 732/2,816 ms at 47.28 RPS. The 150 HTTP
429 and 300 HTTP 503 responses were the prescribed mock outcomes. This is a
local measurement only and does not constitute Railway telemetry or a
production rollout.

## Technical-handoff 100-VU burst (2026-09-02)

`load_results/veyro-load-20260901T225555Z.json` is the one short strict
handoff burst after the Priority A tuning. It used the same local WSL/Gunicorn
2 x 8/PostgreSQL/pool-16 configuration, 100 VUs, 30 seconds of scenario time,
a 10-second batch ramp, a 30-second request timeout, master-and-worker local
telemetry, and deterministic mock providers only. It reached 100/100 ready
users and completed 3,800/3,800 expected requests with zero unexpected,
database, or auth/session failures. RPS was 81.98; p50/p95/p99 were
13/2,305/4,010 ms. The prescribed 100 timeout, 100 rate-limit, and 100 5xx
provider outcomes mapped to 100 HTTP 429s and 200 HTTP 503s; they are not
unexpected failures. Aggregate local process CPU averaged 0.02% (1.0% peak),
peak RAM was 552,407,040 bytes across three processes. This confirms graceful
local burst behavior, not 100-user production capacity.

## Optional live-provider canary

This is deliberately separate from load testing and is never run by pytest:

```powershell
$env:LIVE_PROVIDER_CALLS = '1'
python tools/load_test.py --live-provider-canary --allow-live-providers
```

Before using it, restart the target with `VEYRO_LOAD_TEST_MODE` and `VEYRO_LOAD_TEST_ACK` removed. It sends exactly one normal text request after an isolated local registration/login bootstrap. Record that call in the release notes.
