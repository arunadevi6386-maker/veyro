"""Best-effort recording of safe provider observations."""

from __future__ import annotations

import time
import logging
import os
import threading
from collections import Counter, deque
from contextlib import contextmanager

from flask import g, has_request_context


_LATENCY_DEBUG_VALUES = {"1", "true", "yes", "on"}
_RUNTIME_WINDOW_MAX_EVENTS = 10_000
_runtime_lock = threading.Lock()
_runtime_events = deque(maxlen=_RUNTIME_WINDOW_MAX_EVENTS)
_runtime_counters = Counter()


def _safe_route_name():
    """Return a route template, not a URL containing user-controlled values."""
    if not has_request_context():
        return "unknown"
    rule = getattr(getattr(g, "_veyro_request_rule", None), "rule", None)
    return str(rule or "unmatched")[:120]


def start_request_observation():
    """Start bounded request timing without collecting headers or payloads."""
    if has_request_context():
        g._veyro_request_started = time.monotonic()
        g._veyro_request_rule = getattr(__import__("flask").request, "url_rule", None)


def observe_http_response(status_code):
    """Record a compact per-process HTTP outcome for load-test diagnosis.

    This is deliberately in-memory and bounded.  Multi-worker deployments
    therefore use the existing persisted provider aggregates for fleet-wide
    history and treat this snapshot as one worker's live diagnostic window.
    """
    if not has_request_context():
        return
    started = getattr(g, "_veyro_request_started", None)
    latency_ms = max(0, round((time.monotonic() - started) * 1000)) if started else 0
    status = int(status_code or 0)
    event = (status, latency_ms, _safe_route_name())
    with _runtime_lock:
        _runtime_events.append(event)
        _runtime_counters["requests"] += 1
        _runtime_counters["http_4xx"] += int(400 <= status < 500)
        _runtime_counters["http_5xx"] += int(status >= 500)


def observe_database_failure():
    with _runtime_lock:
        _runtime_counters["database_failures"] += 1


def observe_application_failure():
    with _runtime_lock:
        _runtime_counters["application_failures"] += 1


def runtime_metrics_snapshot():
    """Return aggregate-only process telemetry safe for the admin health API."""
    with _runtime_lock:
        latencies = sorted(event[1] for event in _runtime_events)
        route_counts = Counter(event[2] for event in _runtime_events)
        counters = dict(_runtime_counters)

    def percentile(fraction):
        if not latencies:
            return None
        index = min(len(latencies) - 1, max(0, round((len(latencies) - 1) * fraction)))
        return latencies[index]

    return {
        "scope": "single_process_bounded_window",
        "window_events": len(latencies),
        "requests": int(counters.get("requests", 0)),
        "http_4xx": int(counters.get("http_4xx", 0)),
        "http_5xx": int(counters.get("http_5xx", 0)),
        "application_failures": int(counters.get("application_failures", 0)),
        "database_failures": int(counters.get("database_failures", 0)),
        "latency_p50_ms": percentile(0.50),
        "latency_p95_ms": percentile(0.95),
        "latency_p99_ms": percentile(0.99),
        "top_routes": [
            {"route": route, "requests": count}
            for route, count in route_counts.most_common(20)
        ],
    }


def latency_debug_enabled():
    """Whether safe per-request latency diagnostics are explicitly enabled."""
    return str(os.getenv("VEYRO_LATENCY_DEBUG", "")).strip().lower() in _LATENCY_DEBUG_VALUES


def start_ask_latency_trace():
    """Create one request-scoped trace. It contains timing data only."""
    if not has_request_context() or not latency_debug_enabled():
        return
    g._veyro_ask_latency = {
        "started": time.monotonic(),
        "stages": {},
        "generation_calls": 0,
    }


