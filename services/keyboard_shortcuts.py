"""Declarative keyboard-shortcut preferences and API for Veyro."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request, session

from database import DATABASE_BACKEND, connect_db


SHORTCUT_REGISTRY = (
    {
        "id": "command_menu", "name": "Command Menu",
        "description": "Search Veyro commands, chats, tools, and automation shortcuts.",
        "default_binding": "mod+k", "scope": "Global", "platforms": ["windows", "macos"],
        "group": "Quick Actions", "availability": "available", "handler": "open_command_menu",
    },
    {
        "id": "new_chat", "name": "New Chat",
        "description": "Open a fresh Veyro conversation.",
        "default_binding": "mod+alt+n", "scope": "Chat", "platforms": ["windows", "macos"],
        "group": "Quick Actions", "availability": "available", "handler": "new_chat",
    },
    {
        "id": "voice_mode", "name": "Voice Mode",
        "description": "Open Veyro Voice Mode without interrupting active playback.",
        "default_binding": "mod+alt+v", "scope": "Chat", "platforms": ["windows", "macos"],
        "group": "Quick Actions", "availability": "available", "handler": "voice_mode",
    },
    {
        "id": "recent_chats", "name": "Recent Chats",
        "description": "Open conversation history.",
        "default_binding": "mod+alt+h", "scope": "Chat", "platforms": ["windows", "macos"],
        "group": "Navigation", "availability": "available", "handler": "recent_chats",
    },
    {
        "id": "automation_shortcuts", "name": "Veyro Shortcuts",
        "description": "Open the automation library with 72 workflow templates.",
        "default_binding": "mod+alt+s", "scope": "Global", "platforms": ["windows", "macos"],
        "group": "Navigation", "availability": "available", "handler": "automation_shortcuts",
    },
    {
        "id": "settings", "name": "Settings",
        "description": "Open Veyro Settings.",
        "default_binding": "mod+comma", "scope": "Chat", "platforms": ["windows", "macos"],
        "group": "Navigation", "availability": "available", "handler": "settings",
    },
    {
        "id": "shortcut_guide", "name": "Keyboard Shortcuts Guide",
        "description": "Open the Keyboard Shortcuts section in Settings.",
        "default_binding": "mod+slash", "scope": "Chat", "platforms": ["windows", "macos"],
        "group": "Help", "availability": "available", "handler": "shortcut_guide",
    },
    {
        "id": "close_active", "name": "Close Active Menu or Dialog",
        "description": "Close the currently active supported Veyro menu or dialog.",
        "default_binding": "escape", "scope": "Supported dialogs", "platforms": ["windows", "macos"],
        "group": "Navigation", "availability": "available", "handler": "close_active",
        "customizable": False,
    },
)

REGISTRY_BY_ID = {item["id"]: item for item in SHORTCUT_REGISTRY}

# A deliberately curated set.  Browser-reserved combinations such as Mod+L,
# Mod+T, Mod+W, Mod+R, Mod+S, Mod+P, Mod+O, and developer-tools bindings are
# absent and therefore rejected server-side.
BINDING_OPTIONS = (
    "mod+k", "mod+shift+k", "mod+alt+k",
    "mod+alt+n", "mod+alt+v", "mod+alt+m", "mod+alt+h", "mod+shift+h",
    "mod+alt+s", "mod+shift+s", "mod+comma", "mod+period",
    "mod+slash", "mod+shift+slash",
)


class KeyboardShortcutPreferenceError(ValueError):
    def __init__(self, message, code="invalid_keyboard_shortcut"):
        super().__init__(message)
        self.message = message
        self.code = code


def initialize_keyboard_shortcut_schema():
    conn = connect_db()
    try:
        cursor = conn.cursor()
        if DATABASE_BACKEND == "postgresql":
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS keyboard_shortcut_preferences (
                    user_id BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
                    enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0,1)),
                    bindings_json TEXT NOT NULL DEFAULT '{}',
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
        else:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS keyboard_shortcut_preferences (
                    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
                    enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0,1)),
                    bindings_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
        conn.commit()
    finally:
        conn.close()


def default_bindings():
    return {item["id"]: item["default_binding"] for item in SHORTCUT_REGISTRY}


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ensure_row(conn, user_id):
    now = _now()
    conn.execute(
        "INSERT OR IGNORE INTO keyboard_shortcut_preferences "
        "(user_id, enabled, bindings_json, created_at, updated_at) VALUES (?, 1, '{}', ?, ?)",
        (int(user_id), now, now),
    )
    conn.commit()


def _decode_bindings(raw):
    try:
        value = json.loads(raw or "{}")
    except (TypeError, ValueError):
        return {}
    if not isinstance(value, dict):
        return {}
    return {
        action_id: binding
        for action_id, binding in value.items()
        if action_id in REGISTRY_BY_ID and binding in BINDING_OPTIONS
    }


def get_keyboard_shortcut_preferences(user_id):
    if user_id is None:
        raise ValueError("user_id is required")
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    try:
        _ensure_row(conn, user_id)
        row = conn.execute(
            "SELECT enabled, bindings_json FROM keyboard_shortcut_preferences WHERE user_id = ?",
            (int(user_id),),
        ).fetchone()
        overrides = _decode_bindings(row["bindings_json"] if row else "{}")
        return {
            "enabled": bool(row["enabled"]) if row else True,
            "bindings": {**default_bindings(), **overrides},
        }
    finally:
        conn.close()


def _validate_bindings(bindings):
    if not isinstance(bindings, dict) or not bindings:
        raise KeyboardShortcutPreferenceError("Provide at least one shortcut assignment.")
    unknown = set(bindings) - set(REGISTRY_BY_ID)
    if unknown:
        raise KeyboardShortcutPreferenceError("That keyboard action is not supported.")
    for binding in bindings.values():
        if not isinstance(binding, str) or binding not in BINDING_OPTIONS:
            raise KeyboardShortcutPreferenceError(
                "Choose one of Veyro's conflict-checked key combinations.",
                "unsafe_or_invalid_binding",
            )


def update_keyboard_shortcut_preferences(user_id, payload):
    if not isinstance(payload, dict) or not payload:
        raise KeyboardShortcutPreferenceError("Provide a keyboard shortcut setting.")
    if set(payload) - {"enabled", "bindings", "restore_defaults"}:
        raise KeyboardShortcutPreferenceError("Unsupported keyboard shortcut setting.")
    current = get_keyboard_shortcut_preferences(user_id)
    enabled = current["enabled"]
    merged = dict(current["bindings"])
    if "enabled" in payload:
        if type(payload["enabled"]) is not bool:
            raise KeyboardShortcutPreferenceError("Keyboard Shortcuts must be on or off.")
        enabled = payload["enabled"]
    if payload.get("restore_defaults") is True:
        merged = default_bindings()
    elif "restore_defaults" in payload and payload["restore_defaults"] is not False:
        raise KeyboardShortcutPreferenceError("Restore defaults must be true or false.")
    if "bindings" in payload:
        _validate_bindings(payload["bindings"])
        merged.update(payload["bindings"])
    duplicates = {}
    for action_id, binding in merged.items():
        if binding in duplicates:
            other = REGISTRY_BY_ID[duplicates[binding]]["name"]
            raise KeyboardShortcutPreferenceError(
                f"That combination is already assigned to {other}.",
                "binding_conflict",
            )
        duplicates[binding] = action_id
    overrides = {
        action_id: binding
        for action_id, binding in merged.items()
        if binding != REGISTRY_BY_ID[action_id]["default_binding"]
    }
    conn = connect_db()
    try:
        _ensure_row(conn, user_id)
        conn.execute(
            "UPDATE keyboard_shortcut_preferences "
            "SET enabled = ?, bindings_json = ?, updated_at = ? WHERE user_id = ?",
            (1 if enabled else 0, json.dumps(overrides, separators=(",", ":")), _now(), int(user_id)),
        )
        conn.commit()
    finally:
        conn.close()
    return get_keyboard_shortcut_preferences(user_id)


def keyboard_shortcut_payload(user_id):
    preferences = get_keyboard_shortcut_preferences(user_id)
    return {
        "preferences": preferences,
        "registry": [dict(item) for item in SHORTCUT_REGISTRY],
        "binding_options": list(BINDING_OPTIONS),
    }


keyboard_shortcuts_blueprint = Blueprint("keyboard_shortcuts", __name__)


@keyboard_shortcuts_blueprint.route("/api/keyboard-shortcuts", methods=["GET", "PATCH"])
def keyboard_shortcut_settings():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"error": "Unauthorized", "error_code": "unauthorized"}), 401
    if request.method == "GET":
        return jsonify(keyboard_shortcut_payload(user_id))
    try:
        preferences = update_keyboard_shortcut_preferences(user_id, request.get_json(silent=True))
    except KeyboardShortcutPreferenceError as error:
        status = 409 if error.code == "binding_conflict" else 400
        return jsonify({"error": error.message, "error_code": error.code}), status
    return jsonify({"preferences": preferences})
