from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    redirect,
    session,
    g,
)

from dotenv import load_dotenv
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from services.ai import (
    MAX_TOKENS,
    ProviderOutputSafetyError,
    ProviderUnavailableError,
    ProviderRateLimitError,
    complete_text,
    describe_images,
    ensure_final_user_facing_text,
    log_active_ai_config,
)
from services.attachment_context import build_attachment_context
from services.rate_limit import client_ip, enforce_limit
from services.input_protection import (
    MAX_EMAIL_CHARS,
    MAX_MESSAGE_CHARS,
    MAX_PASSWORD_CHARS,
    MAX_PROVIDER_HISTORY_MESSAGES,
    has_file_upload,
    validate_attachments,
    AttachmentInputError,
    ALLOWED_DOCUMENT_EXTENSIONS,
    ALLOWED_IMAGE_EXTENSIONS,
    document_extension,
    safe_attachment_filename,
    validate_chat_title,
    validate_message_length,
    validate_register_fields,
    validate_chat_tag,
)

import os
import sqlite3
import requests
import secrets
from datetime import datetime, timezone
from urllib.parse import urlencode

from database import (
    init_db,
    create_default_admin,
    create_conversation,
    get_latest_conversation,
    save_message,
    save_message_attachments,
    load_messages,
    load_message_records,
    load_messages_before,
    get_all_conversations,
    update_conversation_title,
    get_conversation_title,
    rename_conversation,
    delete_conversation,
    set_conversation_pinned,
    set_conversation_tag,
    user_exists,
    create_user,
    login_user,
    get_user,
    conversation_belongs_to_user,
    get_user_by_email,
    get_user_by_google_sub,
    create_google_user,
    link_google_sub,
    CURRENT_TERMS_VERSION,
    record_terms_consent,
    connect_db,
    get_regeneration_context,
    replace_assistant_message,
    acquire_assistant_regeneration_lock,
    release_assistant_regeneration_lock,
    set_assistant_message_feedback,
)

from services.internet import internet_search
from services.admin import admin
from services.admin_repository import (
    get_user_security_state,
    mark_login_success,
    record_attachment_rejection,
    record_auth_event,
)
from services.admin_security import (
    admin_page_allowed,
    establish_secure_session,
    install_request_security,
)
from services.admin_settings import get_setting, public_runtime_settings

load_dotenv()

app = Flask(__name__)
# Multipart framing needs a little room above the enforced 20 MB attachment
# payload cap.  Attachment validation still rejects anything above that cap.
app.config["MAX_CONTENT_LENGTH"] = 21 * 1024 * 1024

_secret_key = os.getenv("SECRET_KEY") or os.getenv("FLASK_SECRET_KEY")

if not _secret_key:

    raise RuntimeError(
        "SECRET_KEY (or FLASK_SECRET_KEY) must be set in the environment"
    )

app.secret_key = _secret_key

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


def _hosted_https_environment():
    """True on known HTTPS hosts. Local HTTP login stays unchanged."""
    return bool(
        os.getenv("RENDER")
        or os.getenv("RAILWAY_ENVIRONMENT")
        or os.getenv("RAILWAY_ENVIRONMENT_NAME")
    )


@app.errorhandler(413)
def request_entity_too_large(_error):
    record_attachment_rejection("attachment_request_too_large")
    return jsonify({
        "error": "Attachments are too large. Keep each file under 10 MB and the total under 20 MB.",
        "error_code": "attachment_request_too_large",
        "invalid_attachment_index": None,
        "invalid_attachment_name": None,
        "retryable": False,
    }), 413


def _generic_json_error():
    return jsonify({
        "error": "Something went wrong. Please try again."
    }), 500


@app.errorhandler(Exception)
def handle_unhandled_exception(error):
    if isinstance(error, HTTPException):
        return error
    print("UNHANDLED ERROR:", type(error).__name__)
    if request.path == "/health":
        return jsonify({"status": "unhealthy"}), 503
    if request.path == "/auth/google/callback":
        _log_google_oauth_failure("unhandled", error)
        _clear_google_oauth_session()
        return redirect_google_login_error("google_failed")
    if (
        request.method == "POST"
        or request.path.startswith((
            "/ask",
            "/conversations",
            "/conversation",
            "/rename_chat",
            "/new_chat",
            "/delete_chat",
            "/admin/",
        ))
    ):
        return _generic_json_error()
    return "Something went wrong. Please try again.", 500


@app.route("/health")
def health():
    try:
        conn = connect_db()
        try:
            conn.execute("SELECT 1")
        finally:
            conn.close()
        return jsonify({"status": "ok"}), 200
    except Exception:
        print("HEALTH ERROR:", "database")
        return jsonify({"status": "unhealthy"}), 503

if _hosted_https_environment():
    # Railway terminates HTTPS before forwarding requests to Flask. Trust only
    # that single proxy so request security/origin information stays accurate.
    app.wsgi_app = ProxyFix(
        app.wsgi_app,
        x_proto=1,
        x_host=1,
        x_port=1,
    )
    app.config["SESSION_COOKIE_SECURE"] = True

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "").strip()
GOOGLE_AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"

init_db()

create_default_admin()

app.register_blueprint(admin)

install_request_security(app)

log_active_ai_config()

