"""Versioned Veyro administration Blueprint.

Routes are intentionally thin: authorization lives in admin_security, data
access in admin_repository, analytics in admin_analytics, and CSV serialization
in admin_exports.
"""

from __future__ import annotations

from flask import Blueprint, g, jsonify, redirect, render_template, request, session

from services.admin_analytics import (
    ai_usage_metrics,
    attachment_metrics,
    legal_metrics,
    overview_metrics,
    parse_period,
    system_health,
)
from services.admin_exports import (
    csv_response,
    export_ai_usage,
    export_audit,
    export_consent,
    export_feedback_and_reports,
    export_users,
)
from services.admin_repository import (
    ADMIN_ROLES,
    USER_STATUSES,
    add_admin_user_note,
    append_audit_event,
    assign_primary_role,
    count_active_superadmins,
    create_content_report,
    get_admin_user_detail,
    get_report_content,
    hard_delete_user,
    list_roles_with_permissions,
    query_audit_events,
    query_feedback,
    query_reports,
    query_users,
    reset_user_rate_limits,
    revoke_user_sessions,
    set_user_status,
    update_report,
    user_has_permission,
)
from services.admin_security import (
    admin_page_allowed,
    api_error,
    api_ok,
    current_admin_identity,
    ensure_csrf_token,
    permission_required,
    require_recent_authentication,
)
from services.admin_settings import get_setting, settings_for_admin, update_setting
from services.model_readiness import (
    registered_model_statuses,
    run_model_smoke_test,
    set_user_routing,
)
from services.rate_limit import enforce_limit


admin = Blueprint("admin", __name__)
API_PREFIX = "/admin/api/v1"


def _data():
    payload = request.get_json(silent=True)
    return payload if isinstance(payload, dict) else {}


