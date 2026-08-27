"""Safe, server-owned contract for future subscription allowance denials.

This module deliberately does not meter or enforce usage. A feature path may
use it only after its own authoritative entitlement meter has determined that
the signed-in account's allowance is exhausted.
"""

from datetime import datetime, timezone

from services.subscription_catalog import (
    PLAN_CODES,
    SUBSCRIPTION_FEATURES,
    get_feature_limit,
    is_numeric_limit,
)


SUBSCRIPTION_LIMIT_REACHED_CODE = "subscription_limit_reached"
_ALLOWED_UNITS = {"hour", "generation"}
_ALLOWED_PERIODS = {"day", "week"}


def _normalise_reset_at(reset_at):
    if reset_at is None:
        return None
    if isinstance(reset_at, datetime):
        value = reset_at
    elif isinstance(reset_at, str):
        try:
            value = datetime.fromisoformat(reset_at.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError("reset_at must be an ISO-8601 timestamp") from error
    else:
        raise ValueError("reset_at must be an ISO-8601 timestamp")
    if value.tzinfo is None:
        raise ValueError("reset_at must include a timezone")
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _normalise_numeric_limit(limit):
    if not isinstance(limit, dict):
        raise ValueError("subscription limit metadata must be an object")
    value = limit.get("value")
    unit = limit.get("unit")
    period = limit.get("period")
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError("subscription limit value must be a positive integer")
    if unit not in _ALLOWED_UNITS or period not in _ALLOWED_PERIODS:
        raise ValueError("unsupported subscription limit metadata")
    result = {"value": value, "unit": unit, "period": period}
    if limit.get("fair_use_ceiling") is True:
        result["fair_use_ceiling"] = True
    return result


def build_subscription_limit_error(plan_code, feature, limit=None, reset_at=None):
    """Build the stable response body for an authoritative plan-limit hit.

    Calling this helper cannot establish that a limit was reached. Callers must
    first obtain that result from server-owned feature metering. When no limit
    is supplied, only an approved numeric catalog limit can be used.
    """
    if plan_code not in PLAN_CODES:
        raise ValueError("unsupported subscription plan")
    if feature not in SUBSCRIPTION_FEATURES:
        raise ValueError("unsupported subscription feature")

    catalog_limit = get_feature_limit(plan_code, feature)
    source_limit = catalog_limit if limit is None else limit
    normalised_limit = _normalise_numeric_limit(source_limit)

    # Existing approved numeric catalog entries must never be silently altered
    # by a caller. Descriptive allowances may only gain a number once a future
    # authoritative entitlement source explicitly supplies one.
    if is_numeric_limit(catalog_limit):
        expected = _normalise_numeric_limit(catalog_limit)
        if normalised_limit != expected:
            raise ValueError("limit does not match the approved plan catalog")
    elif limit is None:
        raise ValueError("feature has no authoritative numeric limit")

    error = {
        "code": SUBSCRIPTION_LIMIT_REACHED_CODE,
        "feature": feature,
        "plan": plan_code,
        "limit": normalised_limit,
        "message": "This subscription allowance has been reached.",
    }
    normalised_reset_at = _normalise_reset_at(reset_at)
    if normalised_reset_at is not None:
        error["reset_at"] = normalised_reset_at
    return {"error": error}
