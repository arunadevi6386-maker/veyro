from flask import (
    Blueprint,
    render_template,
    jsonify,
    session,
    redirect,
    request
)

from database import (
    get_all_users,
    delete_user,
    get_dashboard_stats,
    count_admins,
    get_user_role
)

admin = Blueprint(
    "admin",
    __name__
)
# ==========================================================
# ADMIN PAGE
# ==========================================================

@admin.route("/admin")
def admin_dashboard():

    if "user_id" not in session:

        return redirect("/login")

    if session.get("role") != "admin":

        return redirect("/")

    return render_template("admin.html")


# ==========================================================
# ADMIN STATS
# ==========================================================

@admin.route("/admin/stats")
def admin_stats():

    if "user_id" not in session:

        return jsonify({
            "error": "Unauthorized"
        }), 401

    if session.get("role") != "admin":

        return jsonify({
            "error": "Forbidden"
        }), 403

    stats = get_dashboard_stats()

    return jsonify(stats)
# ==========================================================
# GET ALL USERS
# ==========================================================

@admin.route("/admin/users")
def admin_users():

    if "user_id" not in session:

        return jsonify({
            "error": "Unauthorized"
        }), 401

    if session.get("role") != "admin":

        return jsonify({
            "error": "Forbidden"
        }), 403

    users = get_all_users()

    return jsonify(users)


# ==========================================================
# DELETE USER
# ==========================================================

@admin.route("/admin/delete_user", methods=["POST"])
def admin_delete_user():

    if "user_id" not in session:

        return jsonify({
            "success": False,
            "error": "Unauthorized"
        }), 401

    if session.get("role") != "admin":

        return jsonify({
            "success": False,
            "error": "Forbidden"
        }), 403

    data = request.get_json()

    if not data:

        return jsonify({
            "success": False,
            "error": "Invalid request"
        }), 400

    user_id = data.get("id")

    if not user_id:

        return jsonify({
            "success": False,
            "error": "User ID required"
        }), 400

    try:

        user_id = int(user_id)

    except (TypeError, ValueError):

        return jsonify({
            "success": False,
            "error": "Invalid user ID"
        }), 400

    if user_id == session.get("user_id"):

        return jsonify({
            "success": False,
            "error": "You cannot delete your own account."
        }), 400

    target_role = get_user_role(user_id)

    if target_role is None:

        return jsonify({
            "success": False,
            "error": "User not found."
        }), 404

    if target_role == "admin" and count_admins() <= 1:

        return jsonify({
            "success": False,
            "error": "Cannot delete the last admin account."
        }), 400

    delete_user(user_id)

    return jsonify({
        "success": True
    })