def _positive_int(value, name="ID"):
    try:
        result = int(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Invalid {name}.") from error
    if result <= 0:
        raise ValueError(f"Invalid {name}.")
    return result


def _pagination(total, page, page_size):
    return {
        "total": int(total),
        "page": int(page),
        "page_size": int(page_size),
        "pages": max(1, (int(total) + int(page_size) - 1) // int(page_size)),
    }


def _audit(action, target_type, target_id, result="success", metadata=None):
    append_audit_event(
        session.get("user_id"),
        action,
        target_type,
        target_id,
        result,
        getattr(g, "request_id", "unknown"),
        metadata,
    )


def _target_is_last_active_superadmin(target):
    return bool(
        target
        and target.get("status") == "active"
        and target.get("effective_role") == "superadmin"
        and count_active_superadmins() <= 1
    )


def _target_guard(target_id, *, prevent_self=True, removing_access=False):
    target = get_admin_user_detail(target_id)
    if not target:
        return None, api_error("User not found.", 404)
    if prevent_self and int(target_id) == int(session.get("user_id")):
        return None, api_error("You cannot perform this action on your own account.", 400)
    if removing_access and _target_is_last_active_superadmin(target):
        return None, api_error("The last active superadmin must remain active.", 400)
    return target, None


def _user_filters():
    return {
        "q": request.args.get("q", ""),
        "role": request.args.get("role", ""),
        "status": request.args.get("status", ""),
        "account_type": request.args.get("account_type", ""),
        "consent": request.args.get("consent", ""),
        "date_from": request.args.get("date_from", ""),
        "date_to": request.args.get("date_to", ""),
        "last_login_from": request.args.get("last_login_from", ""),
        "last_login_to": request.args.get("last_login_to", ""),
        "sort": request.args.get("sort", "created_at"),
        "direction": request.args.get("direction", "desc"),
        "page": request.args.get("page", 1),
        "page_size": request.args.get("page_size", 25),
    }


@admin.route("/admin")
def admin_dashboard():
    user_id = session.get("user_id")
    if not user_id:
        return redirect("/login")
    if not admin_page_allowed(user_id):
        return redirect("/")
    return render_template("admin.html")


@admin.route(f"{API_PREFIX}/session")
@permission_required("dashboard.view")
def admin_session():
    identity = current_admin_identity()
    identity["csrf_token"] = ensure_csrf_token()
    return api_ok(identity)


@admin.route(f"{API_PREFIX}/overview")
@permission_required("dashboard.view")
def overview():
    return api_ok(overview_metrics(request.args.get("period")))


@admin.route("/admin/stats")
@permission_required("dashboard.view")
def legacy_stats():
    cards = overview_metrics("7d")["cards"]
    return jsonify({
        "total_users": cards["total_users"],
        "total_chats": cards["conversations"],
        "total_requests": cards["user_messages"] + cards["assistant_messages"],
        "online_users": cards["active_users"]["dau"],
    })


@admin.route(f"{API_PREFIX}/users")
@permission_required("users.view")
def users_index():
    try:
        rows, total, page, page_size = query_users(_user_filters())
    except (TypeError, ValueError):
        return api_error("Invalid pagination or filter value.", 400)
    return api_ok(rows, _pagination(total, page, page_size))


@admin.route("/admin/users")
@permission_required("users.view")
def legacy_users():
    rows, _total, _page, _page_size = query_users({"page": 1, "page_size": 100})
    return jsonify([
        {
            "id": row["id"],
            "username": row["username"],
            "email": row["email"],
            "role": row["effective_role"],
            "status": row["status"],
        }
        for row in rows
    ])


@admin.route(f"{API_PREFIX}/users/<int:user_id>")
@permission_required("users.view")
def user_detail(user_id):
    detail = get_admin_user_detail(user_id)
    if not detail:
        return api_error("User not found.", 404)
    return api_ok(detail)


@admin.route(f"{API_PREFIX}/users/<int:user_id>/status", methods=["PATCH"])
@permission_required("users.manage_status", csrf=True)
def user_status(user_id):
    data = _data()
    status = data.get("status")
    if status not in USER_STATUSES - {"deleted"}:
        return api_error("Invalid account status.", 400)
    target, error = _target_guard(
        user_id,
        prevent_self=status != "active",
        removing_access=status != "active",
    )
    if error:
        return error
    if not set_user_status(user_id, status):
        return api_error("User not found.", 404)
    _audit("user.status_changed", "user", user_id, metadata={"from": target["status"], "to": status})
    return api_ok({"id": user_id, "status": status})


@admin.route(f"{API_PREFIX}/users/<int:user_id>/sessions/revoke", methods=["POST"])
@permission_required("users.manage_status", csrf=True)
def user_revoke_sessions(user_id):
    _target, error = _target_guard(user_id, prevent_self=False)
    if error:
        return error
    if not revoke_user_sessions(user_id):
        return api_error("User not found.", 404)
    _audit("user.sessions_revoked", "user", user_id)
    return api_ok({"id": user_id, "revoked": True})


@admin.route(f"{API_PREFIX}/users/<int:user_id>/rate-limits/reset", methods=["POST"])
@permission_required("users.manage_status", csrf=True)
def user_reset_rate_limits(user_id):
    _target, error = _target_guard(user_id, prevent_self=False)
    if error:
        return error
    reset_user_rate_limits(user_id)
    _audit("user.rate_limits_reset", "user", user_id)
    return api_ok({"id": user_id, "reset": True})


@admin.route(f"{API_PREFIX}/users/<int:user_id>/notes", methods=["POST"])
@permission_required("users.manage_status", csrf=True)
def user_add_note(user_id):
    if not get_admin_user_detail(user_id):
        return api_error("User not found.", 404)
    try:
        note_id = add_admin_user_note(user_id, session["user_id"], _data().get("note"))
    except ValueError as error:
        return api_error(str(error), 400)
    _audit("user.note_added", "user", user_id, metadata={"note_id": note_id})
    return api_ok({"id": note_id}, status=201)


@admin.route(f"{API_PREFIX}/users/<int:user_id>/role", methods=["PATCH"])
@permission_required("roles.manage", csrf=True)
def user_role(user_id):
    data = _data()
    role = data.get("role")
    if role not in set(ADMIN_ROLES) | {"user"}:
        return api_error("Invalid role.", 400)
    recent_error = require_recent_authentication(data)
    if recent_error:
        return recent_error
    target, error = _target_guard(user_id, prevent_self=False, removing_access=role != "superadmin")
    if error:
        return error
    if int(user_id) == int(session["user_id"]) and role == "user":
        return api_error("You cannot remove your own administration access.", 400)
    previous = target["effective_role"]
    if not assign_primary_role(user_id, role, session["user_id"]):
        return api_error("User not found.", 404)
    _audit("user.role_changed", "user", user_id, metadata={"from": previous, "to": role})
    return api_ok({"id": user_id, "role": role})


@admin.route(f"{API_PREFIX}/users/<int:user_id>", methods=["DELETE"])
@permission_required("users.delete", csrf=True)
def user_soft_delete(user_id):
    target, error = _target_guard(user_id, prevent_self=True, removing_access=True)
    if error:
        return error
    set_user_status(user_id, "deleted")
    _audit("user.soft_deleted", "user", user_id, metadata={"previous_status": target["status"]})
    return api_ok({"id": user_id, "status": "deleted"})


@admin.route(f"{API_PREFIX}/users/<int:user_id>/permanent-delete", methods=["POST"])
@permission_required("users.delete", csrf=True)
def user_permanent_delete(user_id):
    data = _data()
    recent_error = require_recent_authentication(data)
    if recent_error:
        return recent_error
    target, error = _target_guard(user_id, prevent_self=True, removing_access=True)
    if error:
        return error
    expected = f"DELETE {target['email']}"
    if data.get("confirmation") != expected:
        return api_error(f"Type {expected} to confirm permanent deletion.", 400)
    _audit("user.permanent_delete", "user", user_id, metadata={"status": target["status"]})
    hard_delete_user(user_id)
    return api_ok({"id": user_id, "deleted": True})


@admin.route("/admin/delete_user", methods=["POST"])
@permission_required("users.delete", csrf=True)
def legacy_delete_user():
    try:
        user_id = _positive_int(_data().get("id"), "user ID")
    except ValueError as error:
        return jsonify({"success": False, "error": str(error)}), 400
    target, guard_error = _target_guard(user_id, prevent_self=True, removing_access=True)
    if guard_error:
        response, status = guard_error
        return jsonify({"success": False, "error": response.get_json()["error"]}), status
    set_user_status(user_id, "deleted")
    _audit("user.soft_deleted", "user", user_id, metadata={"legacy_endpoint": True})
    return jsonify({"success": True})


@admin.route(f"{API_PREFIX}/users/bulk", methods=["POST"])
@permission_required("users.manage_status", csrf=True)
def users_bulk():
    data = _data()
    raw_ids = data.get("user_ids")
    action = data.get("action")
    if not isinstance(raw_ids, list) or not 1 <= len(raw_ids) <= 100:
        return api_error("Select between 1 and 100 users.", 400)
    try:
        user_ids = list(dict.fromkeys(_positive_int(item, "user ID") for item in raw_ids))
    except ValueError as error:
        return api_error(str(error), 400)
    if action == "export":
        if not user_has_permission(session["user_id"], "users.export"):
            return api_error("Forbidden", 403)
        rows = [get_admin_user_detail(user_id) for user_id in user_ids]
        rows = [row for row in rows if row]
        _audit("users.bulk_exported", "user", "multiple", metadata={"count": len(rows)})
        return csv_response(
            "veyro-selected-users.csv",
            ["id", "username", "email", "effective_role", "status", "account_type", "created_at", "last_login_at"],
            rows,
        )
    status = {"suspend": "suspended", "unsuspend": "active"}.get(action)
    if not status:
        return api_error("Invalid bulk action.", 400)
    changed = []
    for user_id in user_ids:
        _target, guard_error = _target_guard(
            user_id,
            prevent_self=status != "active",
            removing_access=status != "active",
        )
        if guard_error:
            continue
        if set_user_status(user_id, status):
            changed.append(user_id)
    _audit("users.bulk_status_changed", "user", "multiple", metadata={"count": len(changed), "status": status})
    return api_ok({"updated_ids": changed, "status": status})


@admin.route(f"{API_PREFIX}/roles")
@permission_required("roles.view")
def roles_index():
    return api_ok(list_roles_with_permissions())


@admin.route(f"{API_PREFIX}/feedback")
@permission_required("feedback.view")
def feedback_index():
    try:
        result = query_feedback(request.args)
    except (TypeError, ValueError):
        return api_error("Invalid feedback filter.", 400)
    pagination = _pagination(result.pop("total"), result.pop("page"), result.pop("page_size"))
    return api_ok(result, pagination)


@admin.route(f"{API_PREFIX}/reports")
@permission_required("reports.view")
def reports_index():
    try:
        rows, total, page, page_size = query_reports(request.args)
    except (TypeError, ValueError):
        return api_error("Invalid report filter.", 400)
    return api_ok(rows, _pagination(total, page, page_size))


@admin.route(f"{API_PREFIX}/reports/<int:report_id>", methods=["PATCH"])
@permission_required("reports.manage", csrf=True)
def report_update(report_id):
    data = _data()
    try:
        updated = update_report(report_id, data.get("status"), data.get("resolution_note"), session["user_id"])
    except ValueError as error:
        return api_error(str(error), 400)
    if not updated:
        return api_error("Report not found.", 404)
    _audit("report.updated", "report", report_id, metadata={"status": data.get("status")})
    return api_ok({"id": report_id, "status": data.get("status")})


@admin.route(f"{API_PREFIX}/reports/<int:report_id>/content")
@permission_required("reports.view_content")
def report_private_content(report_id):
    content = get_report_content(report_id)
    if not content:
        _audit("report.content_accessed", "report", report_id, result="failure")
        return api_error("Report not found.", 404)
    _audit("report.content_accessed", "report", report_id)
    return api_ok(content)


@admin.route("/report_response", methods=["POST"])
def report_response():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"error": "Unauthorized"}), 401
    if not get_setting("reports_enabled"):
        return jsonify({"error": "Response reporting is temporarily unavailable."}), 503
    limited = enforce_limit("feedback_user", user_id)
    if limited:
        return limited
    data = _data()
    try:
        conversation_id = _positive_int(data.get("conversation_id"), "conversation ID")
        message_id = _positive_int(data.get("assistant_message_id"), "message ID")
        report_id = create_content_report(
            user_id,
            conversation_id,
            message_id,
            data.get("category"),
            data.get("note"),
        )
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    if report_id is None:
        return jsonify({"error": "Forbidden"}), 403
    return jsonify({"success": True, "report_id": report_id}), 201


