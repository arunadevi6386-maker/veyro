"""Best-effort recording of safe provider observations."""

from __future__ import annotations

import time

from flask import g, has_request_context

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
        record_ai_event(
            request_id(),
            provider,
            model_id,
            stage,
            status,
            fallback,
            latency_ms,
            name,
        )
        raise
    latency_ms = round((time.monotonic() - started) * 1000)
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
