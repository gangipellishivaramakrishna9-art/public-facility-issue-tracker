"""
main.py
WHY THIS FILE EXISTS:
Primary entry point and menu-driven terminal controller for the Public Facility Issue Tracker.
Connects defensive input wrappers (`validation.py`), business logic (`logic.py`),
persistence (`storage.py`), and reporting (`reports.py`) inside a crash-proof dispatch loop.
"""

import sys
from typing import List
from models import (
    Issue,
    ALLOWED_FACILITY_TYPES,
    ALLOWED_PRIORITIES,
    ALLOWED_STATUSES,
    ALLOWED_STATUS_TRANSITIONS,
)
from validation import (
    get_valid_string,
    get_valid_name,
    get_valid_choice,
    get_valid_float,
    get_valid_date,
)
from storage import load_issues, save_issues
from logic import (
    create_issue,
    find_issue_by_id,
    update_issue_status,
    delete_issue_by_id,
    search_issues,
    get_overdue_issues,
    get_threshold_warnings,
    import_bulk_csv,
)
from reports import display_executive_summary, export_all_reports
from utils import (
    print_banner,
    display_issues_paginated,
    RED,
    GREEN,
    YELLOW,
    CYAN,
    BOLD,
    RESET,
)


def show_menu() -> None:
    """Print the exact 10-option terminal menu."""
    print(f"\n{BOLD}===== PUBLIC FACILITY ISSUE TRACKER ====={RESET}")
    print("1. Report New Issue")
    print("2. View All Issues")
    print("3. Search / Filter Issues")
    print("4. Update Issue Status")
    print("5. Delete Issue")
    print("6. Executive Summary / Analytics")
    print("7. Export Reports (Markdown + TXT + CSV)")
    print("8. Import Bulk CSV")
    print("9. Threshold Warnings / Overdue Alerts")
    print("0. Exit")


def handle_report_issue(issues: List[Issue]) -> None:
    """Option 1: Guided interactive flow to record and persist a new facility issue."""
    print(f"\n{CYAN}{BOLD}--- Report New Public Facility Issue ---{RESET}")
    title = get_valid_string("Issue Title (5-80 chars): ", 5, 80, "Title")

    print(f"Allowed Facility Types: {', '.join(ALLOWED_FACILITY_TYPES)}")
    facility_type = get_valid_choice("Facility Type: ", ALLOWED_FACILITY_TYPES, "Facility Type")

    location = get_valid_string("Location (3-100 chars): ", 3, 100, "Location")
    description = get_valid_string("Description (10-300 chars): ", 10, 300, "Description")

    print(f"Allowed Priorities: {', '.join(ALLOWED_PRIORITIES)}")
    priority = get_valid_choice("Priority: ", ALLOWED_PRIORITIES, "Priority")

    reported_by = get_valid_name("Reported By (letters & spaces, 2-50 chars): ")
    reported_date = get_valid_date(
        "Reported Date (YYYY-MM-DD, press Enter for today): ",
        allow_blank_today=True,
    )
    due_date = get_valid_date(
        f"Due Date (YYYY-MM-DD, must be >= {reported_date}): ",
        allow_blank_today=False,
        min_date_str=reported_date,
    )
    cost_estimate = get_valid_float("Estimated Repair Cost in ₹ (0 - 100000): ", 0.0, 100000.0, "Cost")

    new_issue = create_issue(
        issues=issues,
        title=title,
        facility_type=facility_type,
        location=location,
        description=description,
        priority=priority,
        reported_by=reported_by,
        reported_date=reported_date,
        due_date=due_date,
        cost_estimate=cost_estimate,
    )
    save_issues(issues)
    print(f"\n{GREEN}✅ Issue #{new_issue.id} ('{new_issue.title}') recorded and saved to JSON & CSV!{RESET}")


def handle_view_all(issues: List[Issue]) -> None:
    """Option 2: Display all issues in a paginated 10-rows-per-page table."""
    print(f"\n{CYAN}{BOLD}--- All Recorded Facility Issues ---{RESET}")
    display_issues_paginated(issues, page_size=10)


