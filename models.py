"""
models.py
WHY THIS FILE EXISTS:
Defines the core data structure (`Issue`) using Python's built-in `dataclasses` module.
Using a dataclass guarantees consistent field names, automatic `__init__` / `__repr__` methods,
type hints for readability/viva explanation, and clean conversion to/from dictionaries for JSON/CSV storage.
"""

from dataclasses import dataclass, asdict
from typing import Dict, Any

# Allowed domain constants centralized here so validation, logic, and UI stay in sync.
ALLOWED_FACILITY_TYPES = [
    "Road", "Streetlight", "Washroom", "Water Tap", "Bench",
    "Classroom", "Hostel", "Park", "Drainage", "Other"
]

ALLOWED_PRIORITIES = ["Low", "Medium", "High", "Critical"]

ALLOWED_STATUSES = ["Open", "In Progress", "Resolved", "Closed"]

# Strict state machine transitions: prevents jumping straight from Open -> Closed without resolution.
ALLOWED_STATUS_TRANSITIONS = {
    "Open": ["In Progress"],
    "In Progress": ["Resolved"],
    "Resolved": ["Closed"],
    "Closed": []  # Terminal state
}


@dataclass
class Issue:
    """Represents a single public facility maintenance issue."""
    id: int
    title: str
    facility_type: str
    location: str
    description: str
    priority: str
    status: str
    reported_by: str
    reported_date: str
    due_date: str
    cost_estimate: float

    def to_dict(self) -> Dict[str, Any]:
        """Convert the Issue dataclass instance into a standard dictionary for JSON/CSV serialization."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Issue":
        """
        Construct an Issue object from a dictionary (loaded from JSON or CSV).
        Explicitly casts `id` to int and `cost_estimate` to float because CSV readers read everything as strings.
        """
        return cls(
            id=int(data["id"]),
            title=str(data["title"]).strip(),
            facility_type=str(data["facility_type"]).strip(),
            location=str(data["location"]).strip(),
            description=str(data["description"]).strip(),
            priority=str(data["priority"]).strip(),
            status=str(data["status"]).strip(),
            reported_by=str(data["reported_by"]).strip(),
            reported_date=str(data["reported_date"]).strip(),
            due_date=str(data["due_date"]).strip(),
            cost_estimate=round(float(data["cost_estimate"]), 2),
        )
