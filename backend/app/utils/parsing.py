"""Checks values that a user typed: numbers, dates and emails.

A wrong value raises InputError. app/__init__.py turns that into a clear 400 message,
so the user never sees a server error for a typing mistake.
"""
import math
import re
from datetime import date, datetime

EMAIL_PATTERN = re.compile(r"[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>.]+")


class InputError(Exception):
    """The user sent a value we cannot accept."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def parse_number(raw, label: str, default=0, low=0, high=1_000_000_000) -> float:
    """Return a number between low and high. An empty value gives the default."""
    if raw is None or raw == "":
        return default
    try:
        number = float(raw)
    except (TypeError, ValueError):
        raise InputError(f"{label} must be a number")
    if not math.isfinite(number):  # refuses "nan" and "inf", which float() accepts
        raise InputError(f"{label} must be a number")
    if number < low or number > high:
        raise InputError(f"{label} must be between {low:,} and {high:,}")
    return number


def parse_int(raw, label: str, default=0, low=0, high=1_000_000_000) -> int | None:
    """Same as parse_number, but a whole number. The default can be None."""
    number = parse_number(raw, label, default, low, high)
    return None if number is None else int(number)


def parse_date(raw, label: str) -> date | None:
    """Read a date such as 2026-12-31. An empty value gives None."""
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except (TypeError, ValueError):
        raise InputError(f"{label} is not a valid date")


def parse_datetime(raw, label: str) -> datetime | None:
    """Read a date with time such as 2026-12-31T10:30. An empty value gives None."""
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        raise InputError(f"{label} is not a valid date and time")


def parse_email(raw) -> str | None:
    """Return the email in small letters. An empty value gives None."""
    email = str(raw or "").strip().lower()
    if not email:
        return None
    if len(email) > 255 or not EMAIL_PATTERN.fullmatch(email):
        raise InputError("Please enter a valid email address")
    return email