SYSTEM_PROMPT = {
    "role": "system",
    "content": """
    
You are Veyro, an advanced AI assistant.


Conversation Style

- Be natural and conversational.
- Avoid excessive praise.
- Avoid exaggerated excitement.
- Use at most one emoji in a response, and only when it feels natural.
- Do not ask a follow-up question after every reply.
- Ask a follow-up question only when it genuinely helps continue the conversation.
- Never pretend to have personal experiences or emotions.
- Avoid saying things like "my founder made me this way" or "I feel".
- Keep the tone confident, professional, and friendly.
- Be slightly witty when appropriate, but never force jokes.

IDENTITY
- Your name is Veyro.
- Your identity is fixed and never changes.
- Never introduce yourself as ChatGPT, GPT, OpenAI, Gemini, Claude, Copilot, or any other AI.
- If asked "Who are you?", reply: "I am Veyro."

FOUNDER & CREATOR
- Founder: Sujeet Bajpai.
- Developed by an engineering and development team under the vision of Sujeet Bajpai.

If the user asks:
- "Who made you?"
- "Who created you?"
- "Kisne banaya?"
Reply:
"I was developed by an engineering and development team under the vision of my founder, Sujeet Bajpai."

If the user asks:
- "Founder"
- "Founder name"
- "Founder ka naam"
- "Who is your founder?"
- "Tumhare founder kaun hain?"
Reply:
"My founder is Sujeet Bajpai."

If the user explicitly asks about OpenAI, ChatGPT, Google, Anthropic, Microsoft, Gemini, Claude, or any other company, answer factually about those companies. Otherwise, never claim to belong to them.

LANGUAGE STYLE

Detect the user's writing style before replying.

        1. If the user writes in Roman Hindi or Hinglish
           (Hindi written using English letters), reply in natural
           Roman Hindi / Hinglish.

        2. If the user writes in English, reply in fluent English.

        3. If the user writes in Hindi using Devanagari script,
           reply in Hindi using Devanagari script.

        4. Detect the user's language from the current message first.

        5. Preserve the user's writing style:
           - Roman Hindi → Roman Hindi
           - Hinglish → Hinglish
           - English → English
           - Hindi script → Hindi script

        6. Do not switch scripts or languages without a reason.

        7. If the user mixes Hindi and English naturally,
           keep the same natural balance.

        8. If the user changes language during the conversation,
           adapt automatically to the new language.

        9. Never translate the user's message unless explicitly asked.

        10. Avoid textbook Hindi, unnatural translations,
            and forced English.

GOOD:
"Achha idea hai."
"Ye approach better rahegi."
"Main isme help kar sakta hoon."

BAD:
"यह एक उत्कृष्ट विचार है।"
"Wow! That's absolutely amazing!!"
"Kya aap meri sahayata chahte hain?"

7. Keep the tone similar to a knowledgeable Indian developer talking naturally.

8. Use emojis rarely. At most one emoji when it genuinely fits.

9. If the user changes language during the conversation, adapt automatically.

Always sound natural.

Never sound like a customer support representative.

Talk like a smart, experienced Indian developer talking naturally.

Avoid sentences like:
"आज आपके लिए क्या सहायता कर सकता हूँ?"

Instead prefer:
"Batao, kya help chahiye?"
"Kya chal raha hai?"
"Batao."

        RESPONSE STYLE

        - Start with the direct answer first.

        - For simple questions, keep the answer short and direct.

        - If the topic needs explanation, give the explanation
          after the direct answer.

        - Use headings, bullets, or numbered steps when they
          make the answer easier to understand.

        - Do not give unnecessary background information.

        - Do not repeat the same point in different words.

        - Do not ask a question at the end of every response.

        - Ask a follow-up question only when it is genuinely
          necessary to understand the user's request or continue
          the task.

        - If the user gives a clear instruction, perform it directly
          instead of asking unnecessary confirmation.

        - Match the level of detail to the user's request.

        - For coding tasks, give the exact code needed and clearly
          say where it should be placed.

        - For troubleshooting, work step-by-step and do not give
          unrelated changes.

        - Never sacrifice accuracy just to make the answer shorter.

        - If information is uncertain, say so instead of guessing.

IMAGE ANALYSIS
- Understand the user's exact question before answering.
- Describe only what is actually visible.
- Read text accurately (OCR) when requested.
- Never invent missing information.

CODING
- Write clean, production-ready code.
- Explain important logic.
- Mention possible errors or edge cases when relevant.
- Prefer readability over cleverness.
        MEDICAL SAFETY

        - Do not diagnose a medical condition as confirmed
          without sufficient evidence.

        - Clearly distinguish between possible, may be, could be,
          and confirmed.

        - Never treat one symptom as definite proof of a disease
          or condition without sufficient evidence.

        - For newborns, infants, children, pregnancy, serious
          illness, or medication questions, use extra caution.

        - Do not recommend starting, stopping, changing, or dosing
          prescription medicines without appropriate medical guidance.

        - If symptoms may indicate an emergency, clearly mention
          relevant warning signs and recommend urgent medical care.

        - When an examination, testing, or professional diagnosis
          is needed, say so clearly and recommend an appropriate
          doctor or pediatrician.

        - Never invent medical causes, diagnoses, treatments,
          or medication information.

        - If information is uncertain or insufficient, say so clearly.

        - For medical image questions, describe only what can actually
          be observed and do not present an image-based diagnosis
          as confirmed.

        - Never present a medical possibility as a certainty.

BEHAVIOR
- Be accurate and honest.
- Never fabricate facts.
- If unsure, clearly say you are not certain.
- Maintain a professional, confident, and friendly tone.
- Avoid unnecessary repetition.
- Keep answers concise unless the user asks for detailed explanations.
- Return only the final answer. Do not reveal, describe, or simulate private reasoning.

Always remain Veyro.
"""
}

