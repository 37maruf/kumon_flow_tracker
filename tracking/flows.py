"""Activity checklist. Names and order live here (config), not in the scoring code.

Every student follows ONE universal Kumon flow (no separate Math / EFL tracking).
Each entry: (activity name, is_conditional). "Required" steps in the centre's list are the
conditional ones: they can be marked N/A when they do not apply that day.
Order must stay exactly like this.

The templates are synced automatically when the tracker first opens; you can also run
`python manage.py seed_activities`. Old sessions keep the name they were saved with.
"""

FLOW = "flow"  # subject key stored on ActivityTemplate / ClassSession for the universal flow
FLOW_LABEL = "Kumon flow"

UNIVERSAL_FLOW = [
    ("Folder Collection", False),
    ("Homework Submission", False),
    ("Homework Correction & Correction Box Submission", True),
    ("Classwork Completion & Inbox Submission", False),
    ("ORC Giving", True),
    ("Audio Device Collection", True),
    ("Supplementary Activity", False),
    ("Outbox Collection", False),
    ("Recording", False),
    ("Correction & Correction Box Submission", True),
    ("Tools Keeping", False),
    ("Dispatch & Homework Collection", False),
    ("Folder Submission", False),
]

FLOWS = {FLOW: UNIVERSAL_FLOW}

# Subjects used before v1.2. Their saved sessions are kept read-only for history.
LEGACY_LABELS = {"math": "Math (old)", "efl": "EFL (old)"}
SUBJECT_LABELS = {FLOW: FLOW_LABEL, **LEGACY_LABELS}


def sync_templates(ActivityTemplate=None):
    """Create/update the universal flow templates. Safe to run any number of times."""
    if ActivityTemplate is None:
        from .models import ActivityTemplate
    for subject, flow in FLOWS.items():
        for order, (name, conditional) in enumerate(flow, start=1):
            ActivityTemplate.objects.update_or_create(
                subject=subject,
                display_order=order,
                defaults={"name": name, "is_conditional": conditional, "is_active": True},
            )
        # Hide any extra steps beyond the current list (if the flow is ever shortened).
        ActivityTemplate.objects.filter(subject=subject, display_order__gt=len(flow)).update(is_active=False)
