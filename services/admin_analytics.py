"""Database-backed analytics and safe operational health summaries."""

from __future__ import annotations

import math
import os
import time

import database as database_module
from database import CURRENT_TERMS_VERSION, connect_db
from services.admin_repository import get_schema_version
from services.admin_settings import get_setting
from services.ai import get_active_ai_config


PROCESS_STARTED_AT = time.time()
PERIOD_DAYS = {"24h": 1, "7d": 7, "30d": 30, "90d": 90}


def parse_period(value):
    normalized = str(value or "7d").lower()
    return normalized if normalized in PERIOD_DAYS else "7d"


def _interval(days):
    return f"-{int(days)} days"


def _percent_change(current, previous):
    if previous == 0:
        return None if current == 0 else 100.0
    return round(((current - previous) / previous) * 100, 1)


def _percentile(values, percentile):
    if not values:
        return None
    ordered = sorted(int(value) for value in values)
    index = max(0, min(len(ordered) - 1, math.ceil(percentile * len(ordered)) - 1))
    return ordered[index]


def _period_counts(conn, table, created_column, days, extra_where="", params=()):
    sql = f"""
        SELECT
            SUM(CASE WHEN {created_column} >= datetime('now', ?) THEN 1 ELSE 0 END) AS current_count,
            SUM(CASE WHEN {created_column} < datetime('now', ?)
                      AND {created_column} >= datetime('now', ?) THEN 1 ELSE 0 END) AS previous_count
        FROM {table}
        {('WHERE ' + extra_where) if extra_where else ''}
    """
    row = conn.execute(
        sql,
        (_interval(days), _interval(days), _interval(days * 2), *params),
    ).fetchone()
    return int(row[0] or 0), int(row[1] or 0)


