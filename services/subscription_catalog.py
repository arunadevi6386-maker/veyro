"""Authoritative, payment-provider-neutral Veyro subscription catalog."""

from copy import deepcopy


SUBSCRIPTION_FEATURES = {
    "chat": "Chat",
    "voice": "Voice",
    "image_generation": "Image generation",
    "screen_guide": "Screen Guide",
}


def _numeric_limit(value, unit, period, *, fair_use=False, fair_use_ceiling=False):
    return {
        "kind": "numeric",
        "value": value,
        "unit": unit,
        "period": period,
        "fair_use": fair_use,
        "fair_use_ceiling": fair_use_ceiling,
        "enforceable": True,
    }


def _descriptive_limit(label, *, fair_use=True):
    return {
        "kind": "descriptive",
        "label": label,
        "fair_use": fair_use,
        "enforceable": False,
    }


# Keep all product-facing plans, prices, limits, and fair-use characteristics
# here.  Payment verification is account state and intentionally does not live
# in this catalog.
SUBSCRIPTION_PLANS = {
    "free": {
        "code": "free",
        "name": "Free",
        "tier_rank": 0,
        "price_monthly_inr": 0,
        "short_description": "Core Veyro access",
        "fair_use": True,
        "limits": {
            "chat": _numeric_limit(84, "hour", "week", fair_use=True),
            "voice": _numeric_limit(21, "hour", "week", fair_use=True),
            "image_generation": _numeric_limit(7, "generation", "week"),
            "screen_guide": _numeric_limit(7, "hour", "week", fair_use=True),
        },
    },
    "starter": {
        "code": "starter",
        "name": "Starter",
        "tier_rank": 1,
        "price_monthly_inr": 499,
        "short_description": "More room for regular use",
        "fair_use": True,
        "limits": {
            "chat": _descriptive_limit("Higher fair-use allowance"),
            "voice": _descriptive_limit("Higher than Free"),
            "image_generation": _descriptive_limit("Paid allowance"),
            "screen_guide": _descriptive_limit("Paid allowance"),
        },
    },
    "plus": {
        "code": "plus",
        "name": "Plus",
        "tier_rank": 2,
        "price_monthly_inr": 1499,
        "short_description": "Large allowances for frequent use",
        "fair_use": True,
        "limits": {
            "chat": _descriptive_limit("Large allowance"),
            "voice": _descriptive_limit("Large allowance"),
            "image_generation": _descriptive_limit("Large allowance"),
            "screen_guide": _descriptive_limit("Large allowance"),
        },
    },
    "pro": {
        "code": "pro",
        "name": "Pro",
        "tier_rank": 3,
        "price_monthly_inr": 2999,
        "short_description": "Highest current Veyro access with fair-use protection",
        "fair_use": True,
        "limits": {
            "chat": _numeric_limit(
                24, "hour", "day", fair_use=True, fair_use_ceiling=True
            ),
            "voice": _numeric_limit(12, "hour", "day", fair_use=True),
            "image_generation": _descriptive_limit("Highest paid allowance"),
            "screen_guide": _descriptive_limit("Highest paid allowance"),
        },
    },
}


PLAN_CODES = tuple(SUBSCRIPTION_PLANS)


def get_subscription_action_state(plan_code, limit_hit=False):
    """Return the one owner-approved top-bar action state for a plan.

    ``limit_hit`` remains part of the public helper signature for the
    entitlement layer, but a usage notice must not replace a subscriber's
    account-management action.
    """
    get_plan(plan_code)
    if plan_code == "free":
        return {"visible": True, "label": "Buy Subscription"}
    if plan_code in {"starter", "plus"}:
        return {"visible": True, "label": "Upgrade"}
    return {"visible": True, "label": "Manage Plan"}


def get_plan(plan_code):
    """Return an isolated catalog plan, rejecting unknown plan codes."""
    if not isinstance(plan_code, str) or plan_code not in SUBSCRIPTION_PLANS:
        raise ValueError("unsupported subscription plan")
    return deepcopy(SUBSCRIPTION_PLANS[plan_code])


def get_all_plans():
    """Return plans in the owner-approved tier order."""
    return [get_plan(plan_code) for plan_code in PLAN_CODES]


def get_subscription_features():
    return [
        {"code": code, "name": name}
        for code, name in SUBSCRIPTION_FEATURES.items()
    ]


def get_plan_limits(plan_code):
    return get_plan(plan_code)["limits"]


def get_feature_limit(plan_code, feature):
    if feature not in SUBSCRIPTION_FEATURES:
        raise ValueError("unsupported subscription feature")
    return get_plan_limits(plan_code)[feature]


def is_numeric_limit(limit):
    return isinstance(limit, dict) and limit.get("kind") == "numeric"