def handle_search_filter(issues: List[Issue]) -> None:
    """Option 3: Multi-criteria keyword and category/status/priority search."""
    print(f"\n{CYAN}{BOLD}--- Search / Filter Issues (Press Enter to skip any filter) ---{RESET}")
    keyword = input("Keyword (searches title, location, description): ").strip()

    ft_filter = ""
    raw_ft = input(f"Facility Type ({'/'.join(ALLOWED_FACILITY_TYPES)} or blank): ").strip()
    if raw_ft:
        ft_filter = get_valid_choice("Confirm valid Facility Type: ", ALLOWED_FACILITY_TYPES, "Facility Type") if raw_ft.lower() not in [x.lower() for x in ALLOWED_FACILITY_TYPES] else raw_ft

    st_filter = ""
    raw_st = input(f"Status ({'/'.join(ALLOWED_STATUSES)} or blank): ").strip()
    if raw_st:
        st_filter = get_valid_choice("Confirm valid Status: ", ALLOWED_STATUSES, "Status") if raw_st.lower() not in [x.lower() for x in ALLOWED_STATUSES] else raw_st

    pr_filter = ""
    raw_pr = input(f"Priority ({'/'.join(ALLOWED_PRIORITIES)} or blank): ").strip()
    if raw_pr:
        pr_filter = get_valid_choice("Confirm valid Priority: ", ALLOWED_PRIORITIES, "Priority") if raw_pr.lower() not in [x.lower() for x in ALLOWED_PRIORITIES] else raw_pr

    matches = search_issues(
        issues,
        keyword=keyword,
        facility_type=ft_filter,
        status=st_filter,
        priority=pr_filter,
    )
    print(f"{GREEN}Found {len(matches)} matching issue(s).{RESET}")
    display_issues_paginated(matches, page_size=10)


def prompt_issue_id() -> int:
    """Helper to safely read a positive integer Issue ID without crashing."""
    while True:
        raw = input("Enter Issue ID: ").strip()
        try:
            val = int(raw)
            if val > 0:
                return val
        except ValueError:
            pass
        print(f"{RED}❌ Invalid! Issue ID must be a positive integer. Try again.{RESET}")


def handle_update_status(issues: List[Issue]) -> None:
    """Option 4: Transition an issue through Open -> In Progress -> Resolved -> Closed."""
    print(f"\n{CYAN}{BOLD}--- Update Issue Status ---{RESET}")
    if not issues:
        print(f"{YELLOW}ℹ️  No issues available to update.{RESET}")
        return

    issue_id = prompt_issue_id()
    target = find_issue_by_id(issues, issue_id)
    if not target:
        print(f"{RED}❌ Issue #{issue_id} does not exist.{RESET}")
        return

    allowed_next = ALLOWED_STATUS_TRANSITIONS.get(target.status, [])
    print(f"Current Issue : #{target.id} - {target.title}")
    print(f"Current Status: {BOLD}{target.status}{RESET}")
    print(f"Allowed Next  : {', '.join(allowed_next) if allowed_next else 'None (Terminal State)'}")

    new_status = get_valid_choice(
        f"Enter New Status ({'/'.join(ALLOWED_STATUSES)}): ",
        ALLOWED_STATUSES,
        "Status",
    )
    ok, message = update_issue_status(issues, issue_id, new_status)
    if ok:
        save_issues(issues)
        print(f"{GREEN}✅ {message}{RESET}")
    else:
        print(f"{RED}❌ {message}{RESET}")


def handle_delete_issue(issues: List[Issue]) -> None:
    """Option 5: Delete an issue after explicit y/n confirmation."""
    print(f"\n{CYAN}{BOLD}--- Delete Facility Issue ---{RESET}")
    if not issues:
        print(f"{YELLOW}ℹ️  No issues available to delete.{RESET}")
        return

    issue_id = prompt_issue_id()
    target = find_issue_by_id(issues, issue_id)
    if not target:
        print(f"{RED}❌ Issue #{issue_id} does not exist.{RESET}")
        return

    print(f"Selected: #{target.id} | {target.title} | Status: {target.status} | Cost: ₹{target.cost_estimate:,.2f}")
    confirm = input(f"{YELLOW}Are you sure? (y/n): {RESET}").strip().lower()
    if confirm == "y":
        ok, msg = delete_issue_by_id(issues, issue_id)
        if ok:
            save_issues(issues)
            print(f"{GREEN}✅ {msg}{RESET}")
    else:
        print(f"{CYAN}ℹ️  Deletion cancelled.{RESET}")


