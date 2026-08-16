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


def _require_admin_api():
    user_id = session.get("user_id")
    if not user_id:
        return None, (jsonify({
            "error": "Unauthorized"
        }), 401)
    if get_user_role(user_id) != "admin":
        return None, (jsonify({
            "error": "Forbidden"
        }), 403)
    return user_id, None
# ==========================================================
# ADMIN PAGE
# ==========================================================

@admin.route("/admin")
def admin_dashboard():

    user_id = session.get("user_id")

    if not user_id:

        return redirect("/login")

    if get_user_role(user_id) != "admin":

        return redirect("/")

    return render_template("admin.html")


# ==========================================================
# ADMIN STATS
# ==========================================================

@admin.route("/admin/stats")
def admin_stats():

    _user_id, auth_error = _require_admin_api()

    if auth_error:

        return auth_error

    stats = get_dashboard_stats()

    return jsonify(stats)
# ==========================================================
# GET ALL USERS
# ==========================================================

@admin.route("/admin/users")
def admin_users():

    _user_id, auth_error = _require_admin_api()

    if auth_error:

        return auth_error

    users = get_all_users()

    return jsonify(users)


# ==========================================================
# DELETE USER
# ==========================================================

@admin.route("/admin/delete_user", methods=["POST"])
def admin_delete_user():

    admin_id, auth_error = _require_admin_api()

    if auth_error:

        if auth_error[1] == 401:
            return jsonify({
                "success": False,
                "error": "Unauthorized"
            }), 401
        return jsonify({
            "success": False,
            "error": "Forbidden"
        }), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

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

    if user_id == admin_id:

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