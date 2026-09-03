# Veyro load-test result schema

Schema version `1.0` is emitted by `tools/load_test.py`.

```text
{
  schema_version: string,
  started_at: ISO-8601 UTC string,
  base_url: string,
  actual_50_user_capacity: "NOT_MEASURED_UNTIL_SQL_TRACK_READY",
  reports: [{
    phase_virtual_users: integer,
    ready_virtual_users: integer,
    duration_seconds: integer,
    elapsed_seconds: number,
    provider_mode: "deterministic_mock_required" | "single_live_canary",
    live_provider_calls: boolean,
    total_requests, success_count, failure_count: integer,
    requests_per_second: number,
    latency_ms: {p50, p95, p99: integer | null},
    http_4xx, http_5xx: integer,
    provider_timeout_count, provider_429_count, provider_5xx_count: integer,
    database_failure_count, auth_session_failure_count: integer,
    status_counts, route_counts: object,
    route_latency_ms: {
      route: {count: integer, p50, p95, p99: integer | null}
    },
    failure_samples: [{route, status?, expected?, transport?}],
    local_process: {
      available: boolean,
      cpu_percent_average?, cpu_percent_peak?: number,
      ram_bytes_peak?, process_count_peak?: integer,
      note: string
    }
  }]
}
```

No prompts, response bodies, credentials, cookies, Authorization headers, private attachment contents, hidden reasoning, or provider payloads are written to the report.

`route_latency_ms` groups resource identifiers (for example,
`/conversation/:id`) so endpoint distributions are interpretable across
virtual users. When `psutil` is present, `local_process` aggregates the passed
Gunicorn master and its current worker descendants; it is strictly local
telemetry, never Railway/production telemetry.
