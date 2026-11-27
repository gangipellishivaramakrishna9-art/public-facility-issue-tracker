"""
logic.py
WHY THIS FILE EXISTS:
Contains pure core business operations (Create, Search/Filter, Workflow Status Transitions,
Deletion, Overdue Detection, Threshold Alerts, and Bulk CSV Ingestion).
Separating business logic from `input()`/`print()` makes every rule unit-testable in `tests/test_logic.py`.
"""

import csv
import os
from datetime import datetime, date
from typing import List, Optional, Tuple
from models import Issue, ALLOWED_STATUS_TRANSITIONS, ALLOWED_FACILITY_TYPES, ALLOWED_PRIORITIES, ALLOWED_STATUSES
from validation import validate_issue_record, normalize_choice


def get_next_id(issues: List[Issue]) -> int:
    """Auto-increment ID based on the maximum existing ID (never reuses deleted IDs)."""
    if not issues:
        return 1
    return max(issue.id for issue in issues) + 1


def create_issue(
    issues: List[Issue],
    title: str,
    facility_type: str,
    location: str,
    description: str,
    priority: str,
    reported_by: str,
    reported_date: Optional[str],
    due_date: str,
    cost_estimate: float,
) -> Issue:
    """
    Create a new Issue with auto-generated ID, default today's reported_date if blank,
    and initial status strictly set to 'Open'. Appends to `issues` list in place.
    """
    final_reported_date = reported_date.strip() if reported_date and reported_date.strip() else date.today().strftime("%Y-%m-%d")

    new_issue = Issue(
        id=get_next_id(issues),
        title=title.strip(),
        facility_type=normalize_choice(facility_type, ALLOWED_FACILITY_TYPES),
        location=location.strip(),
        description=description.strip(),
        priority=normalize_choice(priority, ALLOWED_PRIORITIES),
        status="Open",
        reported_by=" ".join(reported_by.strip().split()),
        reported_date=final_reported_date,
        due_date=due_date.strip(),
        cost_estimate=round(float(cost_estimate), 2),
    )
    issues.append(new_issue)
    return new_issue


def find_issue_by_id(issues: List[Issue], issue_id: int) -> Optional[Issue]:
    """Return matching Issue object by numeric ID, or None if not found."""
    for issue in issues:
        if issue.id == issue_id:
            return issue
    return None


def update_issue_status(issues: List[Issue], issue_id: int, new_status: str) -> Tuple[bool, str]:
    """
    Enforce sequential status workflow: Open -> In Progress -> Resolved -> Closed.
    Rejects invalid jumps (e.g., Open -> Closed directly) with an explanatory message.
    """
    issue = find_issue_by_id(issues, issue_id)
    if not issue:
        return False, f"Issue #{issue_id} not found."

    canonical_new = normalize_choice(new_status, ALLOWED_STATUSES)
    if canonical_new == issue.status:
        return False, f"Issue #{issue_id} is already '{issue.status}'."

    allowed_next = ALLOWED_STATUS_TRANSITIONS.get(issue.status, [])
    if canonical_new not in allowed_next:
        expected = allowed_next[0] if allowed_next else "None (already Closed)"
        return (
            False,
            f"Invalid transition: '{issue.status}' -> '{canonical_new}'. "
            f"Allowed next status is: {expected}."
        )

    old_status = issue.status
    issue.status = canonical_new
    return True, f"Issue #{issue_id} updated: {old_status} -> {canonical_new}."


def delete_issue_by_id(issues: List[Issue], issue_id: int) -> Tuple[bool, str]:
    """Remove an issue from the list by ID."""
    issue = find_issue_by_id(issues, issue_id)
    if not issue:
        return False, f"Issue #{issue_id} not found."
    issues.remove(issue)
    return True, f"Issue #{issue_id} ('{issue.title}') deleted permanently."


def search_issues(
    issues: List[Issue],
    keyword: str = "",
    facility_type: str = "",
    status: str = "",
    priority: str = "",
) -> List[Issue]:
    """
    Filter issues by case-insensitive keyword (across title, location, description)
    combined with optional exact matches on facility_type, status, and priority.
    """
    kw = keyword.strip().lower()
    ft = facility_type.strip().lower()
    st = status.strip().lower()
    pr = priority.strip().lower()

    results: List[Issue] = []
    for item in issues:
        if kw:
            haystack = f"{item.title} {item.location} {item.description}".lower()
            if kw not in haystack:
                continue
        if ft and item.facility_type.lower() != ft:
            continue
        if st and item.status.lower() != st:
            continue
        if pr and item.priority.lower() != pr:
            continue
        results.append(item)

    return results


