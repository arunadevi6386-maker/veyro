from flask import Blueprint, render_template, request, jsonify, session, redirect

from database import (
    user_exists,
    create_user,
    login_user,
    get_user
)

auth = Blueprint("auth", __name__)
@auth.route("/login")
def login_page():

    if "user_id" in session:
        return redirect("/")

    return render_template("login.html")
@auth.route("/register")
def register_page():

    if "user_id" in session:
        return redirect("/")

    return render_template("register.html")
@auth.route("/logout")
def logout():

    session.clear()

    return redirect("/login")
@auth.route("/register", methods=["POST"])
def register():

    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "").strip()

    if not username or not email or not password:

        return jsonify({
            "success": False,
            "error": "All fields are required."
        })

    if user_exists(email):

        return jsonify({
            "success": False,
            "error": "Email already exists."
        })

    create_user(
        username,
        email,
        password
    )

    return jsonify({
        "success": True,
        "message": "Account created successfully."
    })
@auth.route("/login", methods=["POST"])
def login():

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "").strip()

    user = login_user(
        email,
        password
    )

    if user is None:

        return jsonify({
            "success": False,
            "error": "Invalid email or password."
        })

    session["user_id"] = user["id"]
    session["role"] = user["role"]

    return jsonify({
        "success": True,
        "redirect": "/"
    })
@auth.route("/me")
def me():

    if "user_id" not in session:

        return jsonify({
            "logged_in": False
        })

    user = get_user(session["user_id"])

    return jsonify({
        "logged_in": True,
        "user": user
    })