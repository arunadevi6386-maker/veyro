
"""Deterministic numerical validation for Veyro."""

import re
import unicodedata
from decimal import Decimal, InvalidOperation

NUMBER_PATTERN = re.compile(
    r"[+-]?\d[\d,]*(?:\.\d+)?"
)

UNIT_MULTIPLIERS = {
    "thousand": Decimal("1000"),
    "hazar": Decimal("1000"),
    "hazaar": Decimal("1000"),
    "हजार": Decimal("1000"),
    "हज़ार": Decimal("1000"),
    "lakh": Decimal("100000"),
    "lakhs": Decimal("100000"),
    "lac": Decimal("100000"),
    "lacs": Decimal("100000"),
    "लाख": Decimal("100000"),
    "crore": Decimal("10000000"),
    "crores": Decimal("10000000"),
    "करोड़": Decimal("10000000"),
    "करोड": Decimal("10000000"),
    "million": Decimal("1000000"),
    "billion": Decimal("1000000000"),
}


def normalize_digits(text):
    result = []

    for char in str(text):
        try:
            result.append(str(unicodedata.decimal(char)))
        except (TypeError, ValueError):
            result.append(char)

    return "".join(result)


def parse_amount(text):
    text = normalize_digits(text).strip().lower()

    text = re.sub(
        r"^(?:₹|inr\s*|rs\.?\s*)",
        "",
        text,
    ).strip()

    text = re.sub(
        r"\s*(?:rupees?|रुपये|रुपए|inr|₹)$",
        "",
        text,
    ).strip()

    match = NUMBER_PATTERN.match(text)

    if not match:
        return None

    raw = match.group()
    integer = raw.lstrip("+-").split(".")[0]

    if "," in integer:
        western = re.fullmatch(
            r"\d{1,3}(?:,\d{3})+",
            integer,
        )
        indian = re.fullmatch(
            r"\d{1,2}(?:,\d{2})*,\d{3}",
            integer,
        )

        if not western and not indian:
            return None

    try:
        value = Decimal(raw.replace(",", ""))
    except InvalidOperation:
        return None

    suffix = text[match.end():].strip()

    if suffix:
        multiplier = UNIT_MULTIPLIERS.get(suffix)

        if multiplier is None:
            return None

        value *= multiplier

    if not value.is_finite() or abs(value) > Decimal("1e15"):
        return None

    return value


def validate_budget(budget, allocations, declared_total=None):
    limit = parse_amount(budget)

    if limit is None or limit < 0:
        raise ValueError("Invalid budget amount.")

    amounts = [parse_amount(item) for item in allocations]

    if not amounts or any(
        item is None or item < 0 for item in amounts
    ):
        raise ValueError("Invalid budget allocation.")

    actual_total = sum(amounts, Decimal("0"))
    remaining = limit - actual_total

    stated_total = (
        parse_amount(declared_total)
        if declared_total is not None
        else None
    )

    total_matches = (
        declared_total is None
        or stated_total == actual_total
    )

    return {
        "valid": remaining >= 0 and total_matches,
        "budget": limit,
        "actual_total": actual_total,
        "remaining": max(remaining, Decimal("0")),
        "shortfall": max(-remaining, Decimal("0")),
        "total_matches": total_matches,
    }


BUDGET_AMOUNT_PATTERN = re.compile(
    r"(?<![\w.+-])"
    r"(?:₹\s*|inr\s+|rs\.?\s*)?"
    r"\d[\d,]*(?:\.\d+)?"
    r"(?:\s*(?:lakhs?|lacs?|crores?|"
    r"thousand|million|billion|"
    r"lakh|crore|लाख|करोड़|करोड))?"
    r"(?![\w.])",
    re.IGNORECASE,
)


def extract_user_budget(request_text):
    """Extract one unambiguous INR budget candidate."""
    text = normalize_digits(request_text or "").lower()

    if not re.search(r"\bbudget\b|बजट", text):
        return None

    if re.search(
        r"\b(?:usd|eur|gbp|dollars?|euros?)\b|[$€£]",
        text,
    ):
        return None

    candidates = set()

    for match in BUDGET_AMOUNT_PATTERN.finditer(text):
        raw = match.group().strip()

        monetary = bool(
            re.search(
                r"₹|\binr\b|\brs\.?|lakh|lac|"
                r"crore|thousand|million|billion|"
                r"लाख|करोड़|करोड",
                raw,
                re.IGNORECASE,
            )
        )

        if not monetary:
            continue

        value = parse_amount(raw)

        if value is not None and value > 0:
            candidates.add(value)

    if len(candidates) == 1:
        return next(iter(candidates))

    return None


def _clean_table_cell(cell):
    return cell.replace("**", "").replace("__", "").strip()


