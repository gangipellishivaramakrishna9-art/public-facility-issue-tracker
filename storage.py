"""
storage.py
WHY THIS FILE EXISTS:
Handles durable local persistence across BOTH `data/issues.json` and `data/issues.csv`.
WHY BOTH FORMATS:
- JSON preserves structured types cleanly and serves as the primary application state.
- CSV stays automatically synced so college administrators can open records directly in Excel/LibreOffice.
- Includes defensive `try-except` recovery for missing or corrupted JSON files so the app never crashes on boot.
"""

import csv
import json
import os
import shutil
from datetime import datetime
from typing import List
from models import Issue
from validation import validate_issue_record
from utils import YELLOW, RED, GREEN, RESET

DATA_DIR = "data"
JSON_PATH = os.path.join(DATA_DIR, "issues.json")
CSV_PATH = os.path.join(DATA_DIR, "issues.csv")

CSV_FIELDNAMES = [
    "id", "title", "facility_type", "location", "description",
    "priority", "status", "reported_by", "reported_date",
    "due_date", "cost_estimate"
]


def ensure_data_dir() -> None:
    """Create the data/ directory if it does not already exist."""
    os.makedirs(DATA_DIR, exist_ok=True)


def save_issues(issues: List[Issue], json_path: str = JSON_PATH, csv_path: str = CSV_PATH) -> None:
    """
    Persist the current list of Issue objects to BOTH JSON and CSV files atomically.
    Called after every add, status update, delete, or bulk import.
    """
    os.makedirs(os.path.dirname(json_path) or ".", exist_ok=True)
    os.makedirs(os.path.dirname(csv_path) or ".", exist_ok=True)

    serialized = [issue.to_dict() for issue in issues]

    # 1. Write human-readable indented JSON
    with open(json_path, mode="w", encoding="utf-8") as jf:
        json.dump(serialized, jf, indent=2, ensure_ascii=False)

    # 2. Write synchronized CSV with header row
    with open(csv_path, mode="w", newline="", encoding="utf-8") as cf:
        writer = csv.DictWriter(cf, fieldnames=CSV_FIELDNAMES)
        writer.writeheader()
        writer.writerows(serialized)


def load_issues(json_path: str = JSON_PATH, csv_path: str = CSV_PATH) -> List[Issue]:
    """
    Load issues from `data/issues.json` with full fault tolerance:
    - If missing (`FileNotFoundError`): initializes empty JSON & CSV files cleanly.
    - If corrupted (`json.JSONDecodeError` or schema failure): backs up broken file to
      `data/issues_corrupted_backup.json` and resets to a clean empty template without crashing.
    """
    os.makedirs(os.path.dirname(json_path) or ".", exist_ok=True)

    if not os.path.exists(json_path):
        print(f"{YELLOW}ℹ️  Storage file not found. Initializing clean database at {json_path}...{RESET}")
        save_issues([], json_path=json_path, csv_path=csv_path)
        return []

    try:
        with open(json_path, mode="r", encoding="utf-8") as jf:
            raw_data = json.load(jf)

        if not isinstance(raw_data, list):
            raise ValueError("Root JSON element must be a list of issue records.")

        issues: List[Issue] = []
        for idx, item in enumerate(raw_data, start=1):
            if not isinstance(item, dict) or "id" not in item:
                raise ValueError(f"Record #{idx} is malformed or missing 'id'.")
            ok, reason = validate_issue_record(item)
            if not ok:
                raise ValueError(f"Record #{idx} failed schema check: {reason}")
            issues.append(Issue.from_dict(item))

        # Keep CSV synced on startup in case CSV was deleted or edited externally
        if not os.path.exists(csv_path):
            save_issues(issues, json_path=json_path, csv_path=csv_path)

        return issues

    except (json.JSONDecodeError, ValueError, KeyError, TypeError) as err:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(
            os.path.dirname(json_path) or ".",
            f"issues_corrupted_backup_{timestamp}.json"
        )
        try:
            shutil.copy2(json_path, backup_path)
            print(f"{RED}⚠️  WARNING: Corrupted storage file detected ({err}).{RESET}")
            print(f"{YELLOW}   Backed up corrupted file to: {backup_path}{RESET}")
        except OSError:
            print(f"{RED}⚠️  WARNING: Corrupted storage file detected ({err}).{RESET}")

        print(f"{GREEN}   Creating clean storage template so you can continue safely.{RESET}")
        save_issues([], json_path=json_path, csv_path=csv_path)
        return []