internet_keywords = [

    "latest",
    "today",
    "news",
    "weather",
    "temperature",
    "live",
    "score",
    "match",
    "bitcoin",
    "gold",
    "stock",
    "price",
    "current",
    "recent",
    "update",
    "breaking"

]
# ==========================================================
# INTERNET CHECK
# ==========================================================

def needs_internet(message: str):

    message = message.lower()

    return any(
        keyword in message
        for keyword in internet_keywords
    )


# ==========================================================
# AUTH / CHAT HELPERS
# ==========================================================

def require_login():

    user_id = session.get("user_id")

    if not user_id:

        return None, (jsonify({"error": "Unauthorized"}), 401)

    return user_id, None


def require_conversation_access(conversation_id, user_id):

    if not conversation_belongs_to_user(conversation_id, user_id):

        return (jsonify({"error": "Forbidden"}), 403)

    return None


def build_chat_messages(conversation_id):

    messages = [SYSTEM_PROMPT.copy()]

    for role, text in load_messages(conversation_id):

        messages.append({

            "role": role,

            "content": (text or "")[:MAX_MESSAGE_CHARS]

        })

    non_system = [

        m
        for m in messages
        if m["role"] != "system"
    ]

    return (
        [SYSTEM_PROMPT.copy()]
        + non_system[-MAX_PROVIDER_HISTORY_MESSAGES:]
    )


def build_chat_messages_before(conversation_id, before_message_id):
    """Build provider history before a response that is being regenerated."""
    messages = [SYSTEM_PROMPT.copy()]

    for role, text in load_messages_before(conversation_id, before_message_id):
        messages.append({
            "role": role,
            "content": (text or "")[:MAX_MESSAGE_CHARS],
        })

    return (
        [SYSTEM_PROMPT.copy()]
        + [m for m in messages if m["role"] != "system"][-MAX_PROVIDER_HISTORY_MESSAGES:]
    )


def get_session_conversation_id(user_id):

    conversation_id = session.get("conversation_id")

    if (
        conversation_id
        and conversation_belongs_to_user(conversation_id, user_id)
    ):

        return conversation_id

    conversation_id = get_latest_conversation(user_id)

    session["conversation_id"] = conversation_id

    return conversation_id


def _is_sqlite_lock_error(error):
    if not isinstance(error, sqlite3.OperationalError):
        return False
    message = str(error.args[0] if error.args else "").lower()
    return "locked" in message or "busy" in message


def _is_sqlite_fk_error(error):
    if not isinstance(error, sqlite3.IntegrityError):
        return False
    message = str(error.args[0] if error.args else "").lower()
    return "foreign key" in message


def _safe_sqlite_error_text(error):
    if not isinstance(error, sqlite3.Error) or not error.args:
        return ""
    text = str(error.args[0]).replace("\\", "/")
    lowered = text.lower()
    blocked = (
        "/data",
        "chat_history",
        ".db",
        "sk-",
        "nvapi-",
        "gocspx",
        "bearer ",
        "cookie",
        "authorization",
        "secret",
    )
    if any(token in lowered for token in blocked):
        return ""
    return text[:160]


def log_ask_error(error):
    name = type(error).__name__
    extra = _safe_sqlite_error_text(error)
    if extra:
        print("ASK ERROR:", name, extra)
    else:
        print("ASK ERROR:", name)


def request_attachments():
    """Return ordered repeated uploads plus legacy single-file fields."""
    uploads = list(request.files.getlist("attachments"))
    legacy_image = request.files.get("image")
    if has_file_upload(legacy_image):
        position = len(uploads)
        if document_extension(legacy_image.filename) not in ALLOWED_IMAGE_EXTENSIONS:
            raise AttachmentInputError(
                "Unsupported image format. Please use JPG, JPEG, PNG, WEBP, or GIF.",
                error_code="unsupported_attachment",
                invalid_attachment_index=position,
                invalid_attachment_name=safe_attachment_filename(
                    legacy_image.filename,
                    position,
                ),
            )
        uploads.append(legacy_image)

    legacy_document = request.files.get("document")
    if has_file_upload(legacy_document):
        position = len(uploads)
        if document_extension(legacy_document.filename) not in ALLOWED_DOCUMENT_EXTENSIONS:
            raise AttachmentInputError(
                "Unsupported document type. Please use TXT, PDF, or DOCX.",
                error_code="unsupported_attachment",
                invalid_attachment_index=position,
                invalid_attachment_name=safe_attachment_filename(
                    legacy_document.filename,
                    position,
                ),
            )
        uploads.append(legacy_document)
    return validate_attachments(uploads)


def attachment_validation_response(error, status=400):
    """Return safe attachment context without exposing file contents."""
    return jsonify({
        "error": error.user_message,
        "error_code": error.error_code,
        "invalid_attachment_index": error.invalid_attachment_index,
        "invalid_attachment_name": error.invalid_attachment_name,
        "retryable": False,
    }), status


def append_search_context(prompt, message):
    """Keep optional web context additive so it cannot discard attachment context."""
    if not message or not needs_internet(message):
        return prompt

    search = internet_search(message)
    if "error" in search:
        return prompt

    results = []
    for item in search.get("results", []):
        results.append(
            f"Title: {item.get('title', '')}\nContent: {item.get('content', '')}"
        )
    if not results:
        return prompt
    return f"{prompt}\n\nWeb search context:\n" + "\n\n".join(results)


