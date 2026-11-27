"""
reports.py
WHY THIS FILE EXISTS:
Aggregates executive KPIs, prints formatted terminal analytics + ASCII bar charts,
and exports structured multi-format reports (`summary.md`, `summary.txt`, `issues_export.csv`).
Uses `collections.Counter` and `datetime` from the Python Standard Library.
"""

import csv
import os
from collections import Counter
from datetime import datetime, date
from typing import List, Dict, Any
from models import Issue, ALLOWED_STATUSES, ALLOWED_PRIORITIES, ALLOWED_FACILITY_TYPES
from logic import get_overdue_issues
from storage import CSV_FIELDNAMES
from utils import BOLD, CYAN, GREEN, YELLOW, RED, RESET

REPORTS_DIR = "reports"


def compute_metrics(issues: List[Issue]) -> Dict[str, Any]:
    """Calculate all summary counts, financial metrics, resolution rate, and turnaround times."""
    total = len(issues)
    status_counts = Counter(i.status for i in issues)
    priority_counts = Counter(i.priority for i in issues)
    facility_counts = Counter(i.facility_type for i in issues)

    costs = [i.cost_estimate for i in issues]
    total_cost = sum(costs)
    avg_cost = (total_cost / total) if total > 0 else 0.0
    max_cost_issue = max(issues, key=lambda x: x.cost_estimate) if issues else None

    resolved_count = status_counts.get("Resolved", 0)
    closed_count = status_counts.get("Closed", 0)
    resolution_rate = ((resolved_count + closed_count) / total * 100.0) if total > 0 else 0.0

    # Average resolution time (days between reported_date and due_date/today for Resolved/Closed items)
    resolution_days: List[int] = []
    today = date.today()
    for item in issues:
        if item.status in ("Resolved", "Closed"):
            try:
                rep_dt = datetime.strptime(item.reported_date, "%Y-%m-%d").date()
                due_dt = datetime.strptime(item.due_date, "%Y-%m-%d").date()
                end_dt = min(due_dt, today)
                resolution_days.append(max(0, (end_dt - rep_dt).days))
            except ValueError:
                pass
    avg_res_days = (sum(resolution_days) / len(resolution_days)) if resolution_days else 0.0

    overdue_count = len(get_overdue_issues(issues))

    return {
        "total": total,
        "status_counts": {st: status_counts.get(st, 0) for st in ALLOWED_STATUSES},
        "priority_counts": {pr: priority_counts.get(pr, 0) for pr in ALLOWED_PRIORITIES},
        "facility_counts": {ft: facility_counts.get(ft, 0) for ft in ALLOWED_FACILITY_TYPES if facility_counts.get(ft, 0) > 0},
        "total_cost": total_cost,
        "avg_cost": avg_cost,
        "max_cost_issue": max_cost_issue,
        "resolution_rate": resolution_rate,
        "avg_resolution_days": avg_res_days,
        "overdue_count": overdue_count,
    }


def render_ascii_bar_chart(counts: Dict[str, int], width: int = 24) -> List[str]:
    """Generate clean ASCII horizontal bars for status or category distributions."""
    max_val = max(counts.values()) if counts and max(counts.values()) > 0 else 1
    lines: List[str] = []
    for label, val in counts.items():
        bar_len = int((val / max_val) * width) if val > 0 else 0
        bar = "█" * bar_len
        lines.append(f"  {label:<13}: {bar:<24} ({val})")
    return lines


def display_executive_summary(issues: List[Issue]) -> None:
    """Print formatted KPI tables and ASCII status distribution chart to the terminal."""
    m = compute_metrics(issues)
    print(f"\n{CYAN}{BOLD}==================== EXECUTIVE SUMMARY & ANALYTICS ===================={RESET}")
    print(f"  Total Issues       : {BOLD}{m['total']}{RESET}")
    print(
        f"  By Status          : "
        f"{RED}Open ({m['status_counts']['Open']}){RESET} | "
        f"{YELLOW}In Progress ({m['status_counts']['In Progress']}){RESET} | "
        f"{GREEN}Resolved ({m['status_counts']['Resolved']}){RESET} | "
        f"Closed ({m['status_counts']['Closed']})"
    )
    print(
        f"  By Priority        : "
        f"Critical ({m['priority_counts']['Critical']}) | "
        f"High ({m['priority_counts']['High']}) | "
        f"Medium ({m['priority_counts']['Medium']}) | "
        f"Low ({m['priority_counts']['Low']})"
    )
    print(f"  Overdue Issues     : {RED}{BOLD}{m['overdue_count']}{RESET}")
    print(f"  Resolution Rate    : {GREEN}{BOLD}{m['resolution_rate']:.1f}%{RESET} (Resolved + Closed)")
    print(f"  Avg Resolution Time: {m['avg_resolution_days']:.1f} days")
    print(f"  Total Est. Cost    : ₹{m['total_cost']:,.2f}")
    print(f"  Average Est. Cost  : ₹{m['avg_cost']:,.2f}")
    if m["max_cost_issue"]:
        top = m["max_cost_issue"]
        print(f"  Highest Cost Issue : #{top.id} '{top.title}' (₹{top.cost_estimate:,.2f})")

    print(f"\n{BOLD}--- Issues by Facility Type ---{RESET}")
    for ft, cnt in sorted(m["facility_counts"].items(), key=lambda x: x[1], reverse=True):
        print(f"  {ft:<15}: {cnt}")

    print(f"\n{BOLD}--- Status Distribution (ASCII Chart) ---{RESET}")
    for line in render_ascii_bar_chart(m["status_counts"]):
        print(line)
    print(f"{CYAN}{BOLD}======================================================================={RESET}\n")