def handle_export_reports(issues: List[Issue]) -> None:
    """Option 7: Export Markdown, plain-text, and CSV reports."""
    print(f"\n{CYAN}{BOLD}--- Exporting Multi-Format Reports ---{RESET}")
    paths = export_all_reports(issues)
    print(f"{GREEN}✅ Reports generated successfully:{RESET}")
    for label, path in paths.items():
        print(f"   • {label.upper():<10}: {path}")


def handle_bulk_import(issues: List[Issue]) -> None:
    """Option 8: Bulk import records from a CSV file with row-level error logging."""
    print(f"\n{CYAN}{BOLD}--- Bulk CSV Import ---{RESET}")
    filepath = input("Enter CSV file path (press Enter for 'import.csv'): ").strip() or "import.csv"
    try:
        imported, skipped = import_bulk_csv(issues, filepath, error_log_path="import_errors.log")
        if imported > 0:
            save_issues(issues)
        print(f"{GREEN}✅ Bulk import complete: Imported {imported}, Skipped {skipped}.{RESET}")
        if skipped > 0:
            print(f"{YELLOW}⚠️  See 'import_errors.log' for exact line numbers and rejection reasons.{RESET}")
    except FileNotFoundError as err:
        print(f"{RED}❌ {err}{RESET}")
    except Exception as err:
        print(f"{RED}❌ Unexpected CSV format error: {err}{RESET}")


def handle_warnings(issues: List[Issue]) -> None:
    """Option 9: Display threshold alerts and list all overdue issues."""
    print(f"\n{CYAN}{BOLD}--- Threshold Warnings & Overdue Alerts ---{RESET}")
    warnings = get_threshold_warnings(issues)
    if not warnings:
        print(f"{GREEN}✅ All clear! Zero overdue, stale critical, or high-cost threshold breaches.{RESET}")
    else:
        for w in warnings:
            color = RED if "CRITICAL" in w or "OVERDUE" in w else YELLOW
            print(f"{color}{BOLD}{w}{RESET}")

    overdue = get_overdue_issues(issues)
    if overdue:
        print(f"\n{BOLD}Detailed Overdue Issues List:{RESET}")
        display_issues_paginated(overdue, page_size=10)


def main() -> None:
    """Main application loop with startup persistence check and proactive threshold warnings."""
    print_banner()
    issues = load_issues()
    print(f"{GREEN}✔ Loaded {len(issues)} issue record(s) from local storage.{RESET}")

    # Proactive startup threshold check
    startup_warnings = get_threshold_warnings(issues)
    if startup_warnings:
        print(f"\n{YELLOW}{BOLD}--- Startup Health Alerts ---{RESET}")
        for w in startup_warnings:
            print(f"{YELLOW}{w}{RESET}")

    while True:
        try:
            show_menu()
            choice = input("Enter choice (0-9): ").strip()

            if choice == "1":
                handle_report_issue(issues)
            elif choice == "2":
                handle_view_all(issues)
            elif choice == "3":
                handle_search_filter(issues)
            elif choice == "4":
                handle_update_status(issues)
            elif choice == "5":
                handle_delete_issue(issues)
            elif choice == "6":
                display_executive_summary(issues)
            elif choice == "7":
                handle_export_reports(issues)
            elif choice == "8":
                handle_bulk_import(issues)
            elif choice == "9":
                handle_warnings(issues)
            elif choice == "0":
                print(f"\n{GREEN}👋 Goodbye! All records safely saved in data/issues.json & data/issues.csv.{RESET}")
                break
            else:
                print(f"{RED}❌ Invalid menu choice '{choice}'. Please enter a number between 0 and 9.{RESET}")
        except KeyboardInterrupt:
            print(f"\n{YELLOW}⚠️  Interrupted. Saving state and exiting safely...{RESET}")
            save_issues(issues)
            sys.exit(0)


if __name__ == "__main__":
    main()