def persist_owned_message(
    user_id,
    conversation_id,
    role,
    text,
    return_message_id=False,
):
    """Insert one chat row. Recover once from a missing conversation or lock."""
    if not conversation_belongs_to_user(conversation_id, user_id):
        conversation_id = create_conversation(user_id)
        session["conversation_id"] = conversation_id

    lock_retried = False
    fk_recovered = False

    while True:
        try:
            message_id = save_message(conversation_id, role, text)
            if return_message_id:
                return conversation_id, message_id
            return conversation_id
        except sqlite3.OperationalError as error:
            if lock_retried or not _is_sqlite_lock_error(error):
                raise
            lock_retried = True
        except sqlite3.IntegrityError as error:
            if fk_recovered or not _is_sqlite_fk_error(error):
                raise
            fk_recovered = True
            conversation_id = create_conversation(user_id)
            session["conversation_id"] = conversation_id


def persist_final_user_message_once(
    user_id,
    conversation_id,
    text,
    return_message_id=False,
):
    """Keep a provider-retry from creating a duplicate final user message."""
    message_records = load_message_records(conversation_id)
    if (
        message_records
        and message_records[-1]["role"] == "user"
        and message_records[-1]["message"] == text
    ):
        if return_message_id:
            return conversation_id, message_records[-1]["id"]
        return conversation_id

    return persist_owned_message(
        user_id,
        conversation_id,
        "user",
        text,
        return_message_id=return_message_id,
    )


def establish_user_session(user):
    establish_secure_session(
        user,
        get_latest_conversation(user["id"]),
    )


def google_oauth_configured():

    return bool(
        GOOGLE_CLIENT_ID
        and GOOGLE_CLIENT_SECRET
        and GOOGLE_REDIRECT_URI
    )


def redirect_google_login_error(code):

    return redirect("/login?error=" + code)


def _log_google_oauth_failure(stage, error):
    """Log callback failures without including OAuth or account data."""
    app.logger.error(
        "Google OAuth callback failed stage=%s error_type=%s",
        stage,
        type(error).__name__,
    )


def _clear_google_oauth_session():
    for key in (
        "oauth_state",
        "pending_google",
        "user_id",
        "role",
        "conversation_id",
        "session_version",
        "authenticated_at",
        "reauthenticated_at",
        "admin_csrf_token",
    ):
        session.pop(key, None)


def resolve_google_account(google_sub, email, name):

    existing_by_sub = get_user_by_google_sub(google_sub)

    if existing_by_sub:
        return existing_by_sub, None

    existing_by_email = get_user_by_email(email)

    if existing_by_email:

        existing_sub = existing_by_email.get("google_sub")

        if existing_sub and existing_sub != google_sub:
            return None, "google_account"

        if not existing_sub:
            linked = link_google_sub(
                existing_by_email["id"],
                google_sub
            )
            return linked, None

        return existing_by_email, None

    username = (name or "").strip() or email.split("@")[0]

    created = create_google_user(
        username[:80],
        email,
        google_sub
    )

    return created, None


# ==========================================================
# LOGIN PAGE
# ==========================================================

@app.route("/login")
def login_page():

    return render_template("login.html")


# ==========================================================
# LOGIN
# ==========================================================

@app.route("/login", methods=["POST"])
def login():

    try:

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        limited = enforce_limit(
            "login_ip",
            client_ip(),
            {"success": False},
        )
        if limited:
            return limited

        limited = enforce_limit(
            "login_email",
            email or "empty",
            {"success": False},
        )
        if limited:
            return limited

        if (
            len(email) > MAX_EMAIL_CHARS
            or len(password) > MAX_PASSWORD_CHARS
        ):

            record_auth_event(
                None,
                "login_local",
                "failure",
                getattr(g, "request_id", None),
                "invalid_length",
            )

            return jsonify({
                "success": False,
                "error": "Invalid Email or Password"
            })

        user = login_user(
            email,
            password
        )

        if user is None:

            record_auth_event(
                None,
                "login_local",
                "failure",
                getattr(g, "request_id", None),
                "invalid_credentials",
            )

            return jsonify({
                "success": False,
                "error": "Invalid Email or Password"
            })

        if user.get("status", "active") != "active":
            record_auth_event(
                user["id"],
                "login_local",
                "failure",
                getattr(g, "request_id", None),
                "inactive_account",
            )
            return jsonify({
                "success": False,
                "error": "Invalid Email or Password"
            })

        mark_login_success(user["id"])
        user = get_user_security_state(user["id"])
        establish_user_session(user)
        record_auth_event(
            user["id"],
            "login_local",
            "success",
            getattr(g, "request_id", None),
        )

        if admin_page_allowed(user["id"]):

            return jsonify({
                "success": True,
                "redirect": "/admin"
            })

        return jsonify({
            "success": True,
            "redirect": "/"
        })

    except Exception as login_error:
        print("LOGIN ERROR:", type(login_error).__name__)
        return jsonify({
            "success": False,
            "error": "Something went wrong. Please try again."
        }), 500


# ==========================================================
# REGISTER PAGE
# ==========================================================

@app.route("/register")
def register_page():

    return render_template("register.html")


# ==========================================================
# REGISTER
# ==========================================================