def overview_metrics(period="7d"):
    period = parse_period(period)
    days = PERIOD_DAYS[period]
    conn = connect_db()
    conn.row_factory = __import__("sqlite3").Row
    try:
        totals = conn.execute(
            """
            SELECT
              (SELECT COUNT(*) FROM users WHERE status != 'deleted') AS total_users,
              (SELECT COUNT(*) FROM users WHERE status = 'suspended') AS suspended_users,
              (SELECT COUNT(*) FROM users WHERE status = 'deactivated') AS deactivated_users,
              (SELECT COUNT(*) FROM users WHERE google_sub IS NOT NULL AND TRIM(google_sub) != '') AS google_users,
              (SELECT COUNT(*) FROM conversations) AS conversations,
              (SELECT COUNT(*) FROM chats WHERE role = 'user') AS user_messages,
              (SELECT COUNT(*) FROM chats WHERE role = 'assistant') AS assistant_messages,
              (SELECT COUNT(*) FROM message_attachments) AS attachment_count,
              (SELECT COALESCE(SUM(byte_size), 0) FROM message_attachments) AS attachment_bytes,
              (SELECT COUNT(*) FROM content_reports WHERE status IN ('open', 'reviewing', 'escalated')) AS pending_reports
            """
        ).fetchone()
        attachment_types = {
            row[0]: int(row[1] or 0)
            for row in conn.execute(
                """
                SELECT CASE
                         WHEN LOWER(display_name) LIKE '%.pdf' THEN 'PDF'
                         WHEN LOWER(display_name) LIKE '%.docx' THEN 'DOCX'
                         WHEN LOWER(display_name) LIKE '%.txt' THEN 'TXT'
                         ELSE 'Image' END,
                       COUNT(*)
                FROM message_attachments GROUP BY 1
                """
            ).fetchall()
        }
        new_current, new_previous = _period_counts(conn, "users", "created_at", days)
        messages_current, messages_previous = _period_counts(conn, "chats", "created_at", days)
        ai_current, ai_previous = _period_counts(conn, "ai_request_events", "created_at", days)

        active = {}
        for label, active_days in (("dau", 1), ("wau", 7), ("mau", 30)):
            row = conn.execute(
                """
                SELECT COUNT(DISTINCT users.id)
                FROM users
                LEFT JOIN conversations ON conversations.user_id = users.id
                LEFT JOIN chats ON chats.conversation_id = conversations.id
                WHERE users.status = 'active'
                  AND (users.last_login_at >= datetime('now', ?)
                       OR chats.created_at >= datetime('now', ?))
                """,
                (_interval(active_days), _interval(active_days)),
            ).fetchone()
            active[label] = int(row[0] or 0)

        ai_row = conn.execute(
            """
            SELECT COUNT(*) AS requests,
                   SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) AS successes,
                   SUM(CASE WHEN fallback_used = 1 THEN 1 ELSE 0 END) AS fallbacks,
                   SUM(CASE WHEN status = 'rate_limited' THEN 1 ELSE 0 END) AS rate_limits,
                   SUM(CASE WHEN status IN ('failure', 'unavailable', 'rejected') THEN 1 ELSE 0 END) AS failures,
                   MIN(created_at) AS tracking_started
            FROM ai_request_events
            WHERE created_at >= datetime('now', ?)
            """,
            (_interval(days),),
        ).fetchone()
        latencies = [
            row[0]
            for row in conn.execute(
                """
                SELECT latency_ms FROM ai_request_events
                WHERE created_at >= datetime('now', ?) ORDER BY latency_ms LIMIT 10000
                """,
                (_interval(days),),
            ).fetchall()
        ]
        feedback = conn.execute(
            """
            SELECT SUM(CASE WHEN rating = 'good' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN rating = 'bad' THEN 1 ELSE 0 END), COUNT(*)
            FROM assistant_message_feedback
            WHERE created_at >= datetime('now', ?)
            """,
            (_interval(days),),
        ).fetchone()
        auth = conn.execute(
            """
            SELECT SUM(CASE WHEN result = 'success' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN result = 'failure' THEN 1 ELSE 0 END),
                   MIN(created_at)
            FROM auth_security_events
            WHERE event_type IN ('login_local', 'login_google')
              AND created_at >= datetime('now', ?)
            """,
            (_interval(days),),
        ).fetchone()
        consent = conn.execute(
            """
            SELECT COUNT(*),
                   SUM(CASE WHEN terms_version = ? AND terms_accepted_at IS NOT NULL THEN 1 ELSE 0 END)
            FROM users WHERE status != 'deleted'
            """,
            (CURRENT_TERMS_VERSION,),
        ).fetchone()
        daily = [
            dict(row)
            for row in conn.execute(
                """
                SELECT date(created_at) AS day,
                       SUM(CASE WHEN role = 'user' THEN 1 ELSE 0 END) AS user_messages,
                       SUM(CASE WHEN role = 'assistant' THEN 1 ELSE 0 END) AS assistant_messages
                FROM chats WHERE created_at >= datetime('now', ?)
                GROUP BY date(created_at) ORDER BY day
                """,
                (_interval(days),),
            ).fetchall()
        ]
        feedback_total = int(feedback[2] or 0)
        ai_requests = int(ai_row["requests"] or 0)
        total_users = int(totals["total_users"] or 0)
        cards = {
            "total_users": total_users,
            "active_users": active,
            "new_registrations": new_current,
            "new_registrations_change": _percent_change(new_current, new_previous),
            "local_accounts": total_users - int(totals["google_users"] or 0),
            "google_accounts": int(totals["google_users"] or 0),
            "suspended_users": int(totals["suspended_users"] or 0),
            "deactivated_users": int(totals["deactivated_users"] or 0),
            "conversations": int(totals["conversations"] or 0),
            "user_messages": int(totals["user_messages"] or 0),
            "assistant_messages": int(totals["assistant_messages"] or 0),
            "period_messages": messages_current,
            "period_messages_change": _percent_change(messages_current, messages_previous),
            "ai_requests": ai_current,
            "ai_requests_change": _percent_change(ai_current, ai_previous),
            "ai_success_rate": round(int(ai_row["successes"] or 0) / ai_requests * 100, 1) if ai_requests else None,
            "provider_fallbacks": int(ai_row["fallbacks"] or 0),
            "provider_rate_limits": int(ai_row["rate_limits"] or 0),
            "provider_failures": int(ai_row["failures"] or 0),
            "latency_p50_ms": _percentile(latencies, 0.50),
            "latency_p95_ms": _percentile(latencies, 0.95),
            "attachment_count": int(totals["attachment_count"] or 0),
            "attachment_bytes": int(totals["attachment_bytes"] or 0),
            "attachment_types": attachment_types,
            "feedback_good": int(feedback[0] or 0),
            "feedback_bad": int(feedback[1] or 0),
            "feedback_positive_ratio": round(int(feedback[0] or 0) / feedback_total * 100, 1) if feedback_total else None,
            "pending_reports": int(totals["pending_reports"] or 0),
            "login_successes": int(auth[0] or 0),
            "login_failures": int(auth[1] or 0),
            "terms_current_version": CURRENT_TERMS_VERSION,
            "terms_acceptance_rate": round(int(consent[1] or 0) / int(consent[0] or 1) * 100, 1),
            "database_size_bytes": (
                os.path.getsize(os.path.abspath(database_module.DATABASE))
                if os.path.exists(os.path.abspath(database_module.DATABASE)) else 0
            ),
            "application_uptime_seconds": max(0, round(time.time() - PROCESS_STARTED_AT)),
            "application_version": (
                os.getenv("RAILWAY_GIT_COMMIT_SHA")
                or os.getenv("GIT_COMMIT")
                or os.getenv("SOURCE_VERSION")
                or "Unavailable"
            )[:12],
        }
        return {
            "period": period,
            "cards": cards,
            "messages_daily": daily,
            "tracking": {
                "ai_started_at": ai_row["tracking_started"],
                "auth_started_at": auth[2],
                "note": None if ai_row["tracking_started"] else "Tracking starts when the first provider request is observed.",
            },
        }
    finally:
        conn.close()


