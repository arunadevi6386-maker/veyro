"""Provider-independent deterministic utilities used by the chat boundary."""

from __future__ import annotations

import ast
import math
import os
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, DivisionByZero, InvalidOperation, localcontext
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


CURRENT_TIME = "CURRENT_TIME"
CURRENT_DATE = "CURRENT_DATE"
CALCULATOR = "CALCULATOR"
TIMER_CREATE = "TIMER_CREATE"
REMINDER_CREATE = "REMINDER_CREATE"
REMINDER_LIST = "REMINDER_LIST"
REMINDER_DELETE = "REMINDER_DELETE"
TASK_CREATE = "TASK_CREATE"

UTILITY_CAPABILITIES = frozenset({
    CURRENT_TIME,
    CURRENT_DATE,
    CALCULATOR,
    TIMER_CREATE,
    REMINDER_CREATE,
    REMINDER_LIST,
    REMINDER_DELETE,
    TASK_CREATE,
})

MAX_CALCULATOR_EXPRESSION_CHARS = 200
MAX_CALCULATOR_AST_NODES = 64
MAX_REMINDER_TITLE_CHARS = 160
MAX_TIMER_SECONDS = 7 * 24 * 60 * 60
SHORT_REMINDER_RESPONSE_GUARD_MS = 30_000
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
_LOCAL_TIME_PATTERNS = (
    re.compile(r"^(?:what time is it|what(?:'s| is) the time|current time|tell me the time)[?.!]*$", re.IGNORECASE),
    re.compile(r"^abhi kitne baje (?:hain|hai)[?.!]*$", re.IGNORECASE),
    re.compile(r"^(?:abhi )?time (?:batao|kya hai)[?.!]*$", re.IGNORECASE),
)
_LOCATION_TIME_PATTERNS = (
    re.compile(r"^(?:what time is it in|current time in|time in)\s+(?P<location>[A-Za-z][A-Za-z ._-]{1,48})[?.!]*$", re.IGNORECASE),
    re.compile(r"^(?P<location>[A-Za-z][A-Za-z ._-]{1,48})\s+(?:me time kya hai|ka current time batao)[?.!]*$", re.IGNORECASE),
)
_CITY_TIMEZONES = {
    "berlin": "Europe/Berlin",
    "delhi": "Asia/Kolkata",
    "dubai": "Asia/Dubai",
    "kolkata": "Asia/Kolkata",
    "london": "Europe/London",
    "los angeles": "America/Los_Angeles",
    "mumbai": "Asia/Kolkata",
    "new delhi": "Asia/Kolkata",
    "new york": "America/New_York",
    "paris": "Europe/Paris",
    "singapore": "Asia/Singapore",
    "sydney": "Australia/Sydney",
    "tokyo": "Asia/Tokyo",
    "toronto": "America/Toronto",
}
_TIMER_COMMAND_PATTERNS = (
    re.compile(r"^(?:set|start) (?:a )?timer(?: for)?\s+(?P<duration>.+?)[?.!]*$", re.IGNORECASE),
    re.compile(r"^timer (?:lagao|laga do|start karo)\s+(?P<duration>.+?)\s+ka[?.!]*$", re.IGNORECASE),
    re.compile(r"^(?P<duration>.+?)\s+timer(?: please)?[?.!]*$", re.IGNORECASE),
    re.compile(r"^(?P<duration>.+?)\s+ka timer (?:lagao|laga do|start karo)[?.!]*$", re.IGNORECASE),
)
_RELATIVE_REMINDER_PATTERN = re.compile(
    r"^(?:ek\s+)?(?:reminder|remainder)\s+(?:lagao|laga do|set karo)\s+"
    r"(?P<duration>.+?)\s+ka[?.!]*$",
    re.IGNORECASE,
)
_DURATION_TOKEN = re.compile(
    r"(?P<amount>\d+)\s*(?P<unit>hours?|hrs?|minutes?|mins?|seconds?|secs?|ghante?|ghanta|minute|second)",
    re.IGNORECASE,
)
_REMINDER_COMMAND_HINT = re.compile(
    r"^(?:remind me\b|set (?:a )?reminder\b)|(?:yaad dilana|yaad dila do|reminder laga do)[?.!]*$",
    re.IGNORECASE,
)
_WEEKDAYS = {
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6,
}
_DATE_PATTERN = re.compile(
    r"^(?:what(?:'s| is) the |what )?(?:current )?date(?: is it| today)?(?: in (?P<timezone>[A-Za-z_]+/[A-Za-z_]+))?[?.!]*$",
    re.IGNORECASE,
)
_CALENDAR_DIRECT_PATTERNS = (
    re.compile(r"^(?:date batao|aaj(?: ki)? date kya hai|today date)[?.!]*$", re.IGNORECASE),
    re.compile(
        r"^(?:today'?s date|what is today'?s date|what day is it today|what day is today|today is which day|"
        r"today kaun sa day hai|aaj (?:kaun|kon) sa din (?:hai|h))[?.!]*$",
        re.IGNORECASE,
    ),
)
_CALENDAR_RELATIVE_PATTERN = re.compile(
    r"^(?P<relative>kal|parso) kaun sa din hai[?.!]*$", re.IGNORECASE
)
_CALENDAR_WEEKDAY_PATTERN = re.compile(
    r"^(?:(?:next (?P<next_day>monday|tuesday|wednesday|thursday|friday|saturday|sunday) (?:kab hai|date kya hai))|"
    r"(?:agli (?P<agli_day>monday|tuesday|wednesday|thursday|friday|saturday|sunday) kab hai)|"
    r"(?:is (?P<this_day>monday|tuesday|wednesday|thursday|friday|saturday|sunday) ko kaunsi date hai))[?.!]*$",
    re.IGNORECASE,
)
_MONTHS = {
    name.lower(): index
    for index, name in enumerate(
        ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"),
        start=1,
    )
}
_MONTH_PATTERN = "|".join(name.title() for name in _MONTHS)
_CALENDAR_SPECIFIC_PATTERNS = (
    re.compile(
        rf"^(?P<day>\d{{1,2}}) (?P<month>{_MONTH_PATTERN})(?: (?P<year>\d{{4}}))? (?:ko )?(?:kaun sa din hai|ka day kya hai)[?.!]*$",
        re.IGNORECASE,
    ),
    re.compile(
        rf"^what day is (?P<day>\d{{1,2}}) (?P<month>{_MONTH_PATTERN})(?: (?P<year>\d{{4}}))?[?.!]*$",
        re.IGNORECASE,
    ),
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
    duration_ms: int | None = None
    relative_ms: int | None = None
    location_name: str | None = None
    relative_day: str | None = None
    weekday: int | None = None
    time_text: str | None = None
    selected_date: str | None = None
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


def validate_future_schedule(scheduled_utc: datetime, now: datetime | None = None):
    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=timezone.utc)
    if scheduled_utc <= reference.astimezone(timezone.utc):
        raise UtilityError("past_schedule", "Choose a reminder time in the future.")
    return scheduled_utc