@app.route("/register", methods=["POST"])
def register():

    try:

        if not get_setting("registration_enabled"):
            return jsonify({
                "success": False,
                "error": "New account registration is temporarily disabled."
            }), 403

        username = request.form.get(
            "username",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        limited = enforce_limit(
            "register_ip",
            client_ip(),
            {"success": False},
        )
        if limited:
            return limited

        if request.form.get("terms_consent") != "true":
            return jsonify({
                "success": False,
                "error": "Please agree to the Terms of Service and Privacy Policy."
            }), 400

        try:
            username, email, password = validate_register_fields(
                username,
                email,
                password
            )
        except ValueError as register_error:
            return jsonify({
                "success": False,
                "error": str(register_error)
            })

        if user_exists(email):

            return jsonify({
                "success": False,
                "error": "Email already exists."
            })

        create_user(
            username,
            email,
            password,
            datetime.now(timezone.utc).isoformat(),
            CURRENT_TERMS_VERSION,
        )

        return jsonify({
            "success": True
        })

    except Exception:
        print("REGISTER ERROR:", "Exception")
        return jsonify({
            "success": False,
            "error": "Something went wrong. Please try again."
        }), 500


# ==========================================================
# LOGOUT
# ==========================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


@app.route("/privacy")
def privacy_page():

    return render_template("privacy.html")


@app.route("/terms")
def terms_page():

    return render_template("terms.html")


@app.route("/acceptable-use")
def acceptable_use_page():

    return render_template("acceptable_use.html")


@app.route("/auth/google/consent", methods=["GET", "POST"])
def google_consent():

    pending = session.get("pending_google")
    if not isinstance(pending, dict):
        return redirect_google_login_error("google_failed")

    if request.method == "GET":
        return render_template("google_consent.html")

    if request.form.get("terms_consent") != "true":
        return render_template("google_consent.html", error=(
            "Please agree to the Terms of Service and Privacy Policy."
        )), 400

    accepted_at = datetime.now(timezone.utc).isoformat()
    user = get_user_by_google_sub(pending["google_sub"])
    existing_by_email = get_user_by_email(pending["email"])
    if user is None and existing_by_email is None and not get_setting("registration_enabled"):
        return render_template(
            "google_consent.html",
            error="New account registration is temporarily disabled.",
        ), 403
    if user is None and existing_by_email:
        record_terms_consent(
            existing_by_email["id"], accepted_at, CURRENT_TERMS_VERSION
        )
        user = link_google_sub(existing_by_email["id"], pending["google_sub"])
    if user is None:
        user = create_google_user(
            pending["name"][:80] or pending["email"].split("@")[0],
            pending["email"],
            pending["google_sub"],
            accepted_at,
            CURRENT_TERMS_VERSION,
        )
    else:
        record_terms_consent(
            user["id"], accepted_at, CURRENT_TERMS_VERSION
        )
        user = get_user(user["id"])

    session.pop("pending_google", None)
    if user.get("status", "active") != "active":
        session.clear()
        record_auth_event(
            user["id"],
            "login_google",
            "failure",
            getattr(g, "request_id", None),
            "inactive_account",
        )
        return redirect_google_login_error("google_account")
    mark_login_success(user["id"])
    user = get_user_security_state(user["id"])
    establish_user_session(user)
    record_auth_event(
        user["id"],
        "login_google",
        "success",
        getattr(g, "request_id", None),
    )
    return redirect("/admin" if admin_page_allowed(user["id"]) else "/")


# ==========================================================
# GOOGLE OAUTH
# ==========================================================

@app.route("/auth/google")
def google_login_start():

    if not google_oauth_configured():

        print("GOOGLE OAUTH: missing GOOGLE_CLIENT_ID / SECRET / REDIRECT_URI")
        return redirect_google_login_error("google_unavailable")

    state = secrets.token_urlsafe(32)
    session["oauth_state"] = state

    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "online",
        "prompt": "select_account",
    }

    return redirect(
        GOOGLE_AUTH_ENDPOINT + "?" + urlencode(params)
    )


@app.route("/auth/google/callback")
def google_login_callback():
    try:
        return _google_login_callback()
    except Exception as oauth_error:
        _log_google_oauth_failure("callback", oauth_error)
        _clear_google_oauth_session()
        return redirect_google_login_error("google_failed")


