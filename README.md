# Public Facility Issue Tracker (Project #77 | Safety & Community)

A clean, zero-dependency, beginner-friendly **Python 3.10+** terminal application designed for colleges, hostels, and municipal offices to log, validate, track, and analyze public facility maintenance issues completely offline.

---

## 1. How to Run

1. **Ensure Python 3.10+ is installed:**
   ```bash
   python --version
   ```
2. **Generate the 40 sample records (already pre-seeded in `data/`):**
   ```bash
   python seed_data.py
   ```
3. **Launch the application:**
   ```bash
   python main.py
   ```
4. **Run the automated unit tests (8 tests):**
   ```bash
   python -m unittest discover -s tests -v
   ```

---

## 2. Project File Structure

```text
public_facility_issue_tracker/
├── main.py                  # Interactive menu loop, ANSI UI & handler dispatch
├── models.py                # Issue @dataclass, allowed constants & status state machine
├── validation.py            # Defensive input loops, regex checks & schema validation
├── storage.py               # Dual JSON + CSV persistence & corrupted-file recovery
├── logic.py                 # Core CRUD, search/filter, workflow transitions & bulk import
├── reports.py               # Executive KPIs, ASCII bar chart & MD/TXT/CSV report exports
├── utils.py                 # ANSI color helpers, ASCII banner & 10-row paginated table
├── seed_data.py             # Generates 40 realistic normal, boundary & edge test cases
├── tests/
│   ├── test_validation.py   # Unit tests for dates, costs, names & boundaries
│   └── test_logic.py        # Unit tests for workflow rules, search, overdue & persistence
├── data/
│   ├── issues.json          # Primary structured JSON database
│   └── issues.csv           # Auto-synced spreadsheet-compatible CSV mirror
├── reports/
│   ├── summary.md           # Generated Markdown executive report
│   └── summary.txt          # Generated plain-text audit log
└── README.md                # Documentation, architecture & Viva Q&A
```

---

## 3. Data Model (`models.py`)

| Field | Type | Constraints / Allowed Values |
| :--- | :--- | :--- |
| `id` | `int` | Auto-increment (`max(existing IDs) + 1`) |
| `title` | `str` | 5 to 80 characters |
| `facility_type` | `str` | `Road`, `Streetlight`, `Washroom`, `Water Tap`, `Bench`, `Classroom`, `Hostel`, `Park`, `Drainage`, `Other` |
| `location` | `str` | 3 to 100 characters |
| `description` | `str` | 10 to 300 characters |
| `priority` | `str` | `Low`, `Medium`, `High`, `Critical` |
| `status` | `str` | `Open`, `In Progress`, `Resolved`, `Closed` |
| `reported_by` | `str` | 2 to 50 characters, letters and spaces only (`^[A-Za-z ]+$`) |
| `reported_date` | `str` | `YYYY-MM-DD` (defaults to today if left blank) |
| `due_date` | `str` | `YYYY-MM-DD` (`due_date >= reported_date`) |
| `cost_estimate` | `float` | `0.0` to `100000.0` |

---

## 4. Validation & Business Rules

| Rule Area | Enforcement Mechanism |
| :--- | :--- |
| **Input Loops** | Centralized wrappers (`get_valid_string`, `get_valid_choice`, `get_valid_float`, `get_valid_date`) loop until valid input; never crash on empty or non-numeric entries. |
| **Regex Name Check** | `re.match(r"^[A-Za-z ]+$", name)` blocks digits and symbols in `reported_by`. |
| **Calendar Date Check** | `datetime.strptime(val, "%Y-%m-%d")` rejects invalid calendar dates like `32-13-2025` or `2026-02-30`. |
| **Status State Machine** | Strictly enforces `Open -> In Progress -> Resolved -> Closed`. Direct jumps (e.g., `Open -> Closed`) are rejected. |
| **Dual Persistence** | Every mutation immediately writes to both `data/issues.json` and `data/issues.csv`. |
| **Corruption Recovery** | `JSONDecodeError` or schema errors trigger automatic backup (`issues_corrupted_backup_*.json`) and reset to a clean template. |

---

## 5. Hackathon / Viva Demo Walkthrough

1. Run `python main.py` -> Observe the branded ASCII banner, loaded count (`40`), and automatic startup health alerts.
2. Press **`1`** (Report New Issue):
   - Enter `abc` for Cost -> Displays red error `❌ Invalid! Cost must be a valid number.` and re-prompts. Enter `1500` -> Accepted.
   - Enter `Urgent` for Priority -> Displays red error and re-prompts. Enter `High` -> Accepted.
   - Issue is saved as **ID #41**.
3. Press **`6`** (Executive Summary / Analytics) -> View Total (`41`), status breakdown, resolution rate %, average/total cost, and ASCII bar chart.
4. Press **`9`** (Threshold Warnings / Overdue Alerts) -> View overdue issues, stale critical issues (`> 7 days`), and high-cost items (`> ₹50,000`).
5. Press **`7`** (Export Reports) -> Generates `reports/summary.md`, `reports/summary.txt`, and `reports/issues_export.csv`.
6. Press **`0`** to Exit, then re-run `python main.py` -> Press **`2`** (View All Issues) and page to the end to verify **Issue #41** persisted across restarts.

---

## 6. Viva Q&A Preparation

- **Q1: Why did you use `@dataclass` in `models.py`?**  
  **A:** `@dataclass` eliminates boilerplate `__init__` and `__repr__` code, enforces clear field typing, and works seamlessly with `dataclasses.asdict()` to serialize objects cleanly into JSON and CSV formats.
- **Q2: Why use `try-except` in both `validation.py` and `storage.py`?**  
  **A:** In `validation.py`, `try-except (ValueError, TypeError)` catches bad user conversions (`float("abc")`, `datetime.strptime("32-13-2025")`) so the program prompts again instead of crashing. In `storage.py`, `try-except (json.JSONDecodeError, ValueError)` protects against missing or corrupted files on disk by backing up the broken file and initializing a clean template.
- **Q3: Why store data in BOTH JSON and CSV?**  
  **A:** JSON preserves structured data cleanly for application reloading, while CSV stays automatically synchronized so non-technical administrators or wardens can open the records directly in Microsoft Excel or Google Sheets without exporting.
- **Q4: How does state persistence work across program restarts?**  
  **A:** On startup, `main.py` calls `load_issues()` to deserialize `data/issues.json` into a list of `Issue` objects in memory. Every state-changing operation (Add, Update Status, Delete, Bulk Import) immediately calls `save_issues()` to flush updated records back to disk.
