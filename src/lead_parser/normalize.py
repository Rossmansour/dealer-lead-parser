"""Clean up the messy values that come in on real leads."""

from __future__ import annotations

import re
from typing import Optional

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")
_VIN_RE = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")


def clean_text(value: Optional[str]) -> str:
    """Collapse whitespace and strip. None becomes an empty string."""
    if not value:
        return ""
    return " ".join(value.split())


def normalize_phone(raw: Optional[str]) -> str:
    """Return a US phone number as +1XXXXXXXXXX, or "" if it is not valid.

    Handles "(555) 123-4567", "555.123.4567", "1-555-123-4567 ext 9", etc.
    """
    if not raw:
        return ""
    main = re.split(r"(?i)\s*(?:ext\.?|x)\s*\d+\s*$", raw.strip())[0]
    digits = re.sub(r"\D", "", main)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10:
        return ""
    # US area codes and exchanges never start with 0 or 1.
    if digits[0] in "01" or digits[3] in "01":
        return ""
    return "+1" + digits


def normalize_email(raw: Optional[str]) -> str:
    """Lowercase and validate an email address. Returns "" if invalid."""
    email = clean_text(raw).lower()
    return email if _EMAIL_RE.match(email) else ""


def normalize_vin(raw: Optional[str]) -> str:
    """Uppercase a VIN and check its shape (17 chars, no I, O or Q)."""
    vin = re.sub(r"\s", "", raw or "").upper()
    return vin if _VIN_RE.match(vin) else ""


def normalize_name(raw: Optional[str]) -> str:
    """Fix ALL CAPS or all lowercase names: "JOHN o'NEIL" -> "John O'Neil"."""
    name = clean_text(raw)
    if not name or (name != name.upper() and name != name.lower()):
        return name
    return re.sub(r"[A-Za-z]+", lambda m: m.group(0).capitalize(), name)


def parse_int(raw: Optional[str]) -> Optional[int]:
    digits = re.sub(r"[^\d]", "", raw or "")
    return int(digits) if digits else None


def parse_price(raw: Optional[str]) -> Optional[float]:
    text = re.sub(r"[^\d.]", "", raw or "")
    try:
        value = float(text)
    except ValueError:
        return None
    return value if value > 0 else None
