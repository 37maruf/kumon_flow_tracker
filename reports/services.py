from datetime import timedelta

from django.conf import settings

from tracking.models import ClassSession
from tracking.scoring import MISSED, combine_scores, score_session


def _scored(qs):
    return [{"session": s, "score": score_session(s)} for s in qs.prefetch_related("activities")]


def missed_ranking(sessions):
    """Activities ranked by number of Missed marks. N/A never counts."""
    counts = {}
    for s in sorted(sessions, key=lambda x: x.class_date):  # newest name wins
        for a in s.activities.all():
            if a.status == MISSED:
                entry = counts.setdefault(a.activity_template_id, {"name": a.activity_name_snapshot, "count": 0})
                entry["name"] = a.activity_name_snapshot
                entry["count"] += 1
    return sorted(counts.values(), key=lambda e: (-e["count"], e["name"]))


def daily(student, subject, day):
    session = (
        ClassSession.objects.filter(student=student, subject=subject, class_date=day)
        .prefetch_related("activities__activity_template")
        .first()
    )
    rows = []
    if session:
        acts = sorted(session.activities.all(), key=lambda a: a.activity_template.display_order)
        rows = [{"name": a.activity_name_snapshot, "status": a.status} for a in acts]
    return {
        "session": session,
        "rows": rows,
        "score": score_session(session) if session else None,
        "prev": day - timedelta(days=1),
        "next": day + timedelta(days=1),
        "title": f"{day:%A, %d %B %Y}",
    }


def week_bounds(day):
    start = day - timedelta(days=(day.weekday() - settings.WEEK_START_DAY) % 7)
    return start, start + timedelta(days=6)


def weekly(student, subject, day):
    start, end = week_bounds(day)
    items = _scored(
        ClassSession.objects.filter(student=student, subject=subject, class_date__range=(start, end)).order_by(
            "class_date"
        )
    )
    expected = settings.EXPECTED_SESSIONS_PER_WEEK
    recorded = len(items)
    return {
        "items": items,
        "score": combine_scores(i["score"] for i in items),
        "recorded": recorded,
        "expected": expected,
        "missing": max(expected - recorded, 0),
        "prev": start - timedelta(days=7),
        "next": start + timedelta(days=7),
        "title": f"{start:%d %b} – {end:%d %b %Y}",
    }


def monthly(student, subject, day):
    first = day.replace(day=1)
    last = (first + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    qs = ClassSession.objects.filter(student=student, subject=subject, class_date__range=(first, last)).order_by(
        "class_date"
    )
    items = _scored(qs)
    return {
        "items": items,
        "score": combine_scores(i["score"] for i in items),
        "missed": missed_ranking([i["session"] for i in items]),
        "prev": (first - timedelta(days=1)).replace(day=1),
        "next": last + timedelta(days=1),
        "title": f"{first:%B %Y}",
    }


def most_missed(student, subject):
    sessions = list(
        ClassSession.objects.filter(student=student, subject=subject).prefetch_related("activities")
    )
    return {"missed": missed_ranking(sessions), "session_count": len(sessions), "title": "All saved sessions"}