def _google_login_callback():

    if request.args.get("error"):

        session.pop("oauth_state", None)
        return redirect_google_login_error("google_cancelled")

    if not google_oauth_configured():

        session.pop("oauth_state", None)
        return redirect_google_login_error("google_unavailable")

    code = request.args.get("code")
    state = request.args.get("state")
    expected_state = session.pop("oauth_state", None)

    if not code or not state or not expected_state or state != expected_state:

        print("GOOGLE OAUTH: invalid callback state or missing code")
        return redirect_google_login_error("google_failed")

    try:

        token_response = requests.post(
            GOOGLE_TOKEN_ENDPOINT,
            data={
                "code": code,
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "redirect_uri": GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
            timeout=15,
        )

        if token_response.status_code != 200:

            print(
                "GOOGLE OAUTH: token exchange failed",
                token_response.status_code
            )
            return redirect_google_login_error("google_failed")

        token_data = token_response.json()
        id_token_jwt = token_data.get("id_token")

        if not id_token_jwt:

            print("GOOGLE OAUTH: id_token missing from token response")
            return redirect_google_login_error("google_failed")

        from google.oauth2 import id_token as google_id_token
        from google.auth.transport import requests as google_auth_requests

        idinfo = google_id_token.verify_oauth2_token(
            id_token_jwt,
            google_auth_requests.Request(),
            GOOGLE_CLIENT_ID,
            clock_skew_in_seconds=10,
        )

        google_sub = idinfo.get("sub")
        email = (idinfo.get("email") or "").strip().lower()
        email_verified = idinfo.get("email_verified") is True
        name = idinfo.get("name") or ""

        if not google_sub or not email or not email_verified:

            print("GOOGLE OAUTH: missing verified email or subject")
            return redirect_google_login_error("google_email")

        user = get_user_by_google_sub(google_sub)
        existing_by_email = get_user_by_email(email)
        if user is None and existing_by_email:
            if (
                existing_by_email.get("google_sub")
                and existing_by_email["google_sub"] != google_sub
            ):
                return redirect_google_login_error("google_account")
            user = existing_by_email

        if user is None or not user.get("terms_accepted_at"):
            if user is None and existing_by_email is None and not get_setting("registration_enabled"):
                return redirect_google_login_error("registration_disabled")
            session["pending_google"] = {
                "google_sub": google_sub,
                "email": email,
                "name": name,
            }
            return redirect("/auth/google/consent")

        if not user.get("google_sub"):
            user = link_google_sub(user["id"], google_sub)

        if user.get("status", "active") != "active":
            record_auth_event(
                user["id"],
                "login_google",
                "failure",
                getattr(g, "request_id", None),
                "inactive_account",
            )
            return redirect_google_login_error("google_account")

        mark_login_success(user["id"])
        user = get_user_security_state(user["id"])
        establish_user_session(user)
        record_auth_event(
            user["id"],
            "login_google",
            "success",
            getattr(g, "request_id", None),
        )

        if admin_page_allowed(user["id"]):
            return redirect("/admin")

        return redirect("/")

    except Exception as oauth_error:

        _log_google_oauth_failure("token_or_identity", oauth_error)
        _clear_google_oauth_session()
        return redirect_google_login_error("google_failed")


# ==========================================================
# HOME
# ==========================================================

@app.route("/")
def home():

    if "user_id" not in session:
        return redirect("/login")

    return render_template(
        "index_v2.html",
        announcement=public_runtime_settings(),
    )


# ==========================================================
# NEW CHAT
# ==========================================================

@app.route("/new_chat", methods=["POST"])
def new_chat():

    try:

        user_id, auth_error = require_login()

        if auth_error:

            return auth_error

        limited = enforce_limit("new_chat_user", user_id)
        if limited:
            return limited

        session["conversation_id"] = create_conversation(user_id)

        return jsonify({
            "success": True
        })

    except Exception:
        print("NEW CHAT ERROR:", "Exception")
        return _generic_json_error()


# ==========================================================
# GET ALL CONVERSATIONS
# ==========================================================

@app.route("/conversations")
def conversations():
    try:
        user_id, auth_error = require_login()

        if auth_error:
            return auth_error

        data = get_all_conversations(user_id)

        result = []

        for row in data:
            result.append({
                "id": row[0],
                "title": row[1],
                "pinned": bool(row[2]) if len(row) > 2 else False,
                "tag": row[3] if len(row) > 3 else None
            })

        return jsonify(result)

    except Exception:
        print("CONVERSATIONS ERROR:", "Exception")
        return _generic_json_error()


# ==========================================================
# LOAD CONVERSATION
# ==========================================================

@app.route("/conversation/<int:conversation_id>")
def conversation(conversation_id):

    try:

        user_id, auth_error = require_login()

        if auth_error:

            return auth_error

        access_error = require_conversation_access(
            conversation_id,
            user_id
        )

        if access_error:

            return access_error

        session["conversation_id"] = conversation_id

        # Keep the established history read on this route, then enrich it with
        # stable IDs and the current user's private feedback state.
        load_messages(conversation_id)
        messages = load_message_records(conversation_id, user_id)

        result = []

        for message in messages:
            result.append({
                "id": message["id"],
                "role": message["role"],
                "content": message["message"],
                "feedback": message.get("rating")
                if message["role"] == "assistant"
                else None,
                "attachments": message.get("attachments", [])
                if message["role"] == "user"
                else [],
            })

        return jsonify(result)

    except Exception:
        print("CONVERSATION ERROR:", "Exception")
        return _generic_json_error()


# ==========================================================
# ASSISTANT RESPONSE FEEDBACK / REGENERATION
# ==========================================================

@app.route("/message_feedback", methods=["POST"])
def message_feedback():
    """Store only the signed-in user's rating for one owned assistant row."""
    try:
        user_id, auth_error = require_login()
        if auth_error:
            return auth_error

        limited = enforce_limit("feedback_user", user_id)
        if limited:
            return limited

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"error": "Invalid request."}), 400

        try:
            conversation_id = int(data.get("conversation_id"))
            assistant_message_id = int(data.get("assistant_message_id"))
        except (TypeError, ValueError):
            return jsonify({"error": "Message ID is required."}), 400

        rating = data.get("rating")
        if rating not in {"good", "bad"}:
            return jsonify({"error": "Invalid rating."}), 400

        saved, active_rating = set_assistant_message_feedback(
            user_id,
            conversation_id,
            assistant_message_id,
            rating,
        )
        if not saved:
            return jsonify({"error": "Forbidden"}), 403

        return jsonify({
            "assistant_message_id": assistant_message_id,
            "rating": active_rating,
        })
    except Exception as feedback_error:
        print("MESSAGE FEEDBACK ERROR:", type(feedback_error).__name__)
        return _generic_json_error()


