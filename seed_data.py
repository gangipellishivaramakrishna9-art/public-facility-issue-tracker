"""
seed_data.py
WHY THIS FILE EXISTS:
Populates `data/issues.json` and `data/issues.csv` with 40 realistic campus & civic records.
Includes normal entries, boundary values (cost=0, cost=100000, 5-char title, due_date=today),
and edge cases (overdue items, critical stale issues, closed records) to demonstrate pagination,
analytics, and warning flags during viva/hackathon demos.
"""

from datetime import date, timedelta
from typing import List
from models import Issue
from storage import save_issues


def build_seed_issues() -> List[Issue]:
    """Generate 40 varied, realistic Issue records relative to today's date."""
    today = date.today()
    fmt = lambda d: d.strftime("%Y-%m-%d")

    raw_samples = [
        # --- Boundary & Edge Cases (IDs 1-6) ---
        ("Broken Streetlight near Main Gate", "Streetlight", "Main Gate, Kapra",
         "LED pole light flickering and completely off after 8 PM causing safety hazard.",
         "Critical", "Open", "Rahul Sharma", fmt(today - timedelta(days=15)), fmt(today - timedelta(days=10)), 4500.0),
        ("Leaking Water Tap in Hostel B", "Water Tap", "Hostel B Ground Floor",
         "Continuous water wastage from main drinking water tap valve.",
         "High", "In Progress", "Priya Nair", fmt(today - timedelta(days=8)), fmt(today - timedelta(days=3)), 850.0),
        ("Bench", "Bench", "Central Park East",  # Boundary: Title exactly 5 chars
         "Wooden slats cracked on park seating bench near fountain.",
         "Low", "Open", "Amit Verma", fmt(today - timedelta(days=2)), fmt(today), 0.0),  # Boundary: Cost 0, Due Today
        ("Main Road Culvert Collapse", "Road", "North Gate Approach Road",
         "Heavy monsoon runoff damaged storm drain culvert requiring major reconstruction.",
         "Critical", "Open", "Suresh Reddy", fmt(today - timedelta(days=12)), fmt(today - timedelta(days=5)), 100000.0),  # Boundary: Max cost 100000 + Stale Critical + Overdue
        ("Clogged Washroom Drain Block A", "Washroom", "Academic Block A 2nd Floor",
         "Floor drain blocked causing waterlogging outside cubicles.",
         "High", "Open", "Sneha Kulkarni", fmt(today - timedelta(days=6)), fmt(today - timedelta(days=1)), 1200.0),  # Overdue
        ("High Voltage Transformer Fence", "Other", "Substation Behind Workshop",
         "Protective mesh fencing rusted and loose near pedestrian pathway.",
         "Critical", "In Progress", "Vikram Rao", fmt(today - timedelta(days=9)), fmt(today + timedelta(days=2)), 62000.0),  # High cost > 50k

        # --- Normal & Varied Campus/Community Records (IDs 7-40) ---
        ("Pothole Outside Library Entrance", "Road", "Central Library Front",
         "Deep asphalt pothole collecting rainwater and obstructing wheelchair ramp.",
         "High", "Resolved", "Ananya Das", fmt(today - timedelta(days=14)), fmt(today - timedelta(days=7)), 6500.0),
        ("Flickering Tube Light Classroom 302", "Classroom", "Classroom 302, Block C",
         "Two overhead fluorescent fixtures buzzing and strobing during lectures.",
         "Medium", "Closed", "Karthik Menon", fmt(today - timedelta(days=20)), fmt(today - timedelta(days=15)), 600.0),
        ("Broken Swing Chain in Children Park", "Park", "Community Park Sector 4",
         "Rusted metal link snapped on west swing set.",
         "High", "Resolved", "Meera Joshi", fmt(today - timedelta(days=11)), fmt(today - timedelta(days=6)), 1500.0),
        ("Overflowing Storm Drainage Canal", "Drainage", "Canteen Back Alley",
         "Plastic debris and silt blocking rainwater runoff channel.",
         "High", "In Progress", "Rohan Gupta", fmt(today - timedelta(days=4)), fmt(today + timedelta(days=1)), 3200.0),
        ("Damaged Desk Bench in Lab 104", "Bench", "Computer Lab 104",
         "Steel frame weld broken on student seating bench.",
         "Low", "Closed", "Divya Pillai", fmt(today - timedelta(days=18)), fmt(today - timedelta(days=12)), 750.0),
        ("No Water Supply in Hostel A Washroom", "Water Tap", "Hostel A 3rd Floor",
         "Overhead tank inlet valve jammed cutting supply to west wing.",
         "Critical", "Resolved", "Nikhil Jain", fmt(today - timedelta(days=10)), fmt(today - timedelta(days=8)), 2400.0),
        ("Dark Pathway Behind Sports Ground", "Streetlight", "Sports Ground North Track",
         "Three consecutive solar streetlights not charging due to faulty batteries.",
         "High", "Open", "Pooja Hegde", fmt(today - timedelta(days=3)), fmt(today + timedelta(days=4)), 14500.0),
        ("Broken Projector Screen Mount", "Classroom", "Seminar Hall 1",
         "Wall bracket loose on retractable projection screen.",
         "Medium", "In Progress", "Arjun Malhotra", fmt(today - timedelta(days=5)), fmt(today + timedelta(days=3)), 1800.0),
        ("Cracked Washbasin in Girls Hostel", "Washroom", "Hostel C Ground Floor",
         "Ceramic washbasin cracked along drain pipe joint.",
         "Medium", "Resolved", "Kavya Krishnan", fmt(today - timedelta(days=13)), fmt(today - timedelta(days=9)), 2800.0),
        ("Loose Paving Tiles Near Canteen", "Road", "Main Canteen Plaza",
         "Uneven interlocking paver blocks creating tripping hazard.",
         "Medium", "Open", "Siddharth Roy", fmt(today - timedelta(days=2)), fmt(today + timedelta(days=5)), 4200.0),
        ("Park Gazebo Roof Leak", "Park", "Botanical Garden Gazebo",
         "Corrugated roof sheet dislodged during windstorm.",
         "Low", "Closed", "Nandini Bose", fmt(today - timedelta(days=25)), fmt(today - timedelta(days=18)), 3100.0),
        ("Blocked Manhole Cover Near Bus Stop", "Drainage", "College Bus Bay 2",
         "Cast iron manhole cover jammed and emitting foul odor.",
         "High", "Resolved", "Deepak Choudhury", fmt(today - timedelta(days=9)), fmt(today - timedelta(days=4)), 1900.0),
        ("Broken Window Latch Hostel B", "Hostel", "Hostel B Room 214",
         "Aluminum sliding window lock broken unable to close during rain.",
         "Medium", "Closed", "Tanvi Deshmukh", fmt(today - timedelta(days=16)), fmt(today - timedelta(days=11)), 450.0),
        ("Rusted Drinking Water Cooler", "Water Tap", "Mechanical Block Lobby",
         "Water cooler drainage tray overflowing onto corridor floor.",
         "Medium", "In Progress", "Harish Babu", fmt(today - timedelta(days=4)), fmt(today + timedelta(days=2)), 2100.0),
        ("Damaged Concrete Bench at Bus Stop", "Bench", "Main Road Bus Shelter",
         "Corner edge chipped exposing steel reinforcement bar.",
         "Medium", "Open", "Swathi Rao", fmt(today - timedelta(days=1)), fmt(today + timedelta(days=6)), 1600.0),
        ("Streetlight Pole Tilted Near Parking", "Streetlight", "Two Wheeler Parking Lot",
         "Base bolts loosened after minor vehicle impact.",
         "High", "In Progress", "Manish Tiwari", fmt(today - timedelta(days=3)), fmt(today + timedelta(days=2)), 5400.0),
        ("Broken Door Lock in Staff Washroom", "Washroom", "Admin Block 1st Floor",
         "Mortise latch jammed preventing door from locking.",
         "Low", "Resolved", "Lakshmi Narayanan", fmt(today - timedelta(days=7)), fmt(today - timedelta(days=2)), 500.0),
        ("Whiteboard Cracked in Classroom 108", "Classroom", "Classroom 108, Block A",
         "Laminate surface peeling in center making writing illegible.",
         "Low", "Open", "Abhishek Mishra", fmt(today - timedelta(days=2)), fmt(today + timedelta(days=7)), 3500.0),
        ("Hostel Corridor Emergency Light Dead", "Hostel", "Hostel A 2nd Floor",
         "Battery backup emergency exit lamp not illuminating during power cut.",
         "High", "Resolved", "Shreya Ghosh", fmt(today - timedelta(days=12)), fmt(today - timedelta(days=7)), 1350.0),
        ("Park Jogging Track Edge Erosion", "Park", "East Lake Walking Track",
         "Kerb stones washed out along 15-meter stretch of jogging path.",
         "Medium", "In Progress", "Varun Shetty", fmt(today - timedelta(days=6)), fmt(today + timedelta(days=4)), 8900.0),
        ("Open Drainage Grate Near Auditorium", "Drainage", "Main Auditorium Plaza",
         "Missing steel grating over 2-foot storm water trench.",
         "Critical", "Resolved", "Gaurav Kulkarni", fmt(today - timedelta(days=15)), fmt(today - timedelta(days=11)), 4800.0),
        ("Speed Breaker Paint Faded", "Road", "Hostel Junction Road",
         "Reflective yellow markings completely worn off speed hump.",
         "Medium", "Closed", "Pallavi Joshi", fmt(today - timedelta(days=22)), fmt(today - timedelta(days=16)), 1100.0),
        ("Tap Handle Missing in Chemistry Lab", "Water Tap", "Chemistry Lab 2",
         "Brass gooseneck tap spindle broken at sink station 4.",
         "Low", "Resolved", "Pranav Kulkarni", fmt(today - timedelta(days=8)), fmt(today - timedelta(days=3)), 650.0),
        ("Broken Ceiling Fan Regulator", "Classroom", "Classroom 205, Block B",
         "Electronic dimmer stuck at full speed making loud noise.",
         "Low", "Closed", "Ritu Verma", fmt(today - timedelta(days=19)), fmt(today - timedelta(days=14)), 350.0),
        ("Streetlight Timer Malfunction", "Streetlight", "Library Courtyard",
         "Courtyard floodlights staying ON during daytime hours.",
         "Low", "Resolved", "Tarun Kapoor", fmt(today - timedelta(days=9)), fmt(today - timedelta(days=5)), 900.0),
        ("Washroom Exhaust Fan Not Working", "Washroom", "Hostel B 1st Floor",
         "Ventilation fan motor burned out causing humidity buildup.",
         "Medium", "Open", "Neha Agarwal", fmt(today - timedelta(days=3)), fmt(today + timedelta(days=5)), 1750.0),
        ("Broken Amphitheater Stone Bench", "Bench", "Open Air Theater",
         "Top granite slab cracked in third row seating.",
         "Low", "Open", "Kiran Kumar", fmt(today - timedelta(days=1)), fmt(today + timedelta(days=10)), 2900.0),
        ("Hostel Terrace Door Hinge Rusted", "Hostel", "Hostel C Terrace",
         "Heavy metal fire exit door hard to open due to seized hinges.",
         "Medium", "Resolved", "Aishwarya Menon", fmt(today - timedelta(days=11)), fmt(today - timedelta(days=6)), 800.0),
        ("Clogged Rainwater Downpipe", "Drainage", "Library West Wall",
         "Dry leaves blocking roof gutter downpipe causing wall dampness.",
         "Medium", "Closed", "Sandeep Patil", fmt(today - timedelta(days=17)), fmt(today - timedelta(days=12)), 700.0),
        ("Park Drinking Fountain Low Pressure", "Water Tap", "Main Park North Gate",
         "Push-button fountain valve clogged with mineral deposits.",
         "Low", "Open", "Bhavna Sharma", fmt(today - timedelta(days=2)), fmt(today + timedelta(days=8)), 400.0),
        ("Damaged Guardrail Near Culvert", "Road", "South Gate Bridge",
         "Reflective steel crash barrier bent along bridge curve.",
         "High", "In Progress", "Rajeshwari Devi", fmt(today - timedelta(days=5)), fmt(today + timedelta(days=3)), 18500.0),
        ("Broken Notice Board Glass", "Other", "Admin Block Lobby",
         "Sliding glass pane cracked on student circular display board.",
         "Low", "Closed", "Mohit Bansal", fmt(today - timedelta(days=21)), fmt(today - timedelta(days=15)), 1250.0),
        ("Classroom 401 Door Closer Leaking", "Classroom", "Classroom 401, Block D",
         "Hydraulic door closer oil leaking and slamming door shut.",
         "Low", "Resolved", "Snehalata Rao", fmt(today - timedelta(days=10)), fmt(today - timedelta(days=4)), 1400.0),
        ("Park Perimeter Solar Light Dim", "Streetlight", "Rose Garden Walkway",
         "Diffuser cover yellowed and battery degraded on pole 7.",
         "Low", "Open", "Harsha Vardhan", fmt(today - timedelta(days=1)), fmt(today + timedelta(days=9)), 2200.0),
    ]

    issues: List[Issue] = []
    for idx, row in enumerate(raw_samples, start=1):
        issues.append(
            Issue(
                id=idx,
                title=row[0],
                facility_type=row[1],
                location=row[2],
                description=row[3],
                priority=row[4],
                status=row[5],
                reported_by=row[6],
                reported_date=row[7],
                due_date=row[8],
                cost_estimate=row[9],
            )
        )
    return issues


def run_seed() -> None:
    """Seed both JSON and CSV files with 40 sample issues."""
    issues = build_seed_issues()
    save_issues(issues)
    print(f"✅ Successfully seeded {len(issues)} issues into data/issues.json and data/issues.csv.")


if __name__ == "__main__":
    run_seed()
