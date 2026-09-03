"""Provider-independent deterministic utilities used by the chat boundary."""

from __future__ import annotations

import ast
import math
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, DivisionByZero, InvalidOperation, localcontext
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


CURRENT_TIME = "CURRENT_TIME"
CURRENT_DATE = "CURRENT_DATE"
CALCULATOR = "CALCULATOR"
REMINDER_CREATE = "REMINDER_CREATE"
REMINDER_LIST = "REMINDER_LIST"
REMINDER_DELETE = "REMINDER_DELETE"
TASK_CREATE = "TASK_CREATE"

UTILITY_CAPABILITIES = frozenset({
    CURRENT_TIME,
    CURRENT_DATE,
    CALCULATOR,
    REMINDER_CREATE,
    REMINDER_LIST,
    REMINDER_DELETE,
    TASK_CREATE,
})

MAX_CALCULATOR_EXPRESSION_CHARS = 200
MAX_CALCULATOR_AST_NODES = 64
MAX_REMINDER_TITLE_CHARS = 160
_REMINDER_PATTERN = re.compile(
    r"^remind me (?:at|on)\s+"
    r"(?P<scheduled_for>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2})"
    r"(?:\s+(?P<timezone>[A-Za-z_]+/[A-Za-z_]+))?\s+to\s+(?P<title>.+?)\s*$",
    re.IGNORECASE,
)
_TIME_PATTERN = re.compile(
    r"^(?:what(?:'s| is) the |what )?(?:current )?time(?: is it)?(?: in (?P<timezone>[A-Za-z_]+/[A-Za-z_]+))?[?.!]*$",
    re.IGNORECASE,
)
_DATE_PATTERN = re.compile(
    r"^(?:what(?:'s| is) the |what )?(?:current )?date(?: is it| today)?(?: in (?P<timezone>[A-Za-z_]+/[A-Za-z_]+))?[?.!]*$",
    re.IGNORECASE,
)


class UtilityError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class UtilityIntent:
    capability: str
    expression: str | None = None
    timezone_name: str | None = None
    scheduled_for: str | None = None
    title: str | None = None
    requires_details: bool = False


@dataclass(frozen=True)
class UtilityResult:
    capability: str
    reply: str
    data: dict


def _application_timezone():
    configured = os.getenv("VEYRO_DEFAULT_TIMEZONE", "").strip()
    if configured:
        return _named_timezone(configured), configured
    local_timezone = datetime.now().astimezone().tzinfo
    if local_timezone is None:
        # This is a last-resort process environment fallback, never a claimed
        # user preference. It is reported to callers as application-local.
        return timezone.utc, "UTC"
    return local_timezone, getattr(local_timezone, "key", None) or datetime.now().astimezone().tzname() or "local"


def _named_timezone(timezone_name: str):
    if not isinstance(timezone_name, str) or not timezone_name.strip() or len(timezone_name) > 64:
        raise UtilityError("invalid_timezone", "Provide a valid IANA timezone, such as Asia/Kolkata.")
    try:
        return ZoneInfo(timezone_name.strip())
    except ZoneInfoNotFoundError as error:
        raise UtilityError("invalid_timezone", "Provide a valid IANA timezone, such as Asia/Kolkata.") from error


def resolve_timezone(timezone_name: str | None = None):
    """Return a timezone object, display name, and whether it was explicit."""
    if timezone_name is not None:
        name = timezone_name.strip()
        return _named_timezone(name), name, True
    zone, name = _application_timezone()
    return zone, name, False


def current_datetime_payload(timezone_name: str | None = None, now: datetime | None = None):
    zone, resolved_name, explicit = resolve_timezone(timezone_name)
    instant = now or datetime.now(timezone.utc)
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=timezone.utc)
    local = instant.astimezone(zone)
    return {
        "timezone": resolved_name,
        "timezone_source": "explicit" if explicit else "application_local",
        "iso": local.isoformat(),
        "date": local.date().isoformat(),
        "time": local.strftime("%H:%M:%S"),
        "display": local.strftime("%Y-%m-%d %H:%M:%S %Z"),
    }


