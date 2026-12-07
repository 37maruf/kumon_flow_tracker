import random
from datetime import timedelta

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone

from students.models import Student
from tracking.models import ActivityTemplate, ClassSession, SessionActivity

DEMO_STUDENTS = [
    # name, level, subjects, reliability (chance an applicable step is completed)
    ("Ayman Sadik", "4A", "both", 0.90),
    ("Nabila Rahman", "3A", "math", 0.95),
    ("Tahsin Ahmed", "5A", "efl", 0.78),
    ("Farhan Karim", "2A", "both", 0.65),
    ("Maliha Chowdhury", "6A", "math", 0.85),
    ("Sadia Khan", "A", "efl", 0.92),
    ("Zayan Hossain", "B", "both", 0.80),
    ("Anika Tabassum", "1A", "math", 0.72),
]
CLASS_WEEKDAYS = (0, 3)  # Monday and Thursday in the demo
WEEKS_BACK = 6


class Command(BaseCommand):
    help = "Create demo students and about six weeks of sessions so every feature can be explored."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete all students/sessions first.")

    def handle(self, *args, **options):
        call_command("seed_activities", verbosity=0)
        if options["reset"]:
            SessionActivity.objects.all().delete()
            ClassSession.objects.all().delete()
            Student.objects.all().delete()

        rng = random.Random(2026)
        today = timezone.localdate()
        templates = {
            s: list(ActivityTemplate.objects.filter(subject=s, is_active=True).order_by("display_order"))
            for s in ("math", "efl")
        }
        created_sessions = 0
        for name, level, subjects, reliability in DEMO_STUDENTS:
            student, _ = Student.objects.get_or_create(
                full_name=name, defaults={"level": level, "enrolled_subjects": subjects}
            )
            for subject in student.subject_list():
                for offset in range(WEEKS_BACK * 7, -1, -1):
                    day = today - timedelta(days=offset)
                    if day.weekday() not in CLASS_WEEKDAYS or day > today:
                        continue
                    # Leave some sessions unrecorded so "missing sessions" is visible in reports.
                    if rng.random() < 0.12 or (offset < 7 and name == "Ayman Sadik" and day.weekday() == 3):
                        continue
                    session, made = ClassSession.objects.get_or_create(
                        student=student, subject=subject, class_date=day
                    )
                    if not made:
                        continue
                    created_sessions += 1
                    for t in templates[subject]:
                        if t.is_conditional and rng.random() < 0.45:
                            status = "not_applicable"
                        else:
                            weak = 0.35 if t.display_order in (5, 7) else 0.0  # a "pattern" of missed steps
                            status = "completed" if rng.random() < reliability - weak else "missed"
                        SessionActivity.objects.create(
                            class_session=session,
                            activity_template=t,
                            activity_name_snapshot=t.name,
                            status=status,
                        )
        self.stdout.write(
            self.style.SUCCESS(f"Demo data ready: {len(DEMO_STUDENTS)} students, {created_sessions} new sessions.")
        )