@admin.route(f"{API_PREFIX}/ai-usage")
@permission_required("ai_metrics.view")
def ai_usage():
    return api_ok(ai_usage_metrics(request.args.get("period")))


@admin.route(f"{API_PREFIX}/ai-models")
@permission_required("ai_metrics.view")
def ai_models_index():
    """Sanitized readiness information for the approved experimental catalog."""
    return api_ok(registered_model_statuses())


@admin.route(f"{API_PREFIX}/ai-models/<model_key>/test", methods=["POST"])
@permission_required("settings.manage", csrf=True)
def ai_model_test(model_key):
    try:
        status = run_model_smoke_test(model_key, session["user_id"])
    except KeyError:
        return api_error("Model not found.", 404)
    _audit("ai_model.smoke_test", "ai_model", model_key, metadata={"health": status["health_state"]})
    return api_ok(status)


@admin.route(f"{API_PREFIX}/ai-models/<model_key>/user-routing", methods=["PATCH"])
@permission_required("settings.manage", csrf=True)
def ai_model_user_routing(model_key):
    data = _data()
    if set(data) != {"enabled"} or not isinstance(data.get("enabled"), bool):
        return api_error("Only an enabled true/false value is accepted.", 400)
    try:
        status = set_user_routing(model_key, data["enabled"], session["user_id"])
    except KeyError:
        return api_error("Model not found.", 404)
    except ValueError as error:
        return api_error(str(error), 409)
    _audit("ai_model.user_routing", "ai_model", model_key, metadata={"enabled": status["user_routing_enabled"]})
    return api_ok(status)