def calculate(expression: str):
    if not isinstance(expression, str):
        raise UtilityError("invalid_expression", "Enter a calculator expression.")
    expression = expression.strip().replace("^", "**")
    if not expression or len(expression) > MAX_CALCULATOR_EXPRESSION_CHARS:
        raise UtilityError("invalid_expression", "Calculator expressions must be between 1 and 200 characters.")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as error:
        raise UtilityError("invalid_expression", "That is not a valid calculator expression.") from error
    if sum(1 for _ in ast.walk(tree)) > MAX_CALCULATOR_AST_NODES:
        raise UtilityError("expression_too_complex", "That calculator expression is too complex.")

    def evaluate(node):
        if isinstance(node, ast.Constant) and type(node.value) in {int, float}:
            return Decimal(str(node.value))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = evaluate(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if not isinstance(node, ast.BinOp):
            raise UtilityError("unsafe_expression", "Only basic arithmetic is supported.")
        left, right = evaluate(node.left), evaluate(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise UtilityError("division_by_zero", "Cannot divide by zero.")
            return left / right
        if isinstance(node.op, ast.Mod):
            if right == 0:
                raise UtilityError("division_by_zero", "Cannot divide by zero.")
            return left % right
        if isinstance(node.op, ast.Pow):
            if right != right.to_integral_value() or abs(right) > 12 or abs(left) > Decimal("1000000"):
                raise UtilityError("unsafe_expression", "Exponentiation is limited to small integer exponents.")
            return left ** int(right)
        raise UtilityError("unsafe_expression", "Only +, -, *, /, %, parentheses, and bounded exponentiation are supported.")

    try:
        with localcontext() as context:
            context.prec = 28
            result = evaluate(tree.body)
    except UtilityError:
        raise
    except (DivisionByZero, InvalidOperation, OverflowError, ValueError) as error:
        raise UtilityError("invalid_expression", "That calculator expression could not be evaluated.") from error
    if not result.is_finite() or abs(result) > Decimal("1e18"):
        raise UtilityError("result_out_of_range", "That calculator result is out of range.")
    rendered = format(result.normalize(), "f")
    if "." in rendered:
        rendered = rendered.rstrip("0").rstrip(".")
    return rendered or "0"


def parse_reminder_schedule(scheduled_for: str, timezone_name: str):
    if not isinstance(scheduled_for, str):
        raise UtilityError("invalid_schedule", "Use a date and time in YYYY-MM-DD HH:MM format.")
    zone = _named_timezone(timezone_name)
    try:
        local = datetime.strptime(scheduled_for.strip().replace("T", " "), "%Y-%m-%d %H:%M")
    except ValueError as error:
        raise UtilityError("invalid_schedule", "Use a date and time in YYYY-MM-DD HH:MM format.") from error
    first = local.replace(tzinfo=zone, fold=0)
    second = local.replace(tzinfo=zone, fold=1)
    if first.utcoffset() != second.utcoffset():
        first_round_trip = first.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None)
        second_round_trip = second.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None)
        if first_round_trip == local and second_round_trip == local:
            raise UtilityError("ambiguous_schedule", "Choose an unambiguous reminder time around the daylight-saving change.")
    aware = first
    if aware.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None) != local:
        raise UtilityError("invalid_schedule", "That local reminder time does not exist in the selected timezone.")
    return aware.astimezone(timezone.utc), timezone_name.strip()


def validate_reminder_title(title: str):
    if not isinstance(title, str):
        raise UtilityError("invalid_reminder_title", "A reminder title is required.")
    cleaned = " ".join(title.split())
    if not cleaned or len(cleaned) > MAX_REMINDER_TITLE_CHARS:
        raise UtilityError("invalid_reminder_title", "Reminder text must be between 1 and 160 characters.")
    return cleaned