def _parse_timer_duration_ms(value: str):
    matches = list(_DURATION_TOKEN.finditer(value or ""))
    if not matches:
        raise UtilityError("timer_duration_required", "Tell me a timer duration, such as 10 minutes.")
    remainder = _DURATION_TOKEN.sub(" ", value)
    if re.sub(r"[\s,]*(?:and|aur)?[\s,]*", "", remainder, flags=re.IGNORECASE):
        raise UtilityError("invalid_timer_duration", "Use hours, minutes, and seconds for the timer duration.")
    seconds = 0
    for match in matches:
        amount = int(match.group("amount"))
        unit = match.group("unit").lower()
        if unit.startswith(("hour", "hr", "ghant")):
            seconds += amount * 3600
        elif unit.startswith(("minute", "min")):
            seconds += amount * 60
        else:
            seconds += amount
    if seconds <= 0:
        raise UtilityError("invalid_timer_duration", "Timer duration must be greater than zero.")
    if seconds > MAX_TIMER_SECONDS:
        raise UtilityError("timer_too_long", "Timers can run for up to 7 days.")
    return seconds * 1000


def rebase_running_timer_widget(widget: dict, now: datetime | None = None):
    """Start a timer as late as possible in the response path.

    Short timers must not spend their visible lifetime in message persistence.
    The returned payload still uses one absolute millisecond deadline, so the
    browser can restore it without restarting the original duration.
    """
    if not isinstance(widget, dict) or widget.get("type") != "timer":
        return widget
    data = widget.get("data")
    if not isinstance(data, dict) or data.get("state") != "running":
        return widget
    duration_ms = data.get("duration_ms")
    if not isinstance(duration_ms, int) or isinstance(duration_ms, bool) or duration_ms <= 0:
        return widget
    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=timezone.utc)
    started_at_ms = int(reference.timestamp() * 1000)
    return {
        **widget,
        "data": {
            **data,
            "started_at_ms": started_at_ms,
            "target_end_at_ms": started_at_ms + duration_ms,
        },
    }


