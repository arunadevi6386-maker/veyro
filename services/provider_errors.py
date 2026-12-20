"""Provider-neutral upstream errors and safe HTTP normalization."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime


MAX_SAFE_RETRY_AFTER_SECONDS = 60
SAFE_TRANSPORT_ERROR_CATEGORIES = frozenset({
    "CONNECT_TIMEOUT",
    "READ_TIMEOUT",
    "CONNECTION_ERROR",
    "SSL_ERROR",
    "PROXY_ERROR",
    "TOO_MANY_REDIRECTS",
    "HTTP_TRANSPORT_ERROR",
    "REQUEST_EXCEPTION_OTHER",
    # Available only through the explicitly acknowledged local load harness.
    "LOAD_TEST_TIMEOUT",
    "LOAD_TEST_5XX",
})


class ProviderRateLimitError(Exception):
    """Safe representation of an upstream HTTP 429."""

    def __init__(self, provider, stage, status_code=429, retry_after=None, quota_category=None):
        super().__init__("Upstream AI provider rate limit")
        self.provider = provider
        self.stage = stage
        self.status_code = status_code
        self.retry_after = retry_after
        self.quota_category = quota_category


class ProviderOutputSafetyError(Exception):
    """A provider returned text that is unsafe to show or persist."""

    def __init__(self, provider, stage, status_code=200):
        super().__init__("Unsafe upstream AI provider output")
        self.provider = provider
        self.stage = stage
        self.status_code = status_code
        self.retry_after = None


class ProviderResponseFormatError(RuntimeError):
    """A successful HTTP response had no valid provider final answer.

    This is deliberately distinct from both transport failures and output
    safety failures.  It must never carry the raw provider response.
    """

    def __init__(self, provider, stage, status_code=200):
        super().__init__("Upstream AI provider returned an invalid response")
        self.provider = provider
        self.stage = stage
        self.status_code = status_code
        self.retry_after = None


class ProviderUnavailableError(RuntimeError):
    """Safe provider-neutral transport, timeout, or 5xx failure."""

    def __init__(self, provider, stage, status_code=503, transport_error_category=None):
        super().__init__("Upstream AI provider is unavailable")
        self.provider = provider
        self.stage = stage
        self.status_code = status_code
        self.retry_after = None
        # Diagnostics may retain only a fixed category, never a raw transport
        # exception whose request/response context could contain secrets.
        self.transport_error_category = (
            transport_error_category
            if transport_error_category in SAFE_TRANSPORT_ERROR_CATEGORIES
            else None
        )


class ProviderAuthenticationError(RuntimeError):
    """A provider rejected its server-side credential.

    This is safe to route around using an independent provider, but must never
    be retried against another model that shares the same credential.
    """

    def __init__(self, provider, stage, status_code=401):
        super().__init__("Upstream AI provider authentication failed")
        self.provider = provider
        self.stage = stage
        self.status_code = status_code
        self.retry_after = None


class ProviderInvalidRequestError(ValueError):
    """An upstream rejected a request that must not fan out to fallbacks."""

    def __init__(self, provider, stage, status_code=400):
        super().__init__("Upstream AI provider rejected the request")
        self.provider = provider
        self.stage = stage
        self.status_code = status_code
        self.retry_after = None


@dataclass(frozen=True)
class ProviderHttpSemantics:
    """Safe HTTP behavior for a normalized provider failure category."""

    status_code: int
    error: str
    error_code: str
    retryable: bool
    include_retry_after: bool = False


def provider_http_semantics(error):
    """Map provider failures to application semantics in one place.

    Only a real ``ProviderRateLimitError`` produces HTTP 429.  The mapping
    intentionally omits upstream bodies, credentials, and request details.
    """
    if isinstance(error, ProviderRateLimitError):
        return ProviderHttpSemantics(
            429, "AI service is busy right now. Please try again shortly.",
            "ai_rate_limited", True, True,
        )
    if isinstance(error, ProviderOutputSafetyError):
        return ProviderHttpSemantics(
            422, "The AI response could not be safely displayed.",
            "ai_output_blocked", False,
        )
    if isinstance(error, ProviderResponseFormatError):
        return ProviderHttpSemantics(
            502, "The AI service returned an invalid response. Please try again.",
            "ai_provider_response_invalid", True,
        )
    if isinstance(error, ProviderAuthenticationError):
        return ProviderHttpSemantics(
            503, "The configured AI service is unavailable.",
            "ai_provider_authentication_failed", False,
        )
    if isinstance(error, ProviderInvalidRequestError):
        return ProviderHttpSemantics(
            502, "The AI service could not process this request. Please try again.",
            "ai_provider_invalid_request", False,
        )
    if isinstance(error, ProviderUnavailableError):
        return ProviderHttpSemantics(
            503, "AI service timed out or is unavailable. Please try again.",
            "ai_service_unavailable", True,
        )
    raise TypeError("Unsupported provider failure type")


def provider_failure_allows_fallback(error):
    """Central fallback policy; no input or output-safety bypasses."""
    return isinstance(
        error,
        (
            ProviderRateLimitError,
            ProviderUnavailableError,
            ProviderResponseFormatError,
            ProviderAuthenticationError,
        ),
    )


def retry_after_seconds(error_or_response):
    """Read only a bounded Retry-After value without exposing headers."""
    response = error_or_response
    headers = getattr(response, "headers", None)
    if headers is None:
        response = getattr(error_or_response, "response", None)
        headers = getattr(response, "headers", None)
    if not headers:
        return None
    try:
        raw_value = headers.get("retry-after") or headers.get("Retry-After")
    except (AttributeError, TypeError):
        return None
    if not raw_value:
        return None
    try:
        seconds = math.ceil(float(raw_value))
    except (TypeError, ValueError):
        try:
            retry_at = parsedate_to_datetime(str(raw_value))
            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=timezone.utc)
            seconds = math.ceil((retry_at - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, IndexError, OverflowError):
            return None
    return seconds if 0 <= seconds <= MAX_SAFE_RETRY_AFTER_SECONDS else None


def raise_normalized_provider_error(provider, stage, response):
    """Raise a safe error from status/headers only, never response content."""
    status_code = getattr(response, "status_code", 0) or 0
    if status_code == 429:
        # Inspect only fixed provider quota identifiers, never retain raw bodies,
        # project numbers, URLs, credentials, or user content in diagnostics.
        category = None
        retry = retry_after_seconds(response)
        if provider == 'gemini':
            try:
                details = response.json().get('error', {}).get('details', [])
                for item in details[:10]:
                    if not isinstance(item, dict):
                        continue
                    delay = item.get('retryDelay')
                    if isinstance(delay, str) and delay.endswith('s'):
                        seconds = float(delay[:-1])
                        if math.isfinite(seconds) and 0 <= seconds <= 86400:
                            retry = max(retry or 0, math.ceil(seconds))
                    for violation in item.get('violations', [])[:10]:
                        identifier = str(violation.get('quotaId', '')).lower()
                        if 'perday' in identifier:
                            category = 'daily'
                        elif category != 'daily' and 'perminute' in identifier:
                            category = 'tokens_per_minute' if 'token' in identifier else 'requests_per_minute'
            except (ValueError, TypeError, AttributeError, OverflowError):
                pass
        raise ProviderRateLimitError(provider, stage, status_code, retry, category)
    if status_code in {401, 403}:
        raise ProviderAuthenticationError(provider, stage, status_code)
    if status_code in {400, 404, 422}:
        raise ProviderInvalidRequestError(provider, stage, status_code)
    raise ProviderUnavailableError(provider, stage, status_code or 503)
