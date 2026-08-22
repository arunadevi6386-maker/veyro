"""Bounded, permission-checked CSV serialization helpers for admin routes."""

from __future__ import annotations

import csv
import io

from flask import make_response

from database import connect_db
from services.admin_analytics import ai_usage_metrics
from services.admin_repository import query_audit_events, query_feedback, query_reports, query_users


MAX_EXPORT_ROWS = 5000


def csv_cell(value):
    if value is None:
        return ""
    text = str(value).replace("\x00", "")[:2000]
    if text.startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


def csv_response(filename, columns, rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(columns)
    for row in rows[:MAX_EXPORT_ROWS]:
        writer.writerow([csv_cell(row.get(column)) for column in columns])
    response = make_response(stream.getvalue())
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def export_users(filters):
    rows = []
    export_filters = dict(filters)
    export_filters["page_size"] = 100
    for page in range(1, 51):
        export_filters["page"] = page
        batch, total, _page, _page_size = query_users(export_filters)
        rows.extend(batch)
        if len(rows) >= total or len(rows) >= MAX_EXPORT_ROWS:
            break
    columns = [
        "id", "username", "email", "effective_role", "status",
        "account_type", "created_at", "last_login_at", "terms_version",
        "terms_accepted_at",
    ]
    return csv_response("veyro-users.csv", columns, rows)


def export_ai_usage(period):
    rows = ai_usage_metrics(period)["groups"]
    columns = [
        "provider", "model_id", "stage", "requests", "successes",
        "fallbacks", "rate_limits", "failures", "average_latency_ms",
    ]
    return csv_response("veyro-ai-usage.csv", columns, rows)


def export_consent():
    conn = connect_db()
    conn.row_factory = __import__("sqlite3").Row
    try:
        rows = [dict(row) for row in conn.execute(
            """
            SELECT id, username, email, terms_version, terms_accepted_at,
                   CASE WHEN google_sub IS NULL OR TRIM(google_sub) = ''
                        THEN 'local' ELSE 'google' END AS registration_source,
                   status
            FROM users ORDER BY id DESC LIMIT ?
            """,
            (MAX_EXPORT_ROWS,),
        ).fetchall()]
    finally:
        conn.close()
    return csv_response(
        "veyro-consent.csv",
        ["id", "username", "email", "terms_version", "terms_accepted_at", "registration_source", "status"],
        rows,
    )


def export_audit(filters):
    rows = []
    query = dict(filters)
    query["page_size"] = 100
    for page in range(1, 51):
        query["page"] = page
        batch, total, _page, _size = query_audit_events(query)
        for item in batch:
            item["metadata"] = __import__("json").dumps(item.get("metadata", {}), separators=(",", ":"))
        rows.extend(batch)
        if len(rows) >= total or len(rows) >= MAX_EXPORT_ROWS:
            break
    return csv_response(
        "veyro-audit.csv",
        ["id", "actor_user_id", "actor_username", "action", "target_type", "target_id", "result", "request_id", "metadata", "created_at"],
        rows,
    )


def export_feedback_and_reports(kind, filters):
    if kind == "feedback":
        rows = []
        query = dict(filters)
        query["page_size"] = 100
        for page in range(1, 51):
            query["page"] = page
            result = query_feedback(query)
            rows.extend(result["items"])
            if len(rows) >= result["total"] or len(rows) >= MAX_EXPORT_ROWS:
                break
        return csv_response(
            "veyro-feedback.csv",
            ["id", "user_id", "conversation_id", "assistant_message_id", "rating", "created_at", "updated_at"],
            rows,
        )
    rows = []
    query = dict(filters)
    query["page_size"] = 100
    for page in range(1, 51):
        query["page"] = page
        batch, total, _page, _size = query_reports(query)
        rows.extend(batch)
        if len(rows) >= total or len(rows) >= MAX_EXPORT_ROWS:
            break
    return csv_response(
        "veyro-reports.csv",
        ["id", "reporter_user_id", "conversation_id", "assistant_message_id", "category", "status", "created_at", "updated_at"],
        rows,
    )