@admin.route(f"{API_PREFIX}/attachments")
@permission_required("attachments.view_metadata")
def attachments_index():
    return api_ok(attachment_metrics())


@admin.route(f"{API_PREFIX}/legal")
@permission_required("consent.view")
def legal_index():
    return api_ok(legal_metrics())


@admin.route(f"{API_PREFIX}/audit")
@permission_required("audit.view")
def audit_index():
    try:
        rows, total, page, page_size = query_audit_events(request.args)
    except (TypeError, ValueError):
        return api_error("Invalid audit filter.", 400)
    return api_ok(rows, _pagination(total, page, page_size))


@admin.route(f"{API_PREFIX}/health")
@permission_required("health.view")
def health_index():
    return api_ok(system_health())


@admin.route(f"{API_PREFIX}/settings")
@permission_required("settings.view")
def settings_index():
    return api_ok(settings_for_admin())


@admin.route(f"{API_PREFIX}/settings/<setting_key>", methods=["PATCH"])
@permission_required("settings.manage", csrf=True)
def setting_update(setting_key):
    data = _data()
    recent_error = require_recent_authentication(data)
    if recent_error:
        return recent_error
    try:
        value = update_setting(setting_key, data.get("value"), session["user_id"])
    except ValueError as error:
        return api_error(str(error), 400)
    _audit("setting.updated", "setting", setting_key, metadata={"value_type": type(value).__name__})
    return api_ok({"setting_key": setting_key, "value": value})


