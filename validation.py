"""Input validation. The server is the source of truth; the browser checks are only for quick feedback."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import config


class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message, self.status = message, status


def parse_date(value, label="Date"):
    """Return an ISO YYYY-MM-DD string or raise ApiError."""
    if not isinstance(value, str):
        raise ApiError(f"{label} is required (YYYY-MM-DD).")
    try:
        d = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise ApiError(f"{label} must be a valid date (YYYY-MM-DD).")
    if not (1900 <= d.year <= 2100):
        raise ApiError(f"{label} year must be between 1900 and 2100.")
    return d.isoformat()


def parse_month(value):
    """Return the first day (date) of a YYYY-MM month or raise ApiError."""
    if not isinstance(value, str):
        raise ApiError("Month must be YYYY-MM.")
    try:
        d = datetime.strptime(value + "-01", "%Y-%m-%d").date()
    except ValueError:
        raise ApiError("Month must be a valid month (YYYY-MM).")
    if not (1900 <= d.year <= 2100):
        raise ApiError("Month year must be between 1900 and 2100.")
    return d


def validate_expense(data):
    """Return (title, amount_minor, category, date_iso, note) or raise ApiError."""
    if not isinstance(data, dict):
        raise ApiError("Request body must be a JSON object.")

    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ApiError("Title is required.")
    title = title.strip()
    if len(title) > 100:
        raise ApiError("Title must be 100 characters or fewer.")

    raw = data.get("amount")
    if raw is None or isinstance(raw, bool) or raw == "":
        raise ApiError("Amount is required.")
    try:
        amount = Decimal(str(raw).strip())
    except InvalidOperation:
        raise ApiError("Amount must be a number.")
    if not amount.is_finite():
        raise ApiError("Amount must be a number.")
    if amount <= 0:
        raise ApiError("Amount must be greater than zero.")
    if amount > config.MAX_AMOUNT:
        raise ApiError("Amount is too large.")
    minor = amount * 100
    if minor != minor.to_integral_value():
        raise ApiError("Amount can have at most 2 decimal places.")

    category = data.get("category")
    if category not in config.CATEGORIES:
        raise ApiError("Category must be one of: " + ", ".join(config.CATEGORIES) + ".")

    day = data.get("date") or date.today().isoformat()  # defaults to today
    day = parse_date(day)

    note = data.get("note") or ""
    if not isinstance(note, str):
        raise ApiError("Note must be text.")
    note = note.strip()
    if len(note) > 2000:
        raise ApiError("Note must be 2000 characters or fewer.")

    return title, int(minor), category, day, note
