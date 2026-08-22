"""Central request identity, RBAC, CSRF, and session invalidation controls."""

from __future__ import annotations

from functools import wraps
import hmac
import secrets
import time
import uuid

from flask import g, jsonify, redirect, request, session
from werkzeug.security import check_password_hash

from services.admin_repository import (
    get_primary_role,
    get_user_permissions,
    get_user_security_state,
    record_auth_event,
    user_has_permission,
)
from services.admin_settings import get_setting


RECENT_AUTH_SECONDS = 10 * 60
_PUBLIC_MAINTENANCE_PATHS = {
    "/health",
    "/login",
    "/logout",
    "/privacy",
    "/terms",
    "/acceptable-use",
    "/auth/google",
    "/auth/google/callback",
    "/auth/google/consent",
}


def api_payload(ok, data=None, error=None, pagination=None, status=200):
    payload = {
        "ok": bool(ok),
        "data": data if ok else None,
        "error": None if ok else (error or "Request failed."),
        "request_id": getattr(g, "request_id", None),
    }
    if pagination is not None:
        payload["pagination"] = pagination
    return jsonify(payload), status


def api_ok(data=None, pagination=None, status=200):
    return api_payload(True, data=data, pagination=pagination, status=status)


def api_error(message, status=400):
    return api_payload(False, error=str(message)[:240], status=status)


def ensure_csrf_token():
    token = session.get("admin_csrf_token")
    if not isinstance(token, str) or len(token) < 32:
        token = secrets.token_urlsafe(32)
        session["admin_csrf_token"] = token
    return token


def validate_admin_csrf():
    expected = session.get("admin_csrf_token")
    supplied = request.headers.get("X-CSRF-Token", "")
    return bool(
        isinstance(expected, str)
        and isinstance(supplied, str)
        and expected
        and supplied
        and hmac.compare_digest(expected, supplied)
    )


def establish_secure_session(user, conversation_id):
    session.clear()
    session["user_id"] = user["id"]
    session["role"] = user.get("role", "user")
    session["conversation_id"] = conversation_id
    session["session_version"] = int(user.get("session_version") or 1)
    session["authenticated_at"] = int(time.time())
    session["reauthenticated_at"] = int(time.time())
    ensure_csrf_token()


def is_recently_authenticated():
    try:
        timestamp = int(session.get("reauthenticated_at") or 0)
    except (TypeError, ValueError):
        return False
    return 0 <= int(time.time()) - timestamp <= RECENT_AUTH_SECONDS


def require_recent_authentication(data):
    if is_recently_authenticated():
        return None
    state = get_user_security_state(session.get("user_id"))
    if not state:
        return api_error("Authentication required.", 401)
    if state.get("google_sub"):
        return api_error("Sign in with Google again before this sensitive action.", 401)
    password = data.get("reauth_password") if isinstance(data, dict) else None
    if not isinstance(password, str) or not check_password_hash(state["password"], password):
        record_auth_event(
            state["id"],
            "admin_reauthentication",
            "failure",
            getattr(g, "request_id", None),
            "invalid_password",
        )
        return api_error("Recent password confirmation is required.", 401)
    session["reauthenticated_at"] = int(time.time())
    record_auth_event(
        state["id"],
        "admin_reauthentication",
        "success",
        getattr(g, "request_id", None),
    )
    return None


def permission_required(permission, *, csrf=False):
    """Deny by default and authorize against the database on every request."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user_id = session.get("user_id")
            if not user_id:
                return api_error("Unauthorized", 401)
            if not user_has_permission(user_id, permission):
                return api_error("Forbidden", 403)
            if csrf and not validate_admin_csrf():
                return api_error("Invalid or missing CSRF token.", 403)
            g.admin_actor_id = int(user_id)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def admin_page_allowed(user_id):
    return bool(user_id and user_has_permission(user_id, "dashboard.view"))


def current_admin_identity():
    user_id = session.get("user_id")
    if not user_id:
        return None
    state = get_user_security_state(user_id)
    if not state:
        return None
    return {
        "id": state["id"],
        "username": state["username"],
        "email": state["email"],
        "role": get_primary_role(user_id) or state.get("role") or "user",
        "permissions": get_user_permissions(user_id),
    }


def _wants_json():
    return (
        request.path.startswith("/admin/api/")
        or request.method != "GET"
        or request.accept_mimetypes.best == "application/json"
    )


def install_request_security(app):
    @app.before_request
    def veyro_request_security():
        supplied = request.headers.get("X-Request-ID", "")
        g.request_id = (
            supplied
            if isinstance(supplied, str)
            and 1 <= len(supplied) <= 80
            and supplied.replace("-", "").replace("_", "").isalnum()
            else uuid.uuid4().hex
        )

        user_id = session.get("user_id")
        if user_id:
            state = get_user_security_state(user_id)
            if not state or state.get("status") != "active":
                category = "missing" if not state else state.get("status")
                session.clear()
                if request.path in _PUBLIC_MAINTENANCE_PATHS or request.path.startswith("/static/"):
                    return None
                if _wants_json():
                    return api_error("Your session is no longer active.", 401)
                return redirect("/login")

            database_version = int(state.get("session_version") or 1)
            session_version = session.get("session_version")
            if session_version is None:
                # Compatibility for sessions created before session-version
                # support. Every newly established session records a version.
                session["session_version"] = database_version
            elif int(session_version) != database_version:
                session.clear()
                if _wants_json():
                    return api_error("Your session was revoked. Sign in again.", 401)
                return redirect("/login")

        if not get_setting("maintenance_mode"):
            return None
        if request.path.startswith("/static/") or request.path in _PUBLIC_MAINTENANCE_PATHS:
            return None
        if user_id and user_has_permission(user_id, "dashboard.view"):
            return None
        if _wants_json():
            return api_error("Veyro is temporarily in maintenance mode.", 503)
        return (
            "Veyro is temporarily in maintenance mode. Please try again later.",
            503,
            {"Retry-After": "300"},
        )

    @app.after_request
    def veyro_request_id_header(response):
        request_id = getattr(g, "request_id", None)
        if request_id:
            response.headers["X-Request-ID"] = request_id
        return response
