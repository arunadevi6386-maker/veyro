"""Validation for the conversation renderer's fenced response components."""

import json
import math
import re
from decimal import Decimal, InvalidOperation, localcontext
from services.response_tools import validate_tool


MAX_COMPONENT_CHARS = 12_000
MAX_POINTS = 24
IDENTIFIER = re.compile(r"[a-z][a-z0-9_-]{0,31}")
ICONS = frozenset({
    "info", "note", "tip", "warning", "error", "success", "important", "code",
    "file", "calendar", "clock", "settings", "security", "search", "download",
    "check", "database", "cloud", "chart", "education", "navigation",
})
FENCES = frozenset({"veyro", "veyro-ui", "rich-response", "chart", "veyro-chart"})
DIRECT_COMPONENT_FENCES = frozenset({"calculator", "form", "preview", "table", "diagram"})
OPEN_FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})\s*([^\s`~]*)[^\n]*$")
NUMERIC_TOKEN = re.compile(
    r"(?<![\w.])[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d{1,3})?(?![\w]|\.\d)"
)


def _string(value, size, *, required=False):
    if not isinstance(value, str) or len(value) > size or (required and not value.strip()):
        raise ValueError("Invalid component text.")
    return value.strip()


def _number(value):
    if type(value) not in (int, float) or abs(value) > 1e15 or not math.isfinite(value):
        raise ValueError("Invalid chart number.")
    return value


def _options(value, images=()):
    mode = value.get("mode")
    options = value.get("options")
    if mode not in ("single", "multiple") or not isinstance(options, list) or not 2 <= len(options) <= 12:
        raise ValueError("Invalid option group.")
    entries = []
    for entry in options:
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or not IDENTIFIER.fullmatch(entry["id"]):
            raise ValueError("Invalid option identifier.")
        icon = entry.get("icon", "")
        if not isinstance(icon, str) or (icon and icon not in ICONS):
            icon = "info"
        entries.append({
            "id": entry["id"],
            "label": _string(entry.get("label"), 90, required=True),
            "description": _string(entry.get("description", ""), 240),
            "icon": icon,
        })
        image = entry.get('image')
        if type(image) is int and 1 <= image <= len(images):
            entries[-1]['attachment_id'] = images[image-1]
        elif entry.get('attachment_id') in images:
            entries[-1]['attachment_id'] = entry['attachment_id']
    if len({entry["id"] for entry in entries}) != len(entries):
        raise ValueError("Duplicate option identifier.")
    result = {"version": 1, "type": "options", "title": _string(value.get("title"), 140, required=True),
              "mode": mode, "options": entries}
    if value.get('custom_input') is True:
        result['custom_input'] = True
    if value.get('submit_label') in ('Next', 'Continue', 'Submit'):
        result['submit_label'] = value['submit_label']
    return result


def _chart(value, kind, evidence):
    labels = value.get("labels")
    series = value.get("series")
    if not isinstance(labels, list) or not 1 <= len(labels) <= MAX_POINTS:
        raise ValueError("Invalid chart labels.")
    labels = [_string(label, 80, required=True) for label in labels]
    if series is None:
        series = [{"name": "", "values": value.get("values")}]
    if not isinstance(series, list) or not 1 <= len(series) <= 4:
        raise ValueError("Invalid chart series.")
    data_kind = value.get("data_kind", "factual")
    if data_kind not in ("factual", "illustrative"):
        raise ValueError("Invalid chart provenance.")
    result_series = []
    for entry in series:
        values = entry.get("values") if isinstance(entry, dict) else None
        if not isinstance(values, list) or len(values) != len(labels):
            raise ValueError("Chart dimensions differ.")
        values = [_number(item) for item in values]
        if data_kind == "factual":
            calculations = entry.get("calculations", [None] * len(values))
            if not isinstance(calculations, list) or len(calculations) != len(values):
                raise ValueError("Invalid chart calculation list.")
            for item, calculation in zip(values, calculations):
                if Decimal(str(item)) not in evidence and not _verified_calculation(item, calculation, evidence):
                    raise ValueError("Chart values could not be grounded in the conversation or sources.")
        result_series.append({
            "name": _string(entry.get("name", ""), 80, required=len(series) > 1),
            "values": values,
        })
    if kind in ("pie", "doughnut") and (
        len(series) != 1 or min(result_series[0]["values"]) < 0 or sum(result_series[0]["values"]) <= 0
    ):
        raise ValueError("A distribution needs one non-negative series with a positive total.")
    return {
        "version": 1, "type": "chart", "chart_type": kind, "labels": labels,
        "title": _string(value.get("title", "Data chart"), 120, required=True),
        "unit": _string(value.get("unit", ""), 32), "data_kind": data_kind,
        "series": result_series,
    }


def _verified_calculation(value, calculation, evidence):
    if not isinstance(calculation, dict):
        return False
    operation = calculation.get("operation")
    numbers = calculation.get("operands")
    if not isinstance(numbers, list) or not 2 <= len(numbers) <= 24:
        return False
    operands = [Decimal(str(_number(number))) for number in numbers]
    if any(operand not in evidence for operand in operands):
        return False
    with localcontext() as context:
        context.prec = 50
        if operation == "sum":
            result = sum(operands)
        elif operation == "difference" and len(operands) == 2:
            result = operands[0] - operands[1]
        elif operation == "mean":
            result = sum(operands) / len(operands)
        else:
            return False
        return Decimal(str(value)) == result


def _visual(value, images):
    kind = value.get("kind")
    caption = _string(value.get("caption", ""), 220)
    if kind == "icon" and isinstance(value.get("icon"), str) and value["icon"] in ICONS and caption:
        return {"version": 1, "type": "visual", "kind": kind, "icon": value["icon"], "caption": caption}
    if kind == "image":
        image = value.get("image")
        if value.get('attachment_id') in images:
            image = images.index(value['attachment_id']) + 1
        if type(image) is int and 1 <= image <= len(images):
            return {"version": 1, "type": "visual", "kind": kind, "attachment_id": images[image - 1],
                    "caption": caption, "alt": _string(value.get("alt"), 220, required=True)}
    raise ValueError("Unsupported visual.")


def _fenced_parts(text):
    """Yield complete top-level blocks and ordinary lines without interpreting code examples."""
    lines = text.splitlines(keepends=True)
    index = 0
    while index < len(lines):
        line = lines[index]
        fence = OPEN_FENCE.fullmatch(line.rstrip("\r\n"))
        index += 1
        if not fence:
            yield None, line, None
            continue
        marker, label = fence.groups()
        closing = re.compile(r"^\s{0,3}" + re.escape(marker[0]) + "{" + str(len(marker)) + r",}\s*$")
        start = index
        while index < len(lines) and not closing.fullmatch(lines[index].rstrip("\r\n")):
            index += 1
        complete = index < len(lines)
        body = "".join(lines[start:index]) if complete else None
        index += complete
        yield label.lower() if marker == "```" else "", line + "".join(lines[start:index]), body


def validate_response_components(text, *, evidence_text="", images=()):
    """Keep Markdown intact and canonicalize bounded interactive, visual and chart blocks."""
    evidence = set()
    pieces = []
    count = 0
    seen_options = False
    for label, original, body in _fenced_parts(text):
        if label not in FENCES and label not in DIRECT_COMPONENT_FENCES and label != "json":
            pieces.append(original)
            continue
        try:
            if body is None or len(body) > MAX_COMPONENT_CHARS:
                raise ValueError("Invalid component block.")
            value = json.loads(body)
            if not isinstance(value, dict):
                raise ValueError("Invalid component.")
            kind = value.get("type")
            # Some otherwise capable providers emit a direct component fence
            # (```calculator) or a JSON fence instead of the documented
            # ```veyro wrapper.  Canonicalize only recognized component kinds;
            # arbitrary JSON/code examples remain untouched below.
            if label == "json" and kind not in DIRECT_COMPONENT_FENCES and kind != "media_search":
                pieces.append(original)
                continue
            if label in DIRECT_COMPONENT_FENCES and kind != label:
                kind = label
                value = dict(value)
                value["type"] = kind
            elif label == "json" and kind in DIRECT_COMPONENT_FENCES:
                # Keep the declared tool kind while treating the JSON fence as
                # a provider formatting variant.
                value = dict(value)
            if label not in {"chart", "veyro-chart"} and label not in DIRECT_COMPONENT_FENCES and not (label == "json" and (kind == "media_search" or kind in DIRECT_COMPONENT_FENCES)):
                if type(value.get("version")) is not int or value["version"] != 1:
                    raise ValueError("Unsupported component version.")
            if kind == "options" and label in {"veyro", "veyro-ui", "rich-response"}:
                if seen_options:
                    raise ValueError("Only one option group is supported per answer.")
                result = _options(value, images)
                seen_options = True
            elif kind == "visual" and label in {"veyro", "veyro-ui", "rich-response"}:
                result = _visual(value, images)
            elif kind == "chart" or label in {"chart", "veyro-chart"}:
                chart_type = value.get("chart_type", "bar") if kind == "chart" else kind
                if chart_type not in ("bar", "line", "pie", "doughnut", "progress", "scatter"):
                    raise ValueError("Unsupported chart type.")
                if not evidence:
                    for match in NUMERIC_TOKEN.finditer(evidence_text[-100_000:]):
                        try:
                            evidence.add(Decimal(match.group().replace(",", "")))
                        except InvalidOperation:
                            continue
                result = _chart(value, chart_type, evidence)
                if chart_type == 'scatter':
                    x_values = value.get('x_values')
                    if not isinstance(x_values, list) or len(x_values) != len(result['labels']):
                        raise ValueError('Scatter charts require matching numeric x values.')
                    result['x_values'] = [_number(n) for n in x_values]
                    if result['data_kind'] == 'factual' and any(Decimal(str(n)) not in evidence for n in result['x_values']):
                        raise ValueError('Ungrounded x values.')
                    result['x_unit'] = _string(value.get('x_unit', ''), 32)
            elif kind in ('calculator', 'form', 'preview', 'table', 'diagram'):
                result = validate_tool(value)
                if kind == 'table' and result['data_kind'] == 'factual':
                    grounded = {Decimal(m.group().replace(',', '')) for m in NUMERIC_TOKEN.finditer(evidence_text[-100_000:])}
                    for row in result['rows']:
                        for cell in row:
                            if type(cell) in (int, float) and Decimal(str(cell)) not in grounded:
                                raise ValueError('Table numbers must match supplied data or sources.')
                if kind == 'form':
                    if seen_options: raise ValueError('Only one conversation action per reply.')
                    seen_options = True
            elif kind == 'media_search':
                result = {'version': 1, 'type': kind, 'query': _string(value.get('query'), 180, required=True)}
            else:
                # Existing callouts, details, lists and status remain Markdown components.
                pieces.append(original)
                continue
            count += 1
            if count > 6:
                raise ValueError("Too many components.")
            pieces.append("```veyro\n" + json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n```\n")
        except (ValueError, TypeError, RecursionError):
            pieces.append("This response component could not be displayed.\n")
    return "".join(pieces).strip()


def apply_format_preferences(text, request_text):
    """Honor explicit output constraints after model-directed composition."""
    plain = bool(re.search(r'\b(?:text[- ]only|plain text only|no visuals|no charts or images)\b|केवल पाठ|सिर्फ टेक्स्ट', request_text, re.I))
    no_images = plain or bool(re.search(r'\b(?:no images|without images|no pictures)\b|चित्र मत|बिना चित्र', request_text, re.I))
    if not no_images: return text
    pieces = []
    for label, original, body in _fenced_parts(text):
        if label not in FENCES or body is None:
            pieces.append(original); continue
        try: value = json.loads(body)
        except ValueError: pieces.append(original); continue
        if plain or isinstance(value, dict) and (value.get('type') == 'media_search' or value.get('type') == 'visual' and value.get('kind') == 'image'):
            continue
        pieces.append(original)
    return ''.join(pieces).strip() or 'Please ask for a text explanation of the information you need.'


def find_option_group(text):
    """Only resolve an allowlisted group from a complete, persisted assistant reply."""
    for label, _, body in _fenced_parts(text):
        if label not in {"veyro", "veyro-ui", "rich-response"} or not body or len(body) > MAX_COMPONENT_CHARS:
            continue
        try:
            value = json.loads(body)
            if isinstance(value, dict) and type(value.get("version")) is int and value["version"] == 1:
                if value.get('type') == 'options':
                    return _options(value)
                if value.get('type') == 'form':
                    return validate_tool(value)
        except (ValueError, TypeError, RecursionError):
            continue
    return None


def resolve_selection(group, option_ids):
    if group is None or not isinstance(option_ids, list) or not 1 <= len(option_ids) <= 12:
        raise ValueError("Choose at least one option.")
    if any(not isinstance(item, str) or not IDENTIFIER.fullmatch(item) for item in option_ids):
        raise ValueError("Invalid option identifiers.")
    if len(set(option_ids)) != len(option_ids) or (group["mode"] == "single" and len(option_ids) != 1):
        raise ValueError("Invalid selection count.")
    entries = [entry for entry in group["options"] if entry["id"] in option_ids]
    if len(entries) != len(option_ids):
        raise ValueError("An option is no longer available.")
    return entries