def export_all_reports(issues: List[Issue], output_dir: str = REPORTS_DIR) -> Dict[str, str]:
    """
    Generate timestamped reports in Markdown (`summary.md`), Plain Text (`summary.txt`),
    and CSV (`issues_export.csv`). Optionally saves `chart.png` if matplotlib is installed.
    """
    os.makedirs(output_dir, exist_ok=True)
    m = compute_metrics(issues)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    md_path = os.path.join(output_dir, "summary.md")
    txt_path = os.path.join(output_dir, "summary.txt")
    csv_path = os.path.join(output_dir, "issues_export.csv")

    max_issue_str = (
        f"#{m['max_cost_issue'].id} {m['max_cost_issue'].title} (₹{m['max_cost_issue'].cost_estimate:,.2f})"
        if m["max_cost_issue"] else "N/A"
    )

    # 1. Markdown Report
    md_lines = [
        "# Public Facility Issue Tracker — Executive Summary Report",
        f"**Generated On:** {timestamp}  ",
        "**Domain:** Safety & Community | **Project:** #77",
        "",
        "## 1. Key Performance Indicators (KPIs)",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| Total Issues Recorded | {m['total']} |",
        f"| Open Issues | {m['status_counts']['Open']} |",
        f"| In Progress Issues | {m['status_counts']['In Progress']} |",
        f"| Resolved Issues | {m['status_counts']['Resolved']} |",
        f"| Closed Issues | {m['status_counts']['Closed']} |",
        f"| Overdue Issues | {m['overdue_count']} |",
        f"| Resolution Rate | {m['resolution_rate']:.1f}% |",
        f"| Average Resolution Time | {m['avg_resolution_days']:.1f} days |",
        f"| Total Estimated Cost | ₹{m['total_cost']:,.2f} |",
        f"| Average Estimated Cost | ₹{m['avg_cost']:,.2f} |",
        f"| Highest Cost Issue | {max_issue_str} |",
        "",
        "## 2. Breakdown by Priority",
        "| Priority | Count |",
        "| :--- | :---: |",
    ]
    for pr, cnt in m["priority_counts"].items():
        md_lines.append(f"| {pr} | {cnt} |")

    md_lines.extend([
        "",
        "## 3. Breakdown by Facility Type",
        "| Facility Type | Count |",
        "| :--- | :---: |",
    ])
    for ft, cnt in sorted(m["facility_counts"].items(), key=lambda x: x[1], reverse=True):
        md_lines.append(f"| {ft} | {cnt} |")

    md_lines.extend([
        "",
        "## 4. Status Distribution Chart",
        "```text",
        *render_ascii_bar_chart(m["status_counts"]),
        "```",
    ])

    with open(md_path, mode="w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    # 2. Plain Text Audit Log
    txt_lines = [
        "========================================================================",
        "PUBLIC FACILITY ISSUE TRACKER - EXECUTIVE AUDIT REPORT",
        f"Generated On: {timestamp}",
        "========================================================================",
        f"Total Issues        : {m['total']}",
        f"Open                : {m['status_counts']['Open']}",
        f"In Progress         : {m['status_counts']['In Progress']}",
        f"Resolved            : {m['status_counts']['Resolved']}",
        f"Closed              : {m['status_counts']['Closed']}",
        f"Overdue Count       : {m['overdue_count']}",
        f"Resolution Rate     : {m['resolution_rate']:.1f}%",
        f"Avg Resolution Time : {m['avg_resolution_days']:.1f} days",
        f"Total Est. Cost     : INR {m['total_cost']:,.2f}",
        f"Average Est. Cost   : INR {m['avg_cost']:,.2f}",
        f"Max Cost Issue      : {max_issue_str}",
        "",
        "--- PRIORITY BREAKDOWN ---",
        *[f"  {pr:<10}: {cnt}" for pr, cnt in m["priority_counts"].items()],
        "",
        "--- FACILITY BREAKDOWN ---",
        *[f"  {ft:<15}: {cnt}" for ft, cnt in sorted(m["facility_counts"].items(), key=lambda x: x[1], reverse=True)],
        "",
        "--- STATUS CHART ---",
        *render_ascii_bar_chart(m["status_counts"]),
        "========================================================================",
    ]
    with open(txt_path, mode="w", encoding="utf-8") as f:
        f.write("\n".join(txt_lines) + "\n")

    # 3. Export CSV Snapshot
    with open(csv_path, mode="w", newline="", encoding="utf-8") as cf:
        writer = csv.DictWriter(cf, fieldnames=CSV_FIELDNAMES)
        writer.writeheader()
        writer.writerows([i.to_dict() for i in issues])

    exported = {"markdown": md_path, "text": txt_path, "csv": csv_path}

    # Optional: Generate matplotlib bar chart if installed (gracefully skipped in pure stdlib mode)
    try:
        import matplotlib.pyplot as plt  # type: ignore
        chart_path = os.path.join(output_dir, "chart.png")
        plt.figure(figsize=(7, 4))
        plt.bar(list(m["status_counts"].keys()), list(m["status_counts"].values()), color=["#d9534f", "#f0ad4e", "#5cb85c", "#777777"])
        plt.title("Public Facility Issues by Status")
        plt.ylabel("Number of Issues")
        plt.tight_layout()
        plt.savefig(chart_path)
        plt.close()
        exported["chart"] = chart_path
    except Exception:
        pass

    return exported