def rebase_relative_reminder_widget(
    user_id: int,
    widget: dict,
    relative_ms: int | None,
    now: datetime | None = None,
):
    """Move a relative reminder's deadline to the end of response persistence.

    A guarded initial deadline keeps very short reminders out of the due poll
    while the chat rows are being saved. This final update starts the requested
    duration immediately before the widget itself is persisted and returned.
    """
    if not isinstance(widget, dict) or widget.get("type") != "reminder":
        return widget
    if not isinstance(relative_ms, int) or isinstance(relative_ms, bool) or relative_ms <= 0:
        return widget
    reminder = widget.get("data", {}).get("reminder")
    if not isinstance(reminder, dict) or not isinstance(reminder.get("id"), int):
        return widget
    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=timezone.utc)
    from database import update_owned_reminder
    updated = update_owned_reminder(
        user_id,
        reminder["id"],
        scheduled_for=reference.astimezone(timezone.utc) + timedelta(milliseconds=relative_ms),
        timezone_name=reminder["timezone"],
    )
    if updated is None:
        raise UtilityError("reminder_unavailable", "Reminder could not be finalized.")
    return {"type": "reminder", "data": {"reminder": updated}}


def _parse_clock_intent(cleaned: str):
    explicit = _TIME_PATTERN.fullmatch(cleaned)
    if explicit:
        return UtilityIntent(CURRENT_TIME, timezone_name=explicit.group("timezone"))
    if any(pattern.fullmatch(cleaned) for pattern in _LOCAL_TIME_PATTERNS):
        return UtilityIntent(CURRENT_TIME)
    for pattern in _LOCATION_TIME_PATTERNS:
        match = pattern.fullmatch(cleaned)
        if not match:
            continue
        location = " ".join(match.group("location").lower().split())
        timezone_name = _CITY_TIMEZONES.get(location)
        return UtilityIntent(
            CURRENT_TIME,
            timezone_name=timezone_name,
            location_name=match.group("location").strip(),
            requires_details=timezone_name is None,
        )
    return None


def _parse_clock_time(value: str):
    normalized = " ".join(value.strip().upper().replace(".", "").split())
    match = re.fullmatch(r"(?P<hour>\d{1,2})(?::(?P<minute>\d{2}))?\s*(?P<period>AM|PM)?(?:\s+BAJE)?", normalized)
    if not match:
        raise UtilityError("invalid_reminder_time", "Use a clock time such as 6:30 PM.")
    period = match.group("period")
    if not period:
        raise UtilityError("ambiguous_reminder_time", "Please include AM or PM so I schedule the right time.")
    hour = int(match.group("hour"))
    minute = int(match.group("minute") or 0)
    if hour < 1 or hour > 12 or minute > 59:
        raise UtilityError("invalid_reminder_time", "Use a valid clock time such as 6:30 PM.")
    hour = hour % 12 + (12 if period == "PM" else 0)
    return hour, minute


