"""Day 5 Step 3: SQLite-backed rate limits shared across Gunicorn workers."""

from flask import jsonify, request

from database import hit_rate_limit

# Conservative enough for normal chat; tight enough to stop flooding.
# /ask is the expensive AI path. Login/register are unauthenticated.
LIMITS = {
    "ask_user": (20, 60),
    "ask_ip": (20, 60),
    "think_user": (10, 60),
    "deep_research_user": (6, 60),
    "prompt_generation_user": (12, 60),
    "speech_live_token_user": (12, 60),
    "realtime_voice_session_user": (12, 60),
    "realtime_voice_turn_user": (60, 60),
    "speech_transcription_user": (12, 60),
    # Voice Mode fetches naturally bounded WAV chunks and may prefetch the next
    # chunk while the current one plays. This still caps abusive request bursts.
    "speech_synthesis_user": (120, 60),
    "login_ip": (10, 600),
    "login_email": (10, 600),
    "register_ip": (5, 3600),
    "new_chat_user": (20, 60),
    "rename_user": (30, 60),
    "delete_chat_user": (20, 60),
    "bulk_delete_chat_user": (10, 60),
    "pin_chat_user": (30, 60),
    "tag_chat_user": (30, 60),
    "feedback_user": (60, 60),
    # Separate expensive-media buckets, ready for future quota policy.
    "media_generation_user": (5, 60),
    "media_generation_ip": (5, 60),
    "media_cancel_user": (20, 60),
    "admin_sensitive_user": (10, 600),
}


def client_ip():
    forwarded = (request.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
    if forwarded:
        return forwarded[:64]
    return (request.remote_addr or "unknown")[:64]


def _too_many(message, extra=None):
    payload = {"error": message}
    if extra:
        payload.update(extra)
    return jsonify(payload), 429


def enforce_limit(scope, identity, json_extra=None):
    """Return a 429 response if this identity is over the limit, else None.

    Bucket keys are built only from server-side identity (session user id
    or request IP). Clients cannot choose another user's bucket.
    """
    limit, window = LIMITS[scope]
    key = f"{scope}:{identity}"
    if hit_rate_limit(key, limit, window):
        return None
    extra = dict(json_extra or {})
    return _too_many(
        "Too many requests. Please wait a moment and try again.",
        extra,
    )
