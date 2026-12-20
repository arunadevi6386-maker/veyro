"""One-time, authenticated welcome state for the Veyro home screen."""

import re


PENDING_WELCOME_KEY = "veyro_pending_welcome"
WELCOME_KINDS = frozenset({"first", "returning"})
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")


def queue_welcome(session_data, user_id, kind):
    """Queue a welcome for one authenticated user and one home-page render."""
    if kind not in WELCOME_KINDS:
        raise ValueError("Unsupported welcome kind.")
    session_data[PENDING_WELCOME_KEY] = {
        "user_id": str(user_id),
        "kind": kind,
    }


def _display_name(account_profile):
    raw_name = (account_profile or {}).get("display_name")
    if not isinstance(raw_name, str):
        return ""
    normalized = " ".join(_CONTROL_CHARACTERS.sub(" ", raw_name).split())[:80]
    if normalized.casefold() == "veyro user":
        return ""
    return normalized


def consume_welcome(session_data, user_id, account_profile):
    """Consume a valid welcome without allowing it to cross account boundaries."""
    pending = session_data.pop(PENDING_WELCOME_KEY, None)
    if not isinstance(pending, dict):
        return None
    if pending.get("kind") not in WELCOME_KINDS:
        return None
    if pending.get("user_id") != str(user_id):
        return None
    return {
        "kind": pending["kind"],
        "display_name": _display_name(account_profile),
    }
