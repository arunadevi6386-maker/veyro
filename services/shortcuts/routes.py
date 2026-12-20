"""HTTP surface for the isolated Veyro Shortcuts workspace."""

from __future__ import annotations

import re
import secrets

from flask import Blueprint, current_app, jsonify, redirect, render_template, request, session

from .engine import (
    WorkflowCancelled,
    WorkflowExecutionError,
    WorkflowValidationError,
    execute_workflow,
    validate_shortcut_payload,
)
from .registry import ACTION_REGISTRY, CATEGORIES, get_template, public_templates
from .repository import (
    cancel_run,
    create_run,
    create_shortcut,
    delete_shortcut,
    duplicate_shortcut,
    favorite_ids,
    get_shortcut,
    list_shortcuts,
    run_status,
    set_favorite,
    update_run,
    update_shortcut,
)


RUN_TOKEN_RE = re.compile(r"^run_[A-Za-z0-9_-]{12,90}$")


def _user_id():
    return session.get("user_id")


def _unauthorized():
    return jsonify({"error": "Unauthorized", "error_code": "unauthorized"}), 401


def _json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise WorkflowValidationError("Request data must be an object.", "invalid_request")
    return data


def _shortcut_id(value):
    try:
        result = int(value)
    except (TypeError, ValueError) as error:
        raise WorkflowValidationError("Shortcut ID is invalid.", "invalid_shortcut_id") from error
    if result <= 0:
        raise WorkflowValidationError("Shortcut ID is invalid.", "invalid_shortcut_id")
    return result