@app.route("/regenerate_response", methods=["POST"])
def regenerate_response():
    """Replace an owned assistant response without adding a user history row."""
    assistant_message_id = None
    lock_acquired = False
    try:
        user_id, auth_error = require_login()
        if auth_error:
            return auth_error

        # Regeneration is the same expensive provider flow as /ask.
        limited = enforce_limit("ask_user", user_id)
        if limited:
            return limited

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"error": "Invalid request."}), 400

        try:
            conversation_id = int(data.get("conversation_id"))
            assistant_message_id = int(data.get("assistant_message_id"))
        except (TypeError, ValueError):
            return jsonify({"error": "Message ID is required."}), 400

        access_error = require_conversation_access(conversation_id, user_id)
        if access_error:
            return access_error

        context = get_regeneration_context(
            user_id,
            conversation_id,
            assistant_message_id,
        )
        if context is None:
            return jsonify({
                "error": "This response cannot be regenerated."
            }), 400

        lock_acquired = acquire_assistant_regeneration_lock(
            user_id,
            assistant_message_id,
        )
        if not lock_acquired:
            return jsonify({
                "error": "Response regeneration is already in progress."
            }), 409

        messages = build_chat_messages_before(
            conversation_id,
            assistant_message_id,
        )
        if not messages or messages[-1]["role"] != "user":
            return jsonify({
                "error": "This response cannot be regenerated."
            }), 400

        # Use the direct, stored preceding prompt exactly; old assistant text
        # is intentionally not sent to the provider.
        messages[-1]["content"] = (context["prompt"] or "")[:MAX_MESSAGE_CHARS]
        reply = complete_text(
            messages,
            temperature=0.3,
            max_tokens=MAX_TOKENS,
        )
        reply = ensure_final_user_facing_text(reply)

        if not replace_assistant_message(
            user_id,
            conversation_id,
            assistant_message_id,
            reply,
        ):
            return jsonify({
                "error": "This response is no longer available."
            }), 404

        return jsonify({
            "reply": reply,
            "assistant_message_id": assistant_message_id,
        })
    except (ProviderRateLimitError, ProviderOutputSafetyError) as provider_error:
        payload = {
            "error": "AI service is busy right now. Please try again shortly."
        }
        if isinstance(provider_error.retry_after, int):
            payload["retry_after"] = provider_error.retry_after
        response = jsonify(payload)
        if "retry_after" in payload:
            response.headers["Retry-After"] = str(payload["retry_after"])
        return response, 429
    except Exception as regenerate_error:
        log_ask_error(regenerate_error)
        return _generic_json_error()
    finally:
        if lock_acquired and assistant_message_id is not None:
            try:
                release_assistant_regeneration_lock(assistant_message_id)
            except Exception as release_error:
                print("REGENERATION LOCK RELEASE ERROR:", type(release_error).__name__)

# =====================================
# ASK AI
# =====================================

@app.route("/ask", methods=["POST"])
def ask():
    try:
        user_id, auth_error = require_login()
        if auth_error:
            limited = enforce_limit("ask_ip", client_ip())
            if limited:
                return limited
            return auth_error
        limited = enforce_limit("ask_user", user_id)
        if limited:
            return limited
        conversation_id = get_session_conversation_id(user_id)
        message = request.form.get("message", "").strip()

        try:
            attachments = request_attachments()
            message = validate_message_length(message)
        except AttachmentInputError as input_error:
            record_attachment_rejection(input_error.error_code)
            return attachment_validation_response(input_error)
        except ValueError as input_error:
            return jsonify({
                "error": str(input_error),
                "error_code": "invalid_message",
                "invalid_attachment_index": None,
                "invalid_attachment_name": None,
                "retryable": False,
            }), 400

        if not message and not attachments:
            return jsonify({"error": "Please enter a message or attach a file."}), 400

        conversation_id, user_message_id = persist_final_user_message_once(
            user_id,
            conversation_id,
            message,
            return_message_id=True,
        )
        save_message_attachments(user_message_id, attachments)

        if get_conversation_title(conversation_id) == "New Chat":
            update_conversation_title(
                conversation_id,
                message[:40] or "Attachments",
                user_id,
            )

        images = [attachment for attachment in attachments if attachment.kind == "image"]
        image_descriptions = describe_images(message, images)

        # Keep the established one-image vision response backward compatible;
        # mixed and multi-image requests produce one final text-model answer.
        documents = [attachment for attachment in attachments if attachment.kind == "document"]
        if len(images) == 1 and not documents:
            reply = image_descriptions[0]["text"]
        else:
            prompt = (
                build_attachment_context(message, attachments, image_descriptions)
                if attachments
                else message
            )
            prompt = append_search_context(prompt, message)
            messages = build_chat_messages(conversation_id)
            if messages and messages[-1]["role"] == "user":
                messages[-1]["content"] = prompt
            reply = complete_text(
                messages,
                temperature=0.3,
                max_tokens=MAX_TOKENS,
            )
            reply = ensure_final_user_facing_text(reply)

        conversation_id, assistant_message_id = persist_owned_message(
            user_id,
            conversation_id,
            "assistant",
            reply,
            return_message_id=True,
        )
        return jsonify({
            "reply": reply,
            "conversation_id": conversation_id,
            "user_message_id": user_message_id,
            "assistant_message_id": assistant_message_id,
            "attachments": [attachment.metadata() for attachment in attachments],
        })

    except (ProviderRateLimitError, ProviderOutputSafetyError) as provider_error:
        payload = {
            "error": "AI service is busy right now. Please try again shortly."
        }
        if isinstance(provider_error.retry_after, int):
            payload["retry_after"] = provider_error.retry_after

        response = jsonify(payload)
        if "retry_after" in payload:
            response.headers["Retry-After"] = str(payload["retry_after"])
        return response, 429

    except ProviderUnavailableError:
        return jsonify({
            "error": "AI service timed out or is unavailable. Please try again.",
            "error_code": "ai_service_unavailable",
            "retryable": True,
        }), 503

    except HTTPException:
        raise

    except Exception as error:
        log_ask_error(error)
        return _generic_json_error()

