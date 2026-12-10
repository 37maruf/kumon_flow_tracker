from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.dateparse import parse_date

from students.models import Student

from .dates import next_track_date
from .flows import FLOW, FLOW_LABEL, sync_templates
from .models import ActivityTemplate, ClassSession, SessionActivity
from .scoring import COMPLETED, MISSED, NOT_APPLICABLE, score_session


def _date_or_default(value, default):
    try:
        parsed = parse_date(value) if value else None
    except ValueError:
        parsed = None
    return parsed or default


def _flow_templates():
    qs = ActivityTemplate.objects.filter(subject=FLOW, is_active=True).order_by("display_order")
    templates = list(qs)
    if not templates:
        # First use after the v1.2 update: create the 13 steps so nothing needs running by hand.
        sync_templates()
        templates = list(qs.all())
    return templates


def track(request, pk):
    """One universal Kumon flow per student per date. Any ?subject= in old links is ignored."""
    student = get_object_or_404(Student, pk=pk, is_active=True)
    subject = FLOW

    # No date given: open a new record for the next date that has none (today if today is still free).
    class_date = _date_or_default(
        request.POST.get("date") or request.GET.get("date"), next_track_date(student, subject)
    )
    templates = _flow_templates()
    session = ClassSession.objects.filter(student=student, subject=subject, class_date=class_date).first()
    existing = {}
    if session:
        existing = {a.activity_template_id: a for a in session.activities.all()}

    here = f"{reverse('track', args=[student.pk])}?date={class_date.isoformat()}"

    if request.method == "POST":
        if not templates:
            messages.error(request, "No activity templates found. Run: python manage.py seed_activities")
            return redirect(here)
        with transaction.atomic():
            session, _ = ClassSession.objects.get_or_create(
                student=student, subject=subject, class_date=class_date
            )
            current = {a.activity_template_id: a for a in session.activities.all()}
            for t in templates:
                done = request.POST.get(f"done_{t.id}") is not None
                if t.is_conditional and request.POST.get(f"mode_{t.id}") == "na":
                    status = NOT_APPLICABLE  # explicit N/A only; unchecked is never N/A
                else:
                    status = COMPLETED if done else MISSED
                row = current.get(t.id)
                if row:
                    row.status = status
                    row.save(update_fields=["status"])
                else:
                    SessionActivity.objects.create(
                        class_session=session,
                        activity_template=t,
                        activity_name_snapshot=t.name,
                        status=status,
                    )
            session.save()  # bump updated_at
        return redirect(f"{here}&saved=1")

    if request.GET.get("saved") and session:
        return render(
            request,
            "tracking/saved.html",
            {
                "student": student,
                "subject": subject,
                "subject_label": FLOW_LABEL,
                "class_date": class_date,
                "score": score_session(session),
                "list_url": f"{reverse('student_find')}?go=track",
                "edit_url": here,
                "report_url": f"{reverse('report', args=[student.pk])}?type=daily&date={class_date.isoformat()}",
            },
        )

    rows = []
    for t in templates:
        saved = existing.get(t.id)
        status = saved.status if saved else None
        rows.append(
            {
                "t": t,
                "mode": "na" if status == NOT_APPLICABLE else "required",
                "done": status == COMPLETED,
            }
        )

    return render(
        request,
        "tracking/track.html",
        {
            "student": student,
            "subject": subject,
            "subject_label": FLOW_LABEL,
            "class_date": class_date,
            "rows": rows,
            "session": session,
            "toggles": None,
            "report_url": reverse("report", args=[student.pk]),
        },
    )
