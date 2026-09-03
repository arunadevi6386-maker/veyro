"""Explicitly gated deterministic provider used by the local load harness.

This module is intentionally small and is never selected by normal routing.
It exists so a load run can exercise the real Flask persistence/session paths
without sending traffic to an AI provider.  Both environment switches are
required; leaving either absent keeps normal provider routing untouched.
"""

from __future__ import annotations

import os

from services.provider_errors import ProviderRateLimitError, ProviderUnavailableError
from services.provider_results import normalized_text_result


_TRUE_VALUES = {"1", "true", "yes", "on"}
_ACKNOWLEDGEMENT = "I_UNDERSTAND_MOCK_PROVIDER"
_MARKER = "[VEYRO_LOAD_PROVIDER_OUTCOME:"


def enabled(env=None):
    source = os.environ if env is None else env
    return (
        str(source.get("VEYRO_LOAD_TEST_MODE", "")).strip().lower() in _TRUE_VALUES
        and str(source.get("VEYRO_LOAD_TEST_ACK", "")).strip() == _ACKNOWLEDGEMENT
    )


def _outcome(messages):
    """Read only the harness marker, never retain or emit user content."""
    for message in reversed(messages or []):
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or _MARKER not in content:
            continue
        tail = content.split(_MARKER, 1)[1]
        value = tail.split("]", 1)[0].strip().lower()
        return value if value in {"success", "timeout", "429", "5xx"} else "success"
    return "success"


def complete(messages, stage):
    """Return a fixed result or a normalized simulated upstream failure."""
    outcome = _outcome(messages)
    if outcome == "timeout":
        raise ProviderUnavailableError(
            "load_test", stage, status_code=504,
            transport_error_category="LOAD_TEST_TIMEOUT",
        )
    if outcome == "429":
        raise ProviderRateLimitError("load_test", stage, status_code=429, retry_after=1)
    if outcome == "5xx":
        raise ProviderUnavailableError(
            "load_test", stage, status_code=503,
            transport_error_category="LOAD_TEST_5XX",
        )
    return normalized_text_result(
        "load_test", "deterministic-v1", "Load-test provider response.", stage,
    )
