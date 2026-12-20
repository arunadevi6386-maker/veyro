"""Bounded sequential execution engine for declarative Veyro workflows."""

from __future__ import annotations

import re

from .registry import ACTION_REGISTRY, ICON_IDS


MAX_ACTIONS = 12
MAX_INPUT_CHARS = 20_000
MAX_CONFIG_CHARS = 4_000
MAX_NAME_CHARS = 80
MAX_DESCRIPTION_CHARS = 240
ACTION_ID_RE = re.compile(r"^[a-z][a-z0-9_-]{0,39}$")
SAFE_DESTINATIONS = {
    "chat": "/",
    "voice": "/?feature=voice",
    "images": "/?feature=images",
    "settings": "/?feature=settings",
}


class WorkflowValidationError(ValueError):
    def __init__(self, message, code="invalid_workflow"):
        super().__init__(message)
        self.message = message
        self.code = code


class WorkflowExecutionError(RuntimeError):
    def __init__(self, message, code="execution_failed", *, step_id=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.step_id = step_id


class WorkflowCancelled(WorkflowExecutionError):
    def __init__(self):
        super().__init__("Shortcut cancelled.", "cancelled")


def _bounded_text(value, label, maximum, *, required=False):
    if not isinstance(value, str):
        raise WorkflowValidationError(f"{label} must be text.")
    value = value.strip()
    if required and not value:
        raise WorkflowValidationError(f"{label} is required.")
    if len(value) > maximum:
        raise WorkflowValidationError(f"{label} is too long.")
    return value


def validate_shortcut_payload(payload):
    if not isinstance(payload, dict):
        raise WorkflowValidationError("Shortcut data must be an object.")
    name = _bounded_text(payload.get("name", ""), "Name", MAX_NAME_CHARS, required=True)
    description = _bounded_text(payload.get("description", ""), "Description", MAX_DESCRIPTION_CHARS)
    icon = str(payload.get("icon", "sparkles"))
    if icon not in ICON_IDS:
        raise WorkflowValidationError("Choose a supported shortcut icon.")
    actions = validate_workflow(payload.get("actions"))
    return {"name": name, "description": description, "icon": icon, "actions": actions}


def validate_workflow(actions):
    if not isinstance(actions, list) or not actions:
        raise WorkflowValidationError("Add at least one action.")
    if len(actions) > MAX_ACTIONS:
        raise WorkflowValidationError(f"Shortcuts support up to {MAX_ACTIONS} actions.")
    validated = []
    prior_ids = set()
    for index, raw in enumerate(actions):
        if not isinstance(raw, dict):
            raise WorkflowValidationError(f"Action {index + 1} must be an object.")
        action_type = str(raw.get("type", ""))
        if action_type not in ACTION_REGISTRY:
            raise WorkflowValidationError(f"Action {index + 1} uses an unsupported type.")
        action_id = str(raw.get("id") or f"step_{index + 1}")
        if not ACTION_ID_RE.fullmatch(action_id) or action_id in prior_ids:
            raise WorkflowValidationError(f"Action {index + 1} has an invalid or duplicate ID.")
        config = raw.get("config", {})
        if not isinstance(config, dict):
            raise WorkflowValidationError(f"Action {index + 1} configuration must be an object.")
        clean_config = _validate_config(action_type, config, index)
        source = "previous"
        input_config = raw.get("input", {})
        if input_config is not None:
            if not isinstance(input_config, dict):
                raise WorkflowValidationError(f"Action {index + 1} input reference is invalid.")
            source = str(input_config.get("source", "previous"))
        if source not in {"previous", "input"}:
            if not source.startswith("action:") or source[7:] not in prior_ids:
                raise WorkflowValidationError(f"Action {index + 1} references unavailable output.")
        validated.append({"id": action_id, "type": action_type, "config": clean_config, "input": {"source": source}})
        prior_ids.add(action_id)
    return validated


def _validate_config(action_type, config, index):
    clean = {}
    for key, value in config.items():
        if key not in {"instruction", "system", "operation", "message", "destination", "title"}:
            continue
        clean[key] = _bounded_text(str(value), f"Action {index + 1} {key}", MAX_CONFIG_CHARS)
    if action_type == "compose_prompt" and not clean.get("instruction"):
        raise WorkflowValidationError(f"Action {index + 1} needs an instruction.")
    if action_type == "transform_text" and clean.get("operation") not in {"trim", "uppercase", "lowercase", "title_case", "bullet_lines"}:
        raise WorkflowValidationError(f"Action {index + 1} has an unsupported transformation.")
    if action_type == "confirm" and not clean.get("message"):
        raise WorkflowValidationError(f"Action {index + 1} needs a confirmation message.")
    if action_type == "open_feature" and clean.get("destination") not in SAFE_DESTINATIONS:
        raise WorkflowValidationError(f"Action {index + 1} has an unsupported destination.")
    return clean


def _resolve_input(action, initial_input, previous, outputs):
    source = action["input"]["source"]
    if source == "input":
        return initial_input
    if source == "previous":
        return previous
    return outputs[source[7:]]


def _transform(value, operation):
    if operation == "trim":
        return value.strip()
    if operation == "uppercase":
        return value.upper()
    if operation == "lowercase":
        return value.lower()
    if operation == "title_case":
        return value.title()
    if operation == "bullet_lines":
        return "\n".join(f"• {line.strip()}" for line in value.splitlines() if line.strip())
    raise WorkflowExecutionError("Unsupported text transformation.", "invalid_action_parameter")


def execute_workflow(actions, input_text, *, ai_executor, confirmed=False, cancel_check=None):
    actions = validate_workflow(actions)
    input_text = _bounded_text(input_text, "Input", MAX_INPUT_CHARS, required=True)
    outputs = {}
    previous = input_text
    steps = []
    result_title = "Result"
    open_url = None
    for position, action in enumerate(actions, start=1):
        if cancel_check and cancel_check():
            raise WorkflowCancelled()
        step_input = _resolve_input(action, input_text, previous, outputs)
        action_type = action["type"]
        config = action["config"]
        try:
            if action_type == "accept_text":
                output = input_text
            elif action_type == "compose_prompt":
                output = f"{config['instruction']}\n\n{step_input}".strip()
            elif action_type == "ask_ai":
                output = ai_executor(step_input, system=config.get("system", ""))
                if not isinstance(output, str) or not output.strip():
                    raise WorkflowExecutionError("Veyro AI returned an empty result.", "empty_ai_result")
                output = output.strip()
            elif action_type == "transform_text":
                output = _transform(step_input, config["operation"])
            elif action_type == "confirm":
                if not confirmed:
                    raise WorkflowExecutionError(config["message"], "confirmation_required", step_id=action["id"])
                output = step_input
            elif action_type == "open_feature":
                open_url = SAFE_DESTINATIONS[config["destination"]]
                output = step_input
            elif action_type == "display_result":
                result_title = config.get("title") or "Result"
                output = step_input
            else:  # validation makes this unreachable
                raise WorkflowExecutionError("Unsupported shortcut action.", "unsupported_action")
        except WorkflowExecutionError:
            raise
        except Exception as error:
            raise WorkflowExecutionError(
                "This shortcut could not complete that action.",
                "action_failed",
                step_id=action["id"],
            ) from error
        outputs[action["id"]] = output
        previous = output
        steps.append({
            "id": action["id"],
            "type": action_type,
            "position": position,
            "status": "completed",
        })
    return {
        "title": result_title,
        "output": previous,
        "open_url": open_url,
        "steps": steps,
        "action_count": len(actions),
    }