def _natural_reminder_intent(cleaned: str):
    suffix = r"(?:yaad dilana|yaad dila do|reminder laga do)"
    time_value = r"\d{1,2}(?::\d{2})?\s*(?:AM|PM)?(?:\s+baje)?"
    patterns = (
        (re.compile(rf"^(?P<time>{time_value})\s+par\s+(?P<title>.+?)\s+{suffix}[?.!]*$", re.IGNORECASE), "today"),
        (re.compile(rf"^(?P<day>today|tomorrow|kal)\s+(?P<time>{time_value})(?:\s+par)?\s+(?P<title>.+?)\s+{suffix}[?.!]*$", re.IGNORECASE), None),
        (re.compile(rf"^(?P<day>monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s+(?P<time>{time_value})\s+(?P<title>.+?)\s+{suffix}[?.!]*$", re.IGNORECASE), None),
        (re.compile(rf"^remind me (?P<day>today|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday) at (?P<time>{time_value}) to (?P<title>.+?)[?.!]*$", re.IGNORECASE), None),
    )
    for pattern, forced_day in patterns:
        match = pattern.fullmatch(cleaned)
        if not match:
            continue
        day = forced_day or match.groupdict().get("day", "today").lower()
        if day == "kal":
            day = "tomorrow"
        return UtilityIntent(
            REMINDER_CREATE,
            title=match.group("title"),
            relative_day=day if day in {"today", "tomorrow"} else None,
            weekday=_WEEKDAYS.get(day),
            time_text=match.group("time"),
        )
    return None


def _resolve_natural_reminder_schedule(intent: UtilityIntent, timezone_name: str, now: datetime | None = None):
    zone = _named_timezone(timezone_name)
    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=timezone.utc)
    local_now = reference.astimezone(zone)
    hour, minute = _parse_clock_time(intent.time_text or "")
    target_date = local_now.date()
    if intent.relative_day == "tomorrow":
        target_date += timedelta(days=1)
    elif intent.weekday is not None:
        days_ahead = (intent.weekday - local_now.weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7
        target_date += timedelta(days=days_ahead)
    local_text = f"{target_date.isoformat()} {hour:02d}:{minute:02d}"
    scheduled_utc, resolved_name = parse_reminder_schedule(local_text, timezone_name)
    return validate_future_schedule(scheduled_utc, reference), resolved_name, local_text


def _parse_calendar_intent(cleaned: str):
    date_match = _DATE_PATTERN.fullmatch(cleaned)
    if date_match:
        return UtilityIntent(CURRENT_DATE, timezone_name=date_match.group("timezone"))
    if any(pattern.fullmatch(cleaned) for pattern in _CALENDAR_DIRECT_PATTERNS):
        return UtilityIntent(CURRENT_DATE)
    relative_match = _CALENDAR_RELATIVE_PATTERN.fullmatch(cleaned)
    if relative_match:
        return UtilityIntent(CURRENT_DATE, relative_day=relative_match.group("relative").lower())
    weekday_match = _CALENDAR_WEEKDAY_PATTERN.fullmatch(cleaned)
    if weekday_match:
        weekday_name = next(value for value in weekday_match.groupdict().values() if value)
        return UtilityIntent(CURRENT_DATE, weekday=_WEEKDAYS[weekday_name.lower()])
    for pattern in _CALENDAR_SPECIFIC_PATTERNS:
        match = pattern.fullmatch(cleaned)
        if not match:
            continue
        year = match.group("year") or "0000"
        return UtilityIntent(
            CURRENT_DATE,
            selected_date=f"{year}-{_MONTHS[match.group('month').lower()]:02d}-{int(match.group('day')):02d}",
        )
    return None


def _calendar_payload(intent: UtilityIntent, browser_timezone: str | None = None, now: datetime | None = None):
    zone, resolved_name, explicit = resolve_timezone(intent.timezone_name or browser_timezone)
    instant = now or datetime.now(timezone.utc)
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=timezone.utc)
    today = instant.astimezone(zone).date()
    selected = today
    if intent.relative_day:
        selected += timedelta(days=1 if intent.relative_day == "kal" else 2)
    elif intent.weekday is not None:
        days_ahead = (intent.weekday - today.weekday()) % 7
        selected += timedelta(days=days_ahead or 7)
    elif intent.selected_date:
        raw_year, raw_month, raw_day = (int(part) for part in intent.selected_date.split("-"))
        selected = datetime(raw_year or today.year, raw_month, raw_day).date()
    display_date = f"{selected.day} {selected.strftime('%B')} {selected.year}"
    return {
        "selected_date": selected.isoformat(),
        "today_date": today.isoformat(),
        "year": selected.year,
        "month": selected.month,
        "weekday": selected.strftime("%A"),
        "display_date": display_date,
        "timezone": resolved_name,
        "timezone_source": "explicit" if explicit else "application_local",
    }