def ai_usage_metrics(period="30d"):
    period = parse_period(period)
    days = PERIOD_DAYS[period]
    conn = connect_db()
    conn.row_factory = __import__("sqlite3").Row
    try:
        grouped = [
            dict(row)
            for row in conn.execute(
                """
                SELECT provider, model_id, stage, COUNT(*) AS requests,
                       SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) AS successes,
                       SUM(CASE WHEN fallback_used = 1 THEN 1 ELSE 0 END) AS fallbacks,
                       SUM(CASE WHEN status = 'rate_limited' THEN 1 ELSE 0 END) AS rate_limits,
                       SUM(CASE WHEN status IN ('failure','unavailable','rejected') THEN 1 ELSE 0 END) AS failures,
                       ROUND(AVG(latency_ms), 1) AS average_latency_ms
                FROM ai_request_events WHERE created_at >= datetime('now', ?)
                GROUP BY provider, model_id, stage ORDER BY requests DESC
                """,
                (_interval(days),),
            ).fetchall()
        ]
        daily = [
            dict(row)
            for row in conn.execute(
                """
                SELECT date(created_at) AS day, COUNT(*) AS requests,
                       SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) AS successes,
                       SUM(CASE WHEN fallback_used = 1 THEN 1 ELSE 0 END) AS fallbacks
                FROM ai_request_events WHERE created_at >= datetime('now', ?)
                GROUP BY date(created_at) ORDER BY day
                """,
                (_interval(days),),
            ).fetchall()
        ]
        failures = [
            dict(row)
            for row in conn.execute(
                """
                SELECT provider, stage, status, error_category, COUNT(*) AS count,
                       MAX(created_at) AS last_seen_at
                FROM ai_request_events
                WHERE created_at >= datetime('now', ?) AND status != 'success'
                GROUP BY provider, stage, status, error_category
                ORDER BY last_seen_at DESC LIMIT 50
                """,
                (_interval(days),),
            ).fetchall()
        ]
        latencies = [row[0] for row in conn.execute(
            "SELECT latency_ms FROM ai_request_events WHERE created_at >= datetime('now', ?) LIMIT 10000",
            (_interval(days),),
        ).fetchall()]
        tracking = conn.execute("SELECT MIN(created_at) FROM ai_request_events").fetchone()[0]
        total = sum(int(row["requests"]) for row in grouped)
        fallback_count = sum(int(row["fallbacks"] or 0) for row in grouped)
        return {
            "period": period,
            "configuration": get_active_ai_config(),
            "groups": grouped,
            "daily": daily,
            "recent_failure_categories": failures,
            "latency_p50_ms": _percentile(latencies, 0.50),
            "latency_p95_ms": _percentile(latencies, 0.95),
            "fallback_percentage": round(fallback_count / total * 100, 1) if total else None,
            "tracking_started_at": tracking,
        }
    finally:
        conn.close()


def attachment_metrics():
    conn = connect_db()
    conn.row_factory = __import__("sqlite3").Row
    try:
        kinds = [dict(row) for row in conn.execute(
            """
            SELECT CASE
                     WHEN LOWER(display_name) LIKE '%.pdf' THEN 'pdf'
                     WHEN LOWER(display_name) LIKE '%.docx' THEN 'docx'
                     WHEN LOWER(display_name) LIKE '%.txt' THEN 'txt'
                     ELSE 'image' END AS attachment_type,
                   COUNT(*) AS count, COALESCE(SUM(byte_size), 0) AS total_bytes,
                   MIN(byte_size) AS min_bytes, MAX(byte_size) AS max_bytes,
                   ROUND(AVG(byte_size), 1) AS average_bytes
            FROM message_attachments GROUP BY attachment_type ORDER BY count DESC
            """
        ).fetchall()]
        mimes = [dict(row) for row in conn.execute(
            """
            SELECT mime_type, COUNT(*) AS count
            FROM message_attachments GROUP BY mime_type ORDER BY count DESC LIMIT 20
            """
        ).fetchall()]
        rejected = [dict(row) for row in conn.execute(
            """
            SELECT category, SUM(attachment_count) AS count
            FROM attachment_validation_events WHERE result = 'rejected'
            GROUP BY category ORDER BY count DESC
            """
        ).fetchall()]
        totals = conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(byte_size), 0) FROM message_attachments"
        ).fetchone()
        orphans = conn.execute(
            """
            SELECT COUNT(*) FROM message_attachments
            LEFT JOIN chats ON chats.id = message_attachments.message_id
            WHERE chats.id IS NULL
            """
        ).fetchone()[0]
        zero_rejections = conn.execute(
            """
            SELECT COALESCE(SUM(attachment_count), 0)
            FROM attachment_validation_events WHERE category = 'empty_attachment'
            """
        ).fetchone()[0]
        return {
            "accepted_count": int(totals[0]),
            "metadata_bytes_total": int(totals[1]),
            "by_type": kinds,
            "common_mime_types": mimes,
            "rejections": rejected,
            "zero_byte_rejections": int(zero_rejections),
            "orphan_metadata_count": int(orphans),
            "privacy": "Metadata only. Raw files and extracted content are not stored here.",
        }
    finally:
        conn.close()


