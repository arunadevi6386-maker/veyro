"""Typed, allowlisted public and administrative runtime settings."""

from __future__ import annotations

from datetime import datetime, timezone
import threading
import time

import database as database_module

from services.admin_repository import (
    ADMIN_SETTING_DEFINITIONS,
    get_all_settings,
    update_setting as repository_update_setting,
)


_CACHE_SECONDS = 5
_cache_lock = threading.Lock()
_cached_at = 0.0
_cached_settings = None
_cached_database = None


def _load_settings(force=False):
    global _cached_at, _cached_database, _cached_settings
    now = time.monotonic()
    active_database = str(database_module.DATABASE)
    with _cache_lock:
        if (
            not force
            and _cached_settings is not None
            and _cached_database == active_database
            and now - _cached_at < _CACHE_SECONDS
        ):
            return _cached_settings
        rows = get_all_settings()
        _cached_settings = {
            key: row["value"]
            for key, row in rows.items()
        }
        for key, definition in ADMIN_SETTING_DEFINITIONS.items():
            _cached_settings.setdefault(key, definition["default"])
        _cached_database = active_database
        _cached_at = now
        return _cached_settings


def get_setting(key):
    definition = ADMIN_SETTING_DEFINITIONS.get(key)
    if not definition:
        raise KeyError(key)
    return _load_settings().get(key, definition["default"])


def settings_for_admin():
    rows = get_all_settings()
    return [rows[key] for key in sorted(rows)]


def validate_setting_value(key, value):
    definition = ADMIN_SETTING_DEFINITIONS.get(key)
    if not definition:
        raise ValueError("Unknown setting.")
    value_type = definition["type"]
    if value_type == "bool":
        if not isinstance(value, bool):
            raise ValueError("This setting requires true or false.")
        return value
    if value_type == "int":
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("This setting requires a whole number.")
        if key == "analytics_retention_days" and not 7 <= value <= 365:
            raise ValueError("Analytics retention must be between 7 and 365 days.")
        return value
    if value_type == "string":
        if not isinstance(value, str):
            raise ValueError("This setting requires text.")
        cleaned = value.strip()
        if key == "announcement_text" and len(cleaned) > 240:
            raise ValueError("Announcement text may contain up to 240 characters.")
        return cleaned
    if value_type == "datetime":
        if value in (None, ""):
            return None
        if not isinstance(value, str) or len(value) > 40:
            raise ValueError("Use a valid ISO-8601 date and time.")
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError("Use a valid ISO-8601 date and time.") from error
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).isoformat()
    raise ValueError("Unsupported setting type.")


def update_setting(key, value, actor_user_id):
    normalized = validate_setting_value(key, value)
    repository_update_setting(key, normalized, actor_user_id)
    _load_settings(force=True)
    return normalized


def public_runtime_settings():
    values = _load_settings()
    enabled = bool(values.get("announcement_enabled"))
    text = str(values.get("announcement_text") or "").strip()
    expires_at = values.get("announcement_expires_at")
    if enabled and expires_at:
        try:
            expiry = datetime.fromisoformat(str(expires_at).replace("Z", "+00:00"))
            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=timezone.utc)
            if expiry <= datetime.now(timezone.utc):
                enabled = False
        except ValueError:
            enabled = False
    return {
        "announcement_enabled": enabled and bool(text),
        "announcement_text": text if enabled else "",
        "announcement_expires_at": expires_at if enabled else None,
    }