def parse_chat_utility_intent(message: str):
    """Recognize only unambiguous deterministic requests; normal chat is None."""
    if not isinstance(message, str):
        return None
    cleaned = " ".join(message.strip().split())
    if not cleaned:
        return None
    clock_intent = _parse_clock_intent(cleaned)
    if clock_intent:
        return clock_intent
    calendar_intent = _parse_calendar_intent(cleaned)
    if calendar_intent:
        return calendar_intent
    if cleaned.lower().startswith("create task:"):
        return UtilityIntent(TASK_CREATE, title=cleaned.split(":", 1)[1])
    for timer_pattern in _TIMER_COMMAND_PATTERNS:
        timer_match = timer_pattern.fullmatch(cleaned)
        if timer_match:
            try:
                duration_ms = _parse_timer_duration_ms(timer_match.group("duration"))
                return UtilityIntent(TIMER_CREATE, duration_ms=duration_ms)
            except UtilityError:
                return UtilityIntent(TIMER_CREATE, requires_details=True)
    if re.fullmatch(r"(?:set|start) (?:a )?timer[?.!]*", cleaned, re.IGNORECASE):
        return UtilityIntent(TIMER_CREATE, requires_details=True)
    reminder_match = _REMINDER_PATTERN.fullmatch(cleaned)
    if reminder_match:
        return UtilityIntent(
            REMINDER_CREATE,
            scheduled_for=reminder_match.group("scheduled_for"),
            timezone_name=reminder_match.group("timezone"),
            title=reminder_match.group("title"),
        )
    relative_reminder = _RELATIVE_REMINDER_PATTERN.fullmatch(cleaned)
    if relative_reminder:
        try:
            relative_ms = _parse_timer_duration_ms(relative_reminder.group("duration"))
            return UtilityIntent(
                REMINDER_CREATE,
                title="Reminder",
                relative_ms=relative_ms,
            )
        except UtilityError:
            return UtilityIntent(REMINDER_CREATE, requires_details=True)
    natural_reminder = _natural_reminder_intent(cleaned)
    if natural_reminder:
        return natural_reminder
    if _REMINDER_COMMAND_HINT.search(cleaned):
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


