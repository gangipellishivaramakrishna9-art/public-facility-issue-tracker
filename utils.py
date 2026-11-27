"""
utils.py
WHY THIS FILE EXISTS:
Contains reusable terminal UI helpers (ANSI color codes, banners, fixed-width paginated table rendering)
so presentation logic does not clutter business logic (`logic.py`) or entry-point routing (`main.py`).
"""

import os
from typing import List
from models import Issue

# ANSI escape sequences for clean terminal colors (works in modern Windows Terminal, Linux, and macOS).
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"


def color_text(text: str, color: str) -> str:
    """Wrap text with an ANSI color code and reset sequence."""
    return f"{color}{text}{RESET}"


def print_banner() -> None:
    """Display the branded ASCII welcome screen at application startup."""
    banner = f"""{CYAN}{BOLD}
================================================================================
   ____  _   _ ____  _     ___ ____   _____ _    ____ ___ _     ___ _______   __
  |  _ \| | | | __ )| |   |_ _/ ___| |  ___/ \  / ___|_ _| |   |_ _|_   _\ \ / /
  | |_) | | | |  _ \| |    | | |     | |_ / _ \| |    | || |    | |  | |  \ V / 
  |  __/| |_| | |_) | |___ | | |___  |  _/ ___ \ |___ | || |___ | |  | |   | |  
  |_|    \___/|____/|_____|___\____| |_|/_/   \_\____|___|_____|___| |_|   |_|  
                                                                                
           ISSUE TRACKER  |  Project #77  |  Safety & Community
================================================================================{RESET}
{DIM}  Offline Zero-Dependency Civic & Campus Maintenance System (Python 3.10+){RESET}
"""
    print(banner)


def truncate(text: str, max_len: int) -> str:
    """Truncate long strings cleanly with '..' so table columns never misalign."""
    text = str(text)
    if len(text) <= max_len:
        return text
    return text[: max_len - 2] + ".."


def format_priority_badge(priority: str) -> str:
    """Color-code priority labels for quick visual scanning."""
    if priority == "Critical":
        return f"{RED}{BOLD}{priority:<8}{RESET}"
    if priority == "High":
        return f"{YELLOW}{priority:<8}{RESET}"
    if priority == "Medium":
        return f"{CYAN}{priority:<8}{RESET}"
    return f"{DIM}{priority:<8}{RESET}"


def format_status_badge(status: str) -> str:
    """Color-code status labels to highlight open vs resolved items."""
    if status == "Open":
        return f"{RED}{status:<11}{RESET}"
    if status == "In Progress":
        return f"{YELLOW}{status:<11}{RESET}"
    if status == "Resolved":
        return f"{GREEN}{status:<11}{RESET}"
    return f"{DIM}{status:<11}{RESET}"


def display_issues_paginated(issues: List[Issue], page_size: int = 10) -> None:
    """
    Render a list of Issue records in a fixed-width table with pagination (10 rows per page).
    WHY: Large datasets scroll off-screen and break readability; pagination keeps output clean.
    """
    if not issues:
        print(color_text("\nℹ️  No matching issues found.\n", YELLOW))
        return

    total = len(issues)
    total_pages = (total + page_size - 1) // page_size

    header = (
        f"{'ID':<4} | {'Title':<28} | {'Facility':<12} | {'Location':<16} | "
        f"{'Priority':<8} | {'Status':<11} | {'Due Date':<10} | {'Cost (₹)':>10}"
    )
    divider = "-" * len(header)

    for page in range(total_pages):
        start = page * page_size
        end = min(start + page_size, total)
        chunk = issues[start:end]

        print(f"\n{BOLD}Showing records {start + 1}-{end} of {total} (Page {page + 1}/{total_pages}){RESET}")
        print(divider)
        print(BOLD + header + RESET)
        print(divider)

        for item in chunk:
            row = (
                f"{item.id:<4} | "
                f"{truncate(item.title, 28):<28} | "
                f"{truncate(item.facility_type, 12):<12} | "
                f"{truncate(item.location, 16):<16} | "
                f"{format_priority_badge(item.priority)} | "
                f"{format_status_badge(item.status)} | "
                f"{item.due_date:<10} | "
                f"{item.cost_estimate:>10.2f}"
            )
            print(row)

        print(divider)

        if page < total_pages - 1:
            user_action = input(
                color_text("Press [Enter] for next page or type 'q' to return to menu: ", CYAN)
            ).strip().lower()
            if user_action == "q":
                break