@contextmanager
def latency_stage(name):
    """Measure a bounded internal stage without retaining request content."""
    trace = getattr(g, "_veyro_ask_latency", None) if has_request_context() else None
    if trace is None:
        yield
        return
    started = time.monotonic()
    try:
        yield
    finally:
        elapsed_ms = round((time.monotonic() - started) * 1000)
        trace["stages"][name] = trace["stages"].get(name, 0) + elapsed_ms


def latency_provider_response(provider, model_id, status_code):
    """Record only the selected provider/model and safe response status."""
    trace = getattr(g, "_veyro_ask_latency", None) if has_request_context() else None
    if trace is None:
        return
    trace["provider"] = str(provider or "unknown")[:40]
    trace["model"] = str(model_id or "unknown")[:160]
    trace["provider_status"] = int(status_code or 0)
    trace["generation_calls"] += 1


def finish_ask_latency_trace():
    """Emit one developer-only, sanitized timing line for the current ask."""
    trace = getattr(g, "_veyro_ask_latency", None) if has_request_context() else None
    if trace is None:
        return None
    total_ms = round((time.monotonic() - trace["started"]) * 1000)
    stages = trace["stages"]
    fields = [
        "ASK_LATENCY",
        f"request_id={str(getattr(g, 'request_id', 'unknown'))[:80]}",
        f"auth_ms={stages.get('auth', 0)}",
        f"parse_ms={stages.get('parse', 0)}",
        f"input_ms={stages.get('input', 0)}",
        f"conversation_db_ms={stages.get('conversation_db', 0)}",
        f"routing_ms={stages.get('routing', 0)}",
        f"readiness_ms={stages.get('readiness', 0)}",
        f"context_ms={stages.get('context', 0)}",
        f"provider_ms={stages.get('provider', 0)}",
        f"provider_metrics_ms={stages.get('provider_metrics', 0)}",
        f"normalization_ms={stages.get('normalization', 0)}",
        f"safety_ms={stages.get('output_safety', 0)}",
        f"persist_ms={stages.get('persistence', 0)}",
        f"serialize_ms={stages.get('serialization', 0)}",
        f"provider={trace.get('provider', 'none')}",
        f"model={trace.get('model', 'none')}",
        f"provider_status={trace.get('provider_status', 0)}",
        f"generation_calls={trace['generation_calls']}",
        f"total_ms={total_ms}",
    ]
    logging.getLogger("veyro.latency").info(" ".join(fields))
    return {"total_ms": total_ms, "stages": stages.copy(), "generation_calls": trace["generation_calls"]}

def request_id():
    if has_request_context():
        return getattr(g, "request_id", None)
    return None


def observed_provider_call(provider, model_id, stage, callback):
    """Run one configured provider adapter and record metadata only."""
    # Resolve persistence only for an actual call. This keeps importing the AI
    # configuration free of database import-time output and side effects.
    from services.admin_repository import record_ai_event

    started = time.monotonic()
    fallback = str(stage).endswith("fallback")
    try:
        with latency_stage("provider"):
            result = callback()
    except Exception as error:
        latency_ms = round((time.monotonic() - started) * 1000)
        name = type(error).__name__
        status_code = getattr(error, "status_code", None)
        if status_code == 429 or name in {"RateLimitError", "ProviderRateLimitError"}:
            status = "rate_limited"
        elif name in {"ProviderUnavailableError", "APITimeoutError", "Timeout", "TimeoutError"}:
            status = "unavailable"
        elif name == "ProviderOutputSafetyError":
            status = "rejected"
        else:
            status = "failure"
        error_category = getattr(error, "transport_error_category", None) or name
        with latency_stage("provider_metrics"):
            record_ai_event(
                request_id(),
                provider,
                model_id,
                stage,
                status,
                fallback,
                latency_ms,
                error_category,
            )
        raise
    latency_ms = round((time.monotonic() - started) * 1000)
    with latency_stage("provider_metrics"):
        record_ai_event(
            request_id(),
            provider,
            model_id,
            stage,
            "success",
            fallback,
            latency_ms,
        )
    return result