def get_overdue_issues(issues: List[Issue], reference_date: Optional[date] = None) -> List[Issue]:
    """
    Return all unresolved/unclosed issues whose `due_date` is strictly earlier than `reference_date` (default: today).
    """
    today = reference_date or date.today()
    overdue: List[Issue] = []
    for item in issues:
        if item.status in ("Resolved", "Closed"):
            continue
        try:
            due = datetime.strptime(item.due_date, "%Y-%m-%d").date()
            if due < today:
                overdue.append(item)
        except ValueError:
            continue
    return overdue


def get_threshold_warnings(issues: List[Issue], reference_date: Optional[date] = None) -> List[str]:
    """
    Evaluate proactive operational threshold rules:
    1. Any overdue open/in-progress issues (due_date < today)
    2. Critical issues remaining Open for more than 7 days
    3. High-cost repairs exceeding ₹50,000
    """
    today = reference_date or date.today()
    warnings: List[str] = []

    overdue = get_overdue_issues(issues, reference_date=today)
    if overdue:
        warnings.append(f"⚠️  WARNING: {len(overdue)} issue(s) OVERDUE past their due date!")

    stale_critical = []
    for item in issues:
        if item.priority == "Critical" and item.status == "Open":
            try:
                rep_dt = datetime.strptime(item.reported_date, "%Y-%m-%d").date()
                if (today - rep_dt).days > 7:
                    stale_critical.append(item)
            except ValueError:
                pass
    if stale_critical:
        warnings.append(
            f"⚠️  CRITICAL: {len(stale_critical)} Critical issue(s) still Open > 7 days "
            f"(IDs: {', '.join('#' + str(i.id) for i in stale_critical)})"
        )

    for item in issues:
        if item.cost_estimate > 50000 and item.status not in ("Resolved", "Closed"):
            warnings.append(
                f"⚠️  HIGH COST: Issue #{item.id} ('{item.title}') cost ₹{item.cost_estimate:,.2f} > ₹50,000"
            )

    return warnings


def import_bulk_csv(
    issues: List[Issue],
    csv_filepath: str,
    error_log_path: str = "import_errors.log"
) -> Tuple[int, int]:
    """
    Ingest records from an external CSV file row-by-row.
    Valid rows are assigned auto-incremented IDs and appended to `issues`.
    Invalid rows are skipped and logged with line number + exact reason into `import_errors.log`.
    Returns (imported_count, skipped_count).
    """
    if not os.path.exists(csv_filepath):
        raise FileNotFoundError(f"Bulk import file '{csv_filepath}' not found.")

    imported = 0
    skipped = 0
    error_lines: List[str] = []

    with open(csv_filepath, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for line_num, row in enumerate(reader, start=2):  # Line 1 is header
            # Default status to Open if omitted in legacy CSV
            if not row.get("status") or not str(row.get("status")).strip():
                row["status"] = "Open"
            if not row.get("reported_date") or not str(row.get("reported_date")).strip():
                row["reported_date"] = date.today().strftime("%Y-%m-%d")

            ok, reason = validate_issue_record(row)
            if not ok:
                skipped += 1
                error_lines.append(f"Line {line_num}: SKIPPED -> {reason} | Raw: {dict(row)}")
                continue

            new_issue = Issue(
                id=get_next_id(issues),
                title=str(row["title"]).strip(),
                facility_type=normalize_choice(str(row["facility_type"]), ALLOWED_FACILITY_TYPES),
                location=str(row["location"]).strip(),
                description=str(row["description"]).strip(),
                priority=normalize_choice(str(row["priority"]), ALLOWED_PRIORITIES),
                status=normalize_choice(str(row["status"]), ALLOWED_STATUSES),
                reported_by=" ".join(str(row["reported_by"]).strip().split()),
                reported_date=str(row["reported_date"]).strip(),
                due_date=str(row["due_date"]).strip(),
                cost_estimate=round(float(row["cost_estimate"]), 2),
            )
            issues.append(new_issue)
            imported += 1

    with open(error_log_path, mode="w", encoding="utf-8") as logf:
        logf.write(f"Bulk Import Audit Log - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        logf.write(f"Source File: {csv_filepath} | Imported: {imported} | Skipped: {skipped}\n")
        logf.write("=" * 70 + "\n")
        if error_lines:
            logf.write("\n".join(error_lines) + "\n")
        else:
            logf.write("No errors encountered. All rows passed validation.\n")

    return imported, skipped
