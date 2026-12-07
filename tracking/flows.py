"""Activity checklists. Names and order live here (config), not in the scoring code.

Each entry: (activity name, is_conditional). Order must stay exactly like this.
Run `python manage.py seed_activities` after editing to sync the database.
Old sessions keep the name they were saved with.
"""

MATH_FLOW = [
    ("Folder Collection", False),
    ("Homework Submission", False),
    ("Homework Correction & Correction Box Submission", True),
    ("Classwork Completion & Inbox Submission", False),  # confirmed: always required
    ("SupplementaryActivity", False),
    ("Outbox Collection", False),
    ("Recording", False),
    ("Correction & Correction Box Submission", True),
    ("Tools Keeping", False),
    ("Dispatch & Homework Collection", False),
    ("Folder Submission", False),
]

EFL_FLOW = [
    ("Folder Collection", False),
    ("Homework Submission + ORC", False),
    ("Homework Correction & Correction Box", True),
    ("Audio Device Collection", False),
    ("Classwork Completion + Inbox Submission + ORC", False),
    ("Recording", False),
    ("CW Correction & Correction Box", True),
    ("Outbox Checking", False),
    ("Tools Keeping & Pack-up", False),
    ("Dispatch", False),
    ("Folder Submission", False),
]

FLOWS = {"math": MATH_FLOW, "efl": EFL_FLOW}