def legal_metrics():
    conn = connect_db()
    conn.row_factory = __import__("sqlite3").Row
    try:
        summary = conn.execute(
            """
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN terms_version = ? AND terms_accepted_at IS NOT NULL THEN 1 ELSE 0 END) AS current_count,
                   SUM(CASE WHEN terms_accepted_at IS NOT NULL AND COALESCE(terms_version, '') != ? THEN 1 ELSE 0 END) AS outdated_count,
                   SUM(CASE WHEN terms_accepted_at IS NULL THEN 1 ELSE 0 END) AS pending_count,
                   SUM(CASE WHEN status = 'deleted' THEN 1 ELSE 0 END) AS deletion_count
            FROM users
            """,
            (CURRENT_TERMS_VERSION, CURRENT_TERMS_VERSION),
        ).fetchone()
        recent = [dict(row) for row in conn.execute(
            """
            SELECT id, username, email, terms_version, terms_accepted_at,
                   CASE WHEN google_sub IS NULL OR TRIM(google_sub) = '' THEN 'local' ELSE 'google' END AS registration_source,
                   status
            FROM users WHERE terms_accepted_at IS NOT NULL
            ORDER BY terms_accepted_at DESC LIMIT 50
            """
        ).fetchall()]
        return {
            "current_terms_version": CURRENT_TERMS_VERSION,
            "summary": dict(summary),
            "recent_acceptances": recent,
            "legal_text_management": "Legal templates are source-controlled and read-only here.",
        }
    finally:
        conn.close()


def system_health():
    from services.operational_metrics import runtime_metrics_snapshot
    conn = connect_db()
    try:
        conn.execute("SELECT 1").fetchone()
        provider_status = [dict(zip(
            ("provider", "status", "count", "last_seen_at"), row
        )) for row in conn.execute(
            """
            SELECT provider, status, COUNT(*), MAX(created_at)
            FROM ai_request_events
            WHERE created_at >= datetime('now', '-24 hours')
            GROUP BY provider, status ORDER BY provider, status
            """
        ).fetchall()]
        recent_errors = conn.execute(
            """
            SELECT
              (SELECT COUNT(*) FROM ai_request_events
               WHERE created_at >= datetime('now', '-24 hours') AND status != 'success')
                AS recent_error_count,
              (SELECT COUNT(*) FROM ai_request_events
               WHERE created_at >= datetime('now', '-24 hours') AND status = 'rate_limited')
                AS recent_rate_limit_count
            """
        ).fetchone()
    finally:
        conn.close()
    database_path = os.path.abspath(database_module.DATABASE)
    volume_path = os.getenv("RAILWAY_VOLUME_MOUNT_PATH", "").strip()
    commit = (
        os.getenv("RAILWAY_GIT_COMMIT_SHA")
        or os.getenv("GIT_COMMIT")
        or os.getenv("SOURCE_VERSION")
    )
    return {
        "database": {
            "connected": True,
            "backend": database_module.DATABASE_BACKEND,
            "size_bytes": os.path.getsize(database_path) if os.path.exists(database_path) else 0,
            "schema": get_schema_version(),
        },
        "process_uptime_seconds": max(0, round(time.time() - PROCESS_STARTED_AT)),
        "application_version": commit[:12] if commit else "Unavailable",
        "railway_volume": "Available" if volume_path and os.path.isdir(volume_path) else "Not detected",
        "backups": "Not configured",
        "recent_provider_status": provider_status,
        "recent_errors": int(recent_errors[0] or 0),
        "recent_rate_limits": int(recent_errors[1] or 0),
        "runtime_window": runtime_metrics_snapshot(),
        "maintenance_mode": bool(get_setting("maintenance_mode")),
        "registration_enabled": bool(get_setting("registration_enabled")),
    }