def _budget_table_rows(reply):
    rows = []
    inside_fence = None

    for line in str(reply or "").splitlines():
        stripped = line.strip()
        fence = re.match(r"^(`{3,}|~{3,})", stripped)

        if fence:
            if rows:
                yield rows
                rows = []

            marker = fence.group()

            if inside_fence is None:
                inside_fence = marker
            elif (
                marker[0] == inside_fence[0]
                and len(marker) >= len(inside_fence)
                and stripped == marker
            ):
                inside_fence = None

            continue

        if inside_fence:
            continue

        if stripped.startswith("|") and stripped.endswith("|"):
            rows.append([
                _clean_table_cell(cell)
                for cell in stripped[1:-1].split("|")
            ])
        elif rows:
            yield rows
            rows = []

    if rows:
        yield rows


def inspect_budget_response(request_text, reply):
    """Detect errors in supported Markdown budget tables."""
    budget = extract_user_budget(request_text)

    if budget is None:
        return []

    issues = []

    for rows in _budget_table_rows(reply):
        if len(rows) < 4:
            continue

        headers = rows[0]

        if len(rows[1]) != len(headers):
            continue

        if not all(
            re.fullmatch(r":?-{3,}:?", cell)
            for cell in rows[1]
        ):
            continue

        amount_columns = [
            index
            for index, header in enumerate(headers)
            if re.search(
                r"budget|amount|cost|allocation|"
                r"expense|राशि|लागत|बजट",
                header,
                re.IGNORECASE,
            )
        ]

        if len(amount_columns) != 1:
            continue

        amount_column = amount_columns[0]

        if amount_column == 0:
            continue

        header = headers[amount_column]

        if re.search(
            r"%|usd|eur|gbp|[$€£]|monthly|annual|"
            r"per month|per year",
            header,
            re.IGNORECASE,
        ):
            continue

        allocations = []
        declared_total = None
        supported = True

        for row in rows[2:]:
            if len(row) != len(headers):
                supported = False
                break

            label = row[0].strip().lower()
            amount = parse_amount(row[amount_column])

            if amount is None or amount < 0:
                supported = False
                break

            if re.fullmatch(
                r"total|grand total|total budget|"
                r"total cost|कुल|कुल योग",
                label,
                re.IGNORECASE,
            ):
                if declared_total is not None:
                    supported = False
                    break

                declared_total = amount

            elif re.search(
                r"subtotal|sub-total|remaining|balance|"
                r"shortfall|शेष|बकाया",
                label,
                re.IGNORECASE,
            ):
                supported = False
                break

            else:
                allocations.append(amount)

        if not supported or not allocations:
            continue

        if declared_total is None:
            continue

        result = validate_budget(
            budget,
            allocations,
            declared_total,
        )

        if not result["total_matches"]:
            issues.append(
                "Budget table arithmetic mismatch: "
                f"declared total {declared_total:,.2f}; "
                f"actual allocation "
                f"{result['actual_total']:,.2f}."
            )

        if result["shortfall"] > 0:
            issues.append(
                "Allocation exceeds the user's budget "
                f"by INR {result['shortfall']:,.2f}."
            )

    return issues


def correct_numerical_response(request_text, reply, regenerate):
    """Attempt one correction for detected budget arithmetic errors."""

    issues = inspect_budget_response(request_text, reply)

    if not issues:
        return reply, "unchanged"

    budget = extract_user_budget(request_text)

    correction_instruction = (
        "Revise the previous answer to correct the verified "
        "numerical errors listed below.\n\n"
        f"Original user request:\n{request_text}\n\n"
        f"Verified user budget: INR {budget:,.2f}\n\n"
        "Detected errors:\n"
        + "\n".join(f"- {issue}" for issue in issues)
        + "\n\n"
        "Preserve the original request, language, scope, and "
        "material constraints. Recalculate every allocation "
        "and total. Do not invent facts or sources. "
        "Return one complete corrected answer, not an apology "
        "or a description of the correction. Keep an explicit "
        "budget table with a Total row."
    )

    try:
        corrected = regenerate(correction_instruction)
    except Exception:
        return reply, "correction_failed"

    if not isinstance(corrected, str) or not corrected.strip():
        return reply, "correction_failed"

    corrected = corrected.strip()

    if not any(
        len(rows) >= 4
        and any(
            re.fullmatch(
                r"total|grand total|total budget|"
                r"total cost|कुल|कुल योग",
                row[0].strip(),
                re.IGNORECASE,
            )
            for row in rows[2:]
            if row
        )
        for rows in _budget_table_rows(corrected)
    ):
        return reply, "correction_failed"

    remaining_issues = inspect_budget_response(
        request_text,
        corrected,
    )

    if remaining_issues:
        return reply, "correction_failed"

    return corrected, "correction_attempted"
