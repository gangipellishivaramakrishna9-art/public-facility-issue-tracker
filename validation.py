"""
validation.py
WHY THIS FILE EXISTS:
Centralizes all defensive input validation rules and interactive console prompt wrappers.
Keeping validation separate guarantees:
1. The application NEVER crashes on blank, out-of-range, or wrong-type user inputs.
2. Both interactive terminal input and bulk CSV import share the exact same domain validation rules.
"""

import re
from datetime import datetime, date
from typing import List, Tuple, Optional, Dict, Any
from models import ALLOWED_FACILITY_TYPES, ALLOWED_PRIORITIES, ALLOWED_STATUSES
from utils import RED, RESET


# ---------------- PURE VALIDATION FUNCTIONS (TESTABLE & REUSABLE) ---------------- #

def validate_string(value: str, field_name: str, min_len: int, max_len: int) -> Tuple[bool, str]:
    """Validate non-empty string length boundaries."""
    if not isinstance(value, str):
        return False, f"{field_name} must be text."
    cleaned = value.strip()
    if len(cleaned) < min_len or len(cleaned) > max_len:
        return False, f"{field_name} must be between {min_len} and {max_len} characters (got {len(cleaned)})."
    return True, ""


def validate_name(value: str) -> Tuple[bool, str]:
    """
    Validate reporter name: 2 to 50 chars, letters and spaces only.
    Uses regular expression `^[A-Za-z ]+$` to reject digits and special symbols.
    """
    cleaned = value.strip()
    if len(cleaned) < 2 or len(cleaned) > 50:
        return False, "Reporter name must be 2 to 50 characters."
    if not re.match(r"^[A-Za-z ]+$", cleaned):
        return False, "Reporter name must contain letters and spaces only."
    return True, ""


def validate_choice(value: str, allowed_list: List[str], field_name: str) -> Tuple[bool, str]:
    """Case-insensitive check against allowed domain options."""
    cleaned = value.strip().lower()
    mapping = {opt.lower(): opt for opt in allowed_list}
    if cleaned not in mapping:
        return False, f"{field_name} must be one of: {' / '.join(allowed_list)}."
    return True, ""


def normalize_choice(value: str, allowed_list: List[str]) -> str:
    """Return the canonical capitalized option string from allowed_list."""
    mapping = {opt.lower(): opt for opt in allowed_list}
    return mapping[value.strip().lower()]


def validate_float(value_str: str, min_val: float, max_val: float, field_name: str = "Value") -> Tuple[bool, str]:
    """Safely parse float and verify inclusive range [min_val, max_val]."""
    try:
        num = float(str(value_str).strip())
    except (ValueError, TypeError):
        return False, f"{field_name} must be a valid number."
    if num != num or num < min_val or num > max_val:  # num != num guards against NaN
        return False, f"{field_name} must be between {min_val} and {max_val}."
    return True, ""


def validate_date(date_str: str, min_date_str: Optional[str] = None) -> Tuple[bool, str]:
    """
    Verify YYYY-MM-DD format and calendar validity using `datetime.strptime`.
    Optionally ensures date >= `min_date_str` (used for due_date >= reported_date).
    """
    cleaned = str(date_str).strip()
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError:
        return False, "Date must be a valid calendar date in YYYY-MM-DD format (e.g., 2026-11-25)."

    if min_date_str:
        try:
            min_parsed = datetime.strptime(min_date_str.strip(), "%Y-%m-%d").date()
            if parsed < min_parsed:
                return False, f"Due date ({cleaned}) cannot be earlier than reported date ({min_date_str})."
        except ValueError:
            return False, "Reference minimum date is invalid."

    return True, ""


def validate_issue_record(record: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Full schema and domain check for a dictionary record (used during JSON load & Bulk CSV import).
    Returns (True, "") if valid, else (False, error_reason).
    """
    required_keys = [
        "title", "facility_type", "location", "description",
        "priority", "status", "reported_by", "reported_date",
        "due_date", "cost_estimate"
    ]
    for key in required_keys:
        if key not in record or record[key] is None or str(record[key]).strip() == "":
            return False, f"Missing required field: '{key}'"

    checks = [
        validate_string(str(record["title"]), "Title", 5, 80),
        validate_choice(str(record["facility_type"]), ALLOWED_FACILITY_TYPES, "Facility Type"),
        validate_string(str(record["location"]), "Location", 3, 100),
        validate_string(str(record["description"]), "Description", 10, 300),
        validate_choice(str(record["priority"]), ALLOWED_PRIORITIES, "Priority"),
        validate_choice(str(record["status"]), ALLOWED_STATUSES, "Status"),
        validate_name(str(record["reported_by"])),
        validate_date(str(record["reported_date"])),
        validate_date(str(record["due_date"]), min_date_str=str(record["reported_date"])),
        validate_float(str(record["cost_estimate"]), 0.0, 100000.0, "Cost Estimate"),
    ]

    for ok, msg in checks:
        if not ok:
            return False, msg
    return True, ""


# ---------------- INTERACTIVE TERMINAL PROMPT WRAPPERS ---------------- #

def get_valid_string(prompt: str, min_len: int, max_len: int, field_name: str = "Input") -> str:
    """Loop until the user enters a string within [min_len, max_len]."""
    while True:
        val = input(prompt).strip()
        ok, err = validate_string(val, field_name, min_len, max_len)
        if ok:
            return val
        print(f"{RED}❌ Invalid! {err} Try again.{RESET}")


def get_valid_name(prompt: str) -> str:
    """Loop until the user enters a valid letters-and-spaces name (2-50 chars)."""
    while True:
        val = input(prompt).strip()
        ok, err = validate_name(val)
        if ok:
            return " ".join(val.split())  # Normalize extra spaces
        print(f"{RED}❌ Invalid! {err} Try again.{RESET}")


def get_valid_choice(prompt: str, allowed_list: List[str], field_name: str = "Choice") -> str:
    """Loop until user enters one of the allowed choices (case-insensitive)."""
    while True:
        val = input(prompt).strip()
        ok, err = validate_choice(val, allowed_list, field_name)
        if ok:
            return normalize_choice(val, allowed_list)
        print(f"{RED}❌ Invalid! {err} Try again.{RESET}")


def get_valid_float(prompt: str, min_val: float, max_val: float, field_name: str = "Amount") -> float:
    """Loop until user enters a valid float within [min_val, max_val]."""
    while True:
        raw = input(prompt).strip()
        ok, err = validate_float(raw, min_val, max_val, field_name)
        if ok:
            return round(float(raw), 2)
        print(f"{RED}❌ Invalid! {err} Try again.{RESET}")


def get_valid_date(prompt: str, allow_blank_today: bool = False, min_date_str: Optional[str] = None) -> str:
    """
    Loop until user enters a valid YYYY-MM-DD date.
    If `allow_blank_today=True` and user presses Enter, defaults to today's date.
    """
    while True:
        raw = input(prompt).strip()
        if allow_blank_today and raw == "":
            return date.today().strftime("%Y-%m-%d")
        ok, err = validate_date(raw, min_date_str=min_date_str)
        if ok:
            return raw
        print(f"{RED}❌ Invalid! {err} Try again.{RESET}")