def parse_chat_utility_intent(message: str):
    """Recognize only unambiguous deterministic requests; normal chat is None."""
    if not isinstance(message, str):
        return None
    cleaned = " ".join(message.strip().split())
    if not cleaned:
        return None
    time_match = _TIME_PATTERN.fullmatch(cleaned)
    if time_match:
        return UtilityIntent(CURRENT_TIME, timezone_name=time_match.group("timezone"))
    date_match = _DATE_PATTERN.fullmatch(cleaned)
    if date_match:
        return UtilityIntent(CURRENT_DATE, timezone_name=date_match.group("timezone"))
    if cleaned.lower().startswith("create task:"):
        return UtilityIntent(TASK_CREATE, title=cleaned.split(":", 1)[1])
    reminder_match = _REMINDER_PATTERN.fullmatch(cleaned)
    if reminder_match:
        return UtilityIntent(
            REMINDER_CREATE,
            scheduled_for=reminder_match.group("scheduled_for"),
            timezone_name=reminder_match.group("timezone"),
            title=reminder_match.group("title"),
        )
    if cleaned.lower().startswith("remind me"):
        return UtilityIntent(REMINDER_CREATE, requires_details=True)
    expression = None
    lowered = cleaned.lower()
    if lowered.startswith("calculate "):
        expression = cleaned[10:].strip()
    elif lowered.startswith("calc "):
        expression = cleaned[5:].strip()
    elif lowered.startswith("what is "):
        candidate = cleaned[8:].rstrip("?.!").strip()
        if re.fullmatch(r"[0-9+\-*/%^().\s]+", candidate or ""):
            expression = candidate
    elif re.fullmatch(r"[0-9+\-*/%^().\s]+", cleaned):
        expression = cleaned
    if expression is not None:
        return UtilityIntent(CALCULATOR, expression=expression)
    return None


def execute_chat_utility(user_id: int, message: str):
    """Execute a recognized utility without importing or calling an AI provider."""
    intent = parse_chat_utility_intent(message)
    if intent is None:
        return None
    if intent.capability == CURRENT_TIME:
        try:
            data = current_datetime_payload(intent.timezone_name)
        except UtilityError as error:
            return UtilityResult(CURRENT_TIME, error.message, {"error_code": error.code})
        return UtilityResult(CURRENT_TIME, f"Current time: {data['display']}", data)
    if intent.capability == CURRENT_DATE:
        try:
            data = current_datetime_payload(intent.timezone_name)
        except UtilityError as error:
            return UtilityResult(CURRENT_DATE, error.message, {"error_code": error.code})
        return UtilityResult(CURRENT_DATE, f"Current date: {data['date']} ({data['timezone']})", data)
    if intent.capability == CALCULATOR:
        try:
            result = calculate(intent.expression or "")
            return UtilityResult(CALCULATOR, f"{intent.expression} = {result}", {"expression": intent.expression, "result": result})
        except UtilityError as error:
            return UtilityResult(CALCULATOR, error.message, {"error_code": error.code})
    if intent.capability == TASK_CREATE:
        try:
            from database import create_task
            task = create_task(user_id, validate_reminder_title(intent.title or ""))
            return UtilityResult(TASK_CREATE, f"Task created: {task['title']}", {"task": task, "task_tracking": "WORKING", "proactive_task_notification": "SCHEDULER_REQUIRED"})
        except UtilityError as error:
            return UtilityResult(TASK_CREATE, error.message, {"error_code": error.code})
    if intent.requires_details:
        return UtilityResult(
            REMINDER_CREATE,
            "To create a reminder, use: Remind me at YYYY-MM-DD HH:MM Area/City to your task.",
            {"error_code": "reminder_schedule_required"},
        )
    if not intent.timezone_name:
        return UtilityResult(
            REMINDER_CREATE,
            "Specify an IANA timezone, for example: Remind me at 2026-09-01 17:00 Asia/Kolkata to call Sam.",
            {"error_code": "timezone_required"},
        )
    try:
        from database import create_reminder
        scheduled_utc, timezone_name = parse_reminder_schedule(intent.scheduled_for or "", intent.timezone_name)
        title = validate_reminder_title(intent.title or "")
        reminder = create_reminder(user_id, title, scheduled_utc, timezone_name)
    except UtilityError as error:
        return UtilityResult(REMINDER_CREATE, error.message, {"error_code": error.code})
    return UtilityResult(
        REMINDER_CREATE,
        f"Reminder saved for {intent.scheduled_for} {reminder['timezone']}: {reminder['title']}",
        {"reminder": reminder, "scheduler_required": True},
    )
