"""Provider-neutral successful text-result contract.

Text adapters must return ``ProviderTextResult``.  Raw transport responses,
provider-specific objects, and private reasoning never leave the adapter.
The router is the only layer that applies shared final-text safety checks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from services.provider_errors import ProviderResponseFormatError


@dataclass(frozen=True)
class ProviderTextResult:
    provider: str
    model: str
    final_text: str
    finish_reason: str | None = None
    usage: Mapping[str, int] = field(default_factory=dict)
    reasoning_present: bool = False


def canonical_provider_text(value, provider, stage):
    """Return safe canonical text or raise a response-format failure.

    Deliberately accepts only strings.  Adapters must explicitly extract text
    from provider-specific lists, candidates, or content parts before calling
    this helper; arbitrary objects are never stringified.
    """
    if not isinstance(value, str):
        raise ProviderResponseFormatError(provider, stage)
    text = value.strip()
    if not text:
        raise ProviderResponseFormatError(provider, stage)
    return text


def normalized_text_result(
    provider,
    model,
    final_text,
    stage,
    *,
    finish_reason=None,
    usage=None,
    reasoning_present=False,
):
    """Create the only success type accepted by text routing."""
    if not isinstance(provider, str) or not provider or not isinstance(model, str) or not model:
        raise ProviderResponseFormatError(provider or "configured", stage)
    safe_usage = usage if isinstance(usage, Mapping) else {}
    return ProviderTextResult(
        provider=provider,
        model=model,
        final_text=canonical_provider_text(final_text, provider, stage),
        finish_reason=finish_reason if isinstance(finish_reason, str) else None,
        usage={key: value for key, value in safe_usage.items() if isinstance(key, str) and isinstance(value, int)},
        reasoning_present=bool(reasoning_present),
    )
