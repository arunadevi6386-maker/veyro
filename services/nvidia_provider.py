"""Bounded OpenAI-compatible NVIDIA chat-completions client."""

from __future__ import annotations

from dataclasses import dataclass

import requests

from services.provider_errors import (
    ProviderResponseFormatError,
    ProviderUnavailableError,
    raise_normalized_provider_error,
)
from services.provider_results import normalized_text_result
from services.operational_metrics import latency_provider_response


NVIDIA_CHAT_COMPLETIONS_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
DEFAULT_NVIDIA_REASONING_BUDGET = 512
MAX_NVIDIA_REASONING_BUDGET = 4096


def _transport_error_category(error):
    """Return fixed, non-sensitive diagnostics for Requests transport errors."""
    exceptions = requests.exceptions
    # Several Requests errors inherit from ConnectionError/Timeout, so test
    # the most specific cases first.
    if isinstance(error, exceptions.ConnectTimeout):
        return "CONNECT_TIMEOUT"
    if isinstance(error, exceptions.ReadTimeout):
        return "READ_TIMEOUT"
    if isinstance(error, exceptions.ProxyError):
        return "PROXY_ERROR"
    if isinstance(error, exceptions.SSLError):
        return "SSL_ERROR"
    if isinstance(error, exceptions.TooManyRedirects):
        return "TOO_MANY_REDIRECTS"
    if isinstance(error, exceptions.ConnectionError):
        return "CONNECTION_ERROR"
    if isinstance(error, exceptions.HTTPError):
        return "HTTP_TRANSPORT_ERROR"
    return "REQUEST_EXCEPTION_OTHER"


@dataclass(frozen=True)
class NvidiaReasoningOptions:
    """Narrow, provider-neutral request for NVIDIA's Think mode.

    The public application only selects ``enabled`` from its existing
    ``TEXT_REASONING`` class. A caller cannot supply an unbounded budget.
    ``reasoning_budget`` is a platform request field, not user-visible text.
    """

    enabled: bool = False
    budget: int | None = None

    def resolved_budget(self, max_tokens):
        """Return a bounded budget that leaves room for a final answer."""
        if not self.enabled:
            if self.budget is not None:
                raise ValueError("A reasoning budget requires Think mode.")
            return None
        if self.budget is None:
            budget = DEFAULT_NVIDIA_REASONING_BUDGET
        elif isinstance(self.budget, bool) or not isinstance(self.budget, int):
            raise ValueError("Reasoning budget must be an integer.")
        else:
            budget = self.budget
        if not 1 <= budget <= MAX_NVIDIA_REASONING_BUDGET:
            raise ValueError("Reasoning budget is outside Veyro's safe range.")
        if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or max_tokens <= budget:
            raise ValueError("max_tokens must exceed the reasoning budget.")
        return budget


class NvidiaChatProvider:
    """Own NVIDIA transport, headers, payload delivery, and response parsing."""

    def __init__(self, api_key, timeout_seconds, base_url=NVIDIA_CHAT_COMPLETIONS_URL):
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds
        self.base_url = base_url

    @property
    def configured(self):
        return bool(self.api_key and str(self.api_key).strip())

    def headers(self):
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def complete(self, payload, stage, reasoning=None):
        """Make exactly one bounded request; routing owns retries/failover."""
        if not self.configured:
            raise ProviderUnavailableError("nvidia", stage)
        request_payload = dict(payload)
        options = reasoning or NvidiaReasoningOptions()
        budget = options.resolved_budget(request_payload.get("max_tokens"))
        if options.enabled:
            # ``extra_body`` is an OpenAI SDK convenience. This requests API
            # directly, so send the documented extra-body fields at top level.
            request_payload["chat_template_kwargs"] = {"enable_thinking": True}
            request_payload["reasoning_budget"] = budget
        try:
            response = requests.post(
                self.base_url,
                headers=self.headers(),
                json=request_payload,
                timeout=self.timeout_seconds,
            )
        except requests.RequestException as error:
            raise ProviderUnavailableError(
                "nvidia",
                stage,
                transport_error_category=_transport_error_category(error),
            ) from None
        latency_provider_response("nvidia", request_payload.get("model"), response.status_code)
        if response.status_code != 200:
            raise_normalized_provider_error("nvidia", stage, response)
        try:
            payload = response.json()
            choice = (payload.get("choices") or [])[0]
            message = choice.get("message") or {}
            content = message.get("content")
            # NVIDIA can return private reasoning separately. Deliberately
            # inspect only its presence and immediately discard its value:
            # routes, logs, diagnostics, and persistence receive final content
            # only.
            reasoning_present = "reasoning_content" in message
        except (AttributeError, IndexError, TypeError, ValueError):
            raise ProviderResponseFormatError("nvidia", stage, response.status_code) from None
        if isinstance(content, str):
            final_text = content
        elif isinstance(content, list):
            final_text = "".join(
                part.get("text", "")
                for part in content
                if isinstance(part, dict) and part.get("type") in {"text", "output_text"}
            )
        else:
            raise ProviderResponseFormatError("nvidia", stage, response.status_code)
        return normalized_text_result(
            "nvidia", str(request_payload.get("model") or ""), final_text, stage,
            finish_reason=choice.get("finish_reason"),
            usage=payload.get("usage"),
            reasoning_present=reasoning_present,
        )