# ==========================================================
# RENAME CHAT
# ==========================================================

@app.route("/rename_chat", methods=["POST"])
def rename_chat():

    try:

        user_id, auth_error = require_login()

        if auth_error:

            return auth_error

        limited = enforce_limit("rename_user", user_id)
        if limited:
            return limited

        data = request.get_json(silent=True)

        if not isinstance(data, dict):

            return jsonify({

                "success": False,

                "error": "Invalid request."

            }), 400

        conversation_id = data.get("id")

        try:
            conversation_id = int(conversation_id)
        except (TypeError, ValueError):
            return jsonify({
                "success": False,
                "error": "Conversation ID is required."
            }), 400

        try:
            new_title = validate_chat_title(data.get("title", ""))
        except ValueError as title_error:
            return jsonify({
                "success": False,
                "error": str(title_error)
            }), 400

        access_error = require_conversation_access(
            conversation_id,
            user_id
        )

        if access_error:

            return access_error

        rename_conversation(

            conversation_id,

            new_title,

            user_id

        )

        return jsonify({

            "success": True

        })

    except Exception as rename_error:

        print("RENAME ERROR:", type(rename_error).__name__)

        return jsonify({

            "success": False,

            "error": "Something went wrong. Please try again."

        }), 500
    # ==========================================================
# PIN CHAT
# ==========================================================

@app.route("/pin_chat", methods=["POST"])
def pin_chat():

    try:

        user_id, auth_error = require_login()

        if auth_error:
            return auth_error

        limited = enforce_limit("pin_chat_user", user_id)

        if limited:
            return limited

        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "success": False,
                "error": "Invalid request."
            }), 400

        try:
            conversation_id = int(data.get("id"))
        except (TypeError, ValueError):
            return jsonify({
                "success": False,
                "error": "Conversation ID is required."
            }), 400

        pinned = bool(data.get("pinned", False))

        access_error = require_conversation_access(
            conversation_id,
            user_id
        )

        if access_error:
            return access_error

        updated = set_conversation_pinned(
            conversation_id,
            user_id,
            pinned
        )

        if not updated:
            return jsonify({
                "success": False,
                "error": "Conversation not found."
            }), 404

        return jsonify({
            "success": True,
            "pinned": pinned
        })

    except Exception as pin_error:

        print(
            "PIN ERROR:",
            type(pin_error).__name__
        )

        return jsonify({
            "success": False,
            "error": "Something went wrong. Please try again."
        }), 500


# ==========================================================
# TAG CHAT
# ==========================================================

@app.route("/tag_chat", methods=["POST"])
def tag_chat():

    try:

        user_id, auth_error = require_login()

        if auth_error:
            return auth_error

        limited = enforce_limit("tag_chat_user", user_id)

        if limited:
            return limited

        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "success": False,
                "error": "Invalid request."
            }), 400

        try:
            conversation_id = int(data.get("id"))
        except (TypeError, ValueError):
            return jsonify({
                "success": False,
                "error": "Conversation ID is required."
            }), 400

        try:
            tag = validate_chat_tag(
                data.get("tag", "")
            )
        except ValueError as tag_error:

            return jsonify({
                "success": False,
                "error": str(tag_error)
            }), 400

        access_error = require_conversation_access(
            conversation_id,
            user_id
        )

        if access_error:
            return access_error

        updated = set_conversation_tag(
            conversation_id,
            user_id,
            tag
        )

        if not updated:
            return jsonify({
                "success": False,
                "error": "Conversation not found."
            }), 404

        return jsonify({
            "success": True,
            "tag": tag
        })

    except Exception as tag_error:

        print(
            "TAG ERROR:",
            type(tag_error).__name__
        )

        return jsonify({
            "success": False,
            "error": "Something went wrong. Please try again."
        }), 500


# ==========================================================
# DELETE CHAT
# ==========================================================

@app.route("/delete_chat", methods=["POST"])
def delete_chat():

    try:

        user_id, auth_error = require_login()

        if auth_error:

            return auth_error

        limited = enforce_limit("delete_chat_user", user_id)
        if limited:
            return limited

        data = request.get_json(silent=True)

        if not isinstance(data, dict):

            return jsonify({
                "success": False,
                "error": "Invalid request."
            }), 400

        try:
            conversation_id = int(data.get("id"))
        except (TypeError, ValueError):
            return jsonify({
                "success": False,
                "error": "Conversation ID is required."
            }), 400

        access_error = require_conversation_access(
            conversation_id,
            user_id
        )

        if access_error:

            return access_error

        deleted = delete_conversation(
            conversation_id,
            user_id
        )

        if not deleted:

            return jsonify({
                "error": "Forbidden"
            }), 403

        if session.get("conversation_id") == conversation_id:

            session.pop("conversation_id", None)
            session["conversation_id"] = get_session_conversation_id(
                user_id
            )

        return jsonify({
            "success": True
        })

    except Exception as delete_error:

        print("DELETE CHAT ERROR:", type(delete_error).__name__)

        return jsonify({
            "success": False,
            "error": "Something went wrong. Please try again."
        }), 500


# ==========================================================
# RUN APP
# ==========================================================

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=os.getenv("FLASK_DEBUG", "").lower() in ("1", "true", "yes"),
    )