@admin.route(f"{API_PREFIX}/reauth", methods=["POST"])
@permission_required("dashboard.view", csrf=True)
def admin_reauth():
    limited = enforce_limit("admin_sensitive_user", session["user_id"])
    if limited:
        return limited
    session["reauthenticated_at"] = 0
    error = require_recent_authentication(_data())
    if error:
        return error
    return api_ok({"reauthenticated": True})


@admin.route(f"{API_PREFIX}/exports/users")
@permission_required("users.export")
def users_export():
    _audit("users.exported", "user", "filtered", metadata={"format": "csv"})
    return export_users(_user_filters())


@admin.route(f"{API_PREFIX}/users/<int:user_id>/export")
@permission_required("users.export")
def user_export(user_id):
    detail = get_admin_user_detail(user_id)
    if not detail:
        return api_error("User not found.", 404)
    _audit("user.exported", "user", user_id, metadata={"format": "csv"})
    return csv_response(
        f"veyro-user-{user_id}.csv",
        [
            "id", "username", "email", "effective_role", "status", "account_type",
            "created_at", "last_login_at", "terms_version", "terms_accepted_at",
            "conversation_count", "message_count", "attachment_count",
        ],
        [detail],
    )


@admin.route(f"{API_PREFIX}/exports/ai-usage")
@permission_required("ai_metrics.view")
def ai_usage_export():
    period = parse_period(request.args.get("period"))
    _audit("ai_usage.exported", "ai_usage", period, metadata={"format": "csv"})
    return export_ai_usage(period)


@admin.route(f"{API_PREFIX}/exports/consent")
@permission_required("consent.export")
def consent_export():
    _audit("consent.exported", "consent", "filtered", metadata={"format": "csv"})
    return export_consent()


@admin.route(f"{API_PREFIX}/exports/audit")
@permission_required("audit.export")
def audit_export():
    _audit("audit.exported", "audit", "filtered", metadata={"format": "csv"})
    return export_audit(request.args)


@admin.route(f"{API_PREFIX}/exports/<kind>")
@permission_required("reports.view")
def moderation_export(kind):
    if kind not in {"feedback", "reports"}:
        return api_error("Unknown export.", 404)
    if kind == "feedback" and not user_has_permission(session["user_id"], "feedback.view"):
        return api_error("Forbidden", 403)
    _audit(f"{kind}.exported", kind, "filtered", metadata={"format": "csv"})
    return export_feedback_and_reports(kind, request.args)