def execute_chat_utility(user_id: int, message: str, browser_timezone: str | None = None, now: datetime | None = None):
    """Execute a recognized utility without importing or calling an AI provider."""
    intent = parse_chat_utility_intent(message)
    if intent is None:
        return None
    if intent.capability == CURRENT_TIME:
        if intent.requires_details:
            return UtilityResult(
                CURRENT_TIME,
                f"I need the city or IANA timezone for {intent.location_name} before I can show the right clock.",
                {"error_code": "timezone_required"},
            )
        try:
            requested_timezone = intent.timezone_name or browser_timezone
            data = current_datetime_payload(requested_timezone, now=now)
        except UtilityError as error:
            return UtilityResult(CURRENT_TIME, error.message, {"error_code": error.code})
        label = intent.location_name or ("Your local time" if not intent.timezone_name else data["timezone"])
        return UtilityResult(CURRENT_TIME, f"Live clock for {label}", {
            **data,
            "widget": {"type": "clock", "data": {
                "timezone": intent.timezone_name,
                "label": label,
                "use_device_timezone": intent.timezone_name is None,
            }},
        })
    if intent.capability == CURRENT_DATE:
        try:
            data = _calendar_payload(intent, browser_timezone=browser_timezone, now=now)
        except (UtilityError, ValueError) as error:
            if isinstance(error, UtilityError):
                return UtilityResult(CURRENT_DATE, error.message, {"error_code": error.code})
            return UtilityResult(CURRENT_DATE, "That date is not valid.", {"error_code": "invalid_date"})
        return UtilityResult(CURRENT_DATE, f"{data['weekday']}, {data['display_date']}", {
            **data,
            "widget": {"type": "calendar", "data": {
                "selected_date": data["selected_date"],
                "year": data["year"],
                "month": data["month"],
                "timezone": data["timezone"],
            }},
        })
    if intent.capability == CALCULATOR:
        try:
            result = calculate(intent.expression or "")
            return UtilityResult(CALCULATOR, f"{intent.expression} = {result}", {"expression": intent.expression, "result": result})
        except UtilityError as error:
            return UtilityResult(CALCULATOR, error.message, {"error_code": error.code})
    if intent.capability == TIMER_CREATE:
        if intent.requires_details or not intent.duration_ms:
            return UtilityResult(TIMER_CREATE, "Tell me a timer duration, such as 10 minutes.", {"error_code": "timer_duration_required"})
        started_at = int((now or datetime.now(timezone.utc)).timestamp() * 1000)
        return UtilityResult(TIMER_CREATE, "Timer started.", {
            "duration_ms": intent.duration_ms,
            "widget": {"type": "timer", "data": {
                "duration_ms": intent.duration_ms,
                "started_at_ms": started_at,
                "target_end_at_ms": started_at + intent.duration_ms,
                "state": "running",
                "auto_start": True,
                "label": "Timer",
            }},
        })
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
    if not intent.timezone_name and not browser_timezone and not intent.relative_ms:
        return UtilityResult(
            REMINDER_CREATE,
            "Specify an IANA timezone, for example: Remind me at 2026-09-01 17:00 Asia/Kolkata to call Sam.",
            {"error_code": "timezone_required"},
        )
    try:
        from database import create_reminder
        timezone_value = intent.timezone_name or browser_timezone or ""
        if intent.relative_ms:
            zone, timezone_name, _ = resolve_timezone(timezone_value or None)
            reference = now or datetime.now(timezone.utc)
            if reference.tzinfo is None:
                reference = reference.replace(tzinfo=timezone.utc)
            requested_scheduled_utc = reference.astimezone(timezone.utc) + timedelta(milliseconds=intent.relative_ms)
            scheduled_utc = reference.astimezone(timezone.utc) + timedelta(
                milliseconds=max(intent.relative_ms, SHORT_REMINDER_RESPONSE_GUARD_MS)
            )
            validate_future_schedule(scheduled_utc, now=reference)
            local_schedule = requested_scheduled_utc.astimezone(zone).strftime("%Y-%m-%d %I:%M:%S %p")
        elif intent.time_text:
            scheduled_utc, timezone_name, local_schedule = _resolve_natural_reminder_schedule(
                intent, timezone_value, now=now
            )
        else:
            scheduled_utc, timezone_name = parse_reminder_schedule(intent.scheduled_for or "", timezone_value)
            validate_future_schedule(scheduled_utc, now=now)
            local_schedule = intent.scheduled_for or ""
        title = validate_reminder_title(intent.title or "")
        reminder = create_reminder(user_id, title, scheduled_utc, timezone_name)
    except UtilityError as error:
        return UtilityResult(REMINDER_CREATE, error.message, {"error_code": error.code})
    return UtilityResult(
        REMINDER_CREATE,
        f"Reminder set for {local_schedule} {reminder['timezone']}.",
        {
            "reminder": reminder,
            "scheduler_required": False,
            "delivery_status": "OPEN_APP_POLLING",
            "relative_ms": intent.relative_ms,
            "widget": {"type": "reminder", "data": {"reminder": reminder}},
        },
    )
