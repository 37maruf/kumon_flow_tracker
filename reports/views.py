import csv

from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date

from students.models import Student
from tracking.flows import FLOW, SUBJECT_LABELS
from tracking.models import ClassSession, SessionActivity

from . import services

REPORT_TYPES = [("daily", "Daily"), ("weekly", "Weekly"), ("monthly", "Monthly"), ("missed", "Most missed")]


def report(request, pk):
    student = get_object_or_404(Student, pk=pk, is_active=True)
    # Universal flow first; old Math/EFL records (before v1.2) stay viewable if this student has any.
    legacy = set(
        ClassSession.objects.filter(student=student).exclude(subject=FLOW).values_list("subject", flat=True)
    )
    subjects = [FLOW] + [s for s in ("math", "efl") if s in legacy]
    subject = request.GET.get("subject")
    if subject not in subjects:
        subject = FLOW
    rtype = request.GET.get("type", "weekly")
    if rtype not in dict(REPORT_TYPES):
        rtype = "weekly"
    try:
        day = parse_date(request.GET.get("date", "")) or timezone.localdate()
    except ValueError:
        day = timezone.localdate()

    base = reverse("report", args=[student.pk])

    def url(**kw):
        params = {"subject": subject, "type": rtype, "date": day.isoformat(), **kw}
        return f"{base}?" + "&".join(f"{k}={v}" for k, v in params.items())

    if rtype == "daily":
        data = services.daily(student, subject, day)
    elif rtype == "weekly":
        data = services.weekly(student, subject, day)
    elif rtype == "monthly":
        data = services.monthly(student, subject, day)
    else:
        data = services.most_missed(student, subject)

    ctx = {
        "student": student,
        "subject": subject,
        "subject_label": SUBJECT_LABELS.get(subject, subject),
        "rtype": rtype,
        "day": day,
        "data": data,
        "toggles": [{"label": SUBJECT_LABELS[s], "active": s == subject, "url": url(subject=s)} for s in subjects]
        if len(subjects) > 1
        else None,
        "tabs": [{"label": label, "active": key == rtype, "url": url(type=key)} for key, label in REPORT_TYPES],
        "prev_url": url(date=data["prev"].isoformat()) if "prev" in data else None,
        "next_url": url(date=data["next"].isoformat()) if "next" in data else None,
        "track_url": f"{reverse('track', args=[student.pk])}?date={day.isoformat()}",
        "is_legacy": subject != FLOW,
        "export_url": f"{reverse('export_csv')}?student={student.pk}",
    }
    return render(request, "reports/report.html", ctx)


def export_csv(request):
    """CSV export of all saved activity statuses (optionally for one student)."""
    qs = SessionActivity.objects.select_related("class_session__student", "activity_template").order_by(
        "class_session__student__full_name",
        "class_session__class_date",
        "class_session__subject",
        "activity_template__display_order",
    )
    student_id = request.GET.get("student")
    if student_id and student_id.isdigit():
        qs = qs.filter(class_session__student_id=int(student_id))
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="kumon_flow_export.csv"'
    writer = csv.writer(response)
    writer.writerow(["student_id", "student_name", "level", "subject", "class_date", "step", "activity", "status"])
    for a in qs.iterator():
        s = a.class_session
        writer.writerow(
            [
                s.student_id,
                s.student.full_name,
                s.student.level,
                s.subject,
                s.class_date.isoformat(),
                a.activity_template.display_order,
                a.activity_name_snapshot,
                a.status,
            ]
        )
    return response
