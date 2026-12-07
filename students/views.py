from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from tracking.dates import next_track_date
from tracking.models import ClassSession
from tracking.scoring import score_session

from .forms import StudentForm
from .models import SUBJECT_LABELS, Student


def home(request):
    return render(request, "students/home.html")


def student_add(request):
    form = StudentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        student = form.save()
        messages.success(request, f"{student.full_name} was added.")
        return redirect("student_profile", pk=student.pk)
    return render(request, "students/student_form.html", {"form": form, "editing": False})


def student_edit(request, pk):
    student = get_object_or_404(Student, pk=pk, is_active=True)
    form = StudentForm(request.POST or None, instance=student)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Student details updated.")
        return redirect("student_profile", pk=student.pk)
    return render(request, "students/student_form.html", {"form": form, "editing": True, "student": student})


def student_find(request):
    """Case-insensitive partial match. Every typed word must appear in the full name.

    ?go=track or ?go=report (from the navbar) makes each result open the tracker or the report directly.
    """
    q = request.GET.get("q", "").strip()
    go = request.GET.get("go", "")
    if go not in ("track", "report"):
        go = ""
    students = Student.objects.filter(is_active=True)
    for token in q.split():
        students = students.filter(full_name__icontains=token)
    students = list(students)

    for s in students:
        profile_url = reverse("student_profile", args=[s.pk])
        first = s.subject_list()[0]
        if go == "track" and not s.is_both:
            s.target_url = f"{reverse('track', args=[s.pk])}?subject={first}&date={next_track_date(s, first).isoformat()}"
            s.action = "Track"
        elif go == "track":
            s.target_url, s.action = profile_url, "Pick subject"
        elif go == "report":
            s.target_url = f"{reverse('report', args=[s.pk])}?subject={first}"
            s.action = "View report"
        else:
            s.target_url, s.action = profile_url, "Open"

    titles = {
        "track": ("Track student", "Choose the student whose class you want to record."),
        "report": ("Student report", "Choose a student to see daily, weekly and monthly reports."),
        "": ("Find student", "Search by name to open a student’s profile."),
    }
    page_title, page_hint = titles[go]
    return render(
        request,
        "students/find.html",
        {"students": students, "q": q, "go": go, "page_title": page_title, "page_hint": page_hint},
    )


def student_profile(request, pk):
    student = get_object_or_404(Student, pk=pk, is_active=True)
    today = timezone.localdate()
    panels = []
    for subject in student.subject_list():
        latest = ClassSession.objects.filter(student=student, subject=subject).prefetch_related("activities").first()
        today_session = ClassSession.objects.filter(student=student, subject=subject, class_date=today).first()
        track_date = next_track_date(student, subject)
        panels.append(
            {
                "subject": subject,
                "label": SUBJECT_LABELS[subject],
                "latest": latest,
                "latest_score": score_session(latest) if latest else None,
                "recorded_today": today_session is not None,
                "track_date": track_date,
                "track_url": f"{reverse('track', args=[student.pk])}?subject={subject}&date={track_date.isoformat()}",
                "report_url": f"{reverse('report', args=[student.pk])}?subject={subject}",
            }
        )
    return render(request, "students/profile.html", {"student": student, "panels": panels, "today": today})