def create_shortcuts_blueprint(ai_executor):
    shortcuts = Blueprint("shortcuts", __name__)

    @shortcuts.record_once
    def register_executor(state):
        state.app.extensions["shortcuts_ai_executor"] = ai_executor

    @shortcuts.errorhandler(WorkflowValidationError)
    def validation_error(error):
        return jsonify({"error": error.message, "error_code": error.code}), 400

    @shortcuts.get("/shortcuts")
    def shortcuts_page():
        if not _user_id():
            return redirect("/login")
        return render_template("shortcuts.html")

    @shortcuts.get("/api/shortcuts/bootstrap")
    def bootstrap():
        user_id = _user_id()
        if not user_id:
            return _unauthorized()
        templates = public_templates()
        favorites = set(favorite_ids(user_id))
        for template in templates:
            template["favorite"] = template["id"] in favorites
        return jsonify({
            "templates": templates,
            "shortcuts": list_shortcuts(user_id),
            "categories": list(CATEGORIES),
            "actions": ACTION_REGISTRY,
            "limits": {"max_actions": 12, "max_input_chars": 20000},
        })

    @shortcuts.get("/api/shortcuts")
    def owned_shortcuts():
        user_id = _user_id()
        if not user_id:
            return _unauthorized()
        return jsonify({"shortcuts": list_shortcuts(user_id)})

    @shortcuts.post("/api/shortcuts")
    def create_owned_shortcut():
        user_id = _user_id()
        if not user_id:
            return _unauthorized()
        data = _json_body()
        payload = validate_shortcut_payload(data)
        source_template_id = data.get("source_template_id")
        if source_template_id is not None and not get_template(source_template_id):
            raise WorkflowValidationError("Source template was not found.", "template_not_found")
        created = create_shortcut(user_id, **payload, source_template_id=source_template_id)
        return jsonify({"shortcut": created}), 201

    @shortcuts.get("/api/shortcuts/<shortcut_id>")
    def read_owned_shortcut(shortcut_id):
        user_id = _user_id()
        if not user_id:
            return _unauthorized()
        shortcut = get_shortcut(user_id, _shortcut_id(shortcut_id))
        if not shortcut:
            return jsonify({"error": "Shortcut not found.", "error_code": "not_found"}), 404
        return jsonify({"shortcut": shortcut})

    @shortcuts.patch("/api/shortcuts/<shortcut_id>")
    def update_owned_shortcut(shortcut_id):
        user_id = _user_id()
        if not user_id:
            return _unauthorized()
        payload = validate_shortcut_payload(_json_body())
        updated = update_shortcut(user_id, _shortcut_id(shortcut_id), **payload)
        if not updated:
            return jsonify({"error": "Shortcut not found.", "error_code": "not_found"}), 404
        return jsonify({"shortcut": updated})

    @shortcuts.delete("/api/shortcuts/<shortcut_id>")
    def delete_owned_shortcut(shortcut_id):
        user_id = _user_id()
        if not user_id:
            return _unauthorized()
        if not delete_shortcut(user_id, _shortcut_id(shortcut_id)):
            return jsonify({"error": "Shortcut not found.", "error_code": "not_found"}), 404
        return jsonify({"success": True})

    @shortcuts.post("/api/shortcuts/<shortcut_id>/duplicate")
    def duplicate_owned_shortcut(shortcut_id):
        user_id = _user_id()
        if not user_id:
            return _unauthorized()
        created = duplicate_shortcut(user_id, _shortcut_id(shortcut_id))
        if not created:
            return jsonify({"error": "Shortcut not found.", "error_code": "not_found"}), 404
        return jsonify({"shortcut": created}), 201

    @shortcuts.post("/api/shortcuts/templates/<template_id>/save")
    def save_template(template_id):
        user_id = _user_id()
        if not user_id:
            return _unauthorized()
        template = get_template(template_id)
        if not template:
            return jsonify({"error": "Template not found.", "error_code": "template_not_found"}), 404
        if template["availability"] != "available":
            return jsonify({"error": template["availability_note"], "error_code": "integration_required"}), 409
        created = create_shortcut(
            user_id,
            template["name"],
            template["description"],
            template["icon"],
            template["actions"],
            template["id"],
        )
        return jsonify({"shortcut": created}), 201

    @shortcuts.put("/api/shortcuts/favorites/<template_id>")
    def favorite_template(template_id):
        user_id = _user_id()
        if not user_id:
            return _unauthorized()
        if not get_template(template_id):
            return jsonify({"error": "Template not found.", "error_code": "template_not_found"}), 404
        favorite = bool(_json_body().get("favorite"))
        set_favorite(user_id, template_id, favorite)
        return jsonify({"template_id": template_id, "favorite": favorite})

    @shortcuts.post("/api/shortcuts/run")
    def run_shortcut():
        user_id = _user_id()
        if not user_id:
            return _unauthorized()
        data = _json_body()
        target_type = data.get("target_type")
        target_id = data.get("target_id")
        input_text = data.get("input", "")
        confirmed = data.get("confirmed") is True
        run_token = str(data.get("run_token") or f"run_{secrets.token_urlsafe(18)}")
        if not RUN_TOKEN_RE.fullmatch(run_token):
            raise WorkflowValidationError("Run token is invalid.", "invalid_run_token")

        shortcut_id = None
        template_id = None
        if target_type == "template":
            template = get_template(target_id)
            if not template:
                return jsonify({"error": "Template not found.", "error_code": "template_not_found"}), 404
            if template["availability"] != "available":
                return jsonify({"error": template["availability_note"], "error_code": "integration_required"}), 409
            actions = template["actions"]
            template_id = template["id"]
        elif target_type == "shortcut":
            shortcut_id = _shortcut_id(target_id)
            shortcut = get_shortcut(user_id, shortcut_id)
            if not shortcut:
                return jsonify({"error": "Shortcut not found.", "error_code": "not_found"}), 404
            actions = shortcut["actions"]
        else:
            raise WorkflowValidationError("Choose a template or one of your shortcuts.", "invalid_target")

        if not create_run(
            user_id, run_token, {"input": input_text}, shortcut_id=shortcut_id, template_id=template_id
        ):
            existing = run_status(user_id, run_token)
            return jsonify({
                "error": "This shortcut run was already started.",
                "error_code": "duplicate_run",
                "run": existing,
            }), 409

        def is_cancelled():
            current = run_status(user_id, run_token)
            return current is not None and current["status"] == "cancel_requested"

        try:
            result = execute_workflow(
                actions,
                input_text,
                ai_executor=current_app.extensions["shortcuts_ai_executor"],
                confirmed=confirmed,
                cancel_check=is_cancelled,
            )
        except WorkflowCancelled as error:
            update_run(user_id, run_token, "cancelled", error_code=error.code)
            return jsonify({"error": error.message, "error_code": error.code, "run_token": run_token}), 409
        except WorkflowExecutionError as error:
            update_run(
                user_id,
                run_token,
                "needs_confirmation" if error.code == "confirmation_required" else "failed",
                result={"step_id": error.step_id} if error.step_id else None,
                error_code=error.code,
            )
            status = 409 if error.code == "confirmation_required" else 422
            return jsonify({
                "error": error.message,
                "error_code": error.code,
                "step_id": error.step_id,
                "run_token": run_token,
            }), status
        update_run(user_id, run_token, "completed", result=result)
        return jsonify({"run_token": run_token, "status": "completed", "result": result})

    @shortcuts.post("/api/shortcuts/runs/<run_token>/cancel")
    def cancel_shortcut_run(run_token):
        user_id = _user_id()
        if not user_id:
            return _unauthorized()
        if not RUN_TOKEN_RE.fullmatch(run_token):
            raise WorkflowValidationError("Run token is invalid.", "invalid_run_token")
        if not cancel_run(user_id, run_token):
            return jsonify({"error": "Running shortcut not found.", "error_code": "not_running"}), 404
        return jsonify({"run_token": run_token, "status": "cancel_requested"}), 202

    @shortcuts.get("/api/shortcuts/runs/<run_token>")
    def shortcut_run_status(run_token):
        user_id = _user_id()
        if not user_id:
            return _unauthorized()
        if not RUN_TOKEN_RE.fullmatch(run_token):
            raise WorkflowValidationError("Run token is invalid.", "invalid_run_token")
        current = run_status(user_id, run_token)
        if not current:
            return jsonify({"error": "Shortcut run not found.", "error_code": "not_found"}), 404
        return jsonify({"run": current})

    return shortcuts
