from flask import (
    Blueprint,
    render_template,
    jsonify,
    session,
    redirect
)

chat = Blueprint(
    "chat",
    __name__
)


# ==========================================================
# HOME
# ==========================================================

@chat.route("/")
def home():

    if "user_id" not in session:
        return redirect("/login")

    return render_template("index_v2.html")


# ==========================================================
# HEALTH
# ==========================================================

@chat.route("/health")
def health():

    return jsonify({
        "status": "ok",
        "service": "chat"
    })


# ==========================================================
# NEW CHAT
# ==========================================================

@chat.route("/new_chat", methods=["POST"])
def new_chat():

    return jsonify({
        "success": True,
        "message": "Blueprint Connected"
    })


# ==========================================================
# CONVERSATIONS
# ==========================================================

@chat.route("/conversations")
def conversations():

    return jsonify([])


# ==========================================================
# LOAD CONVERSATION
# ==========================================================

@chat.route("/conversation/<int:conversation_id>")
def load_conversation(conversation_id):

    return jsonify([])


# ==========================================================
# CHAT STATUS
# ==========================================================

@chat.route("/chat/status")
def chat_status():

    return jsonify({
        "status": "online",
        "version": "2.0",
        "service": "chat"
    